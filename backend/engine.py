import logging, time, operator
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.dialects import postgresql, sqlite
from database import db, Session, write_session
from models import Device, Event, Incident, Rule, Base, public

log = logging.getLogger("uvicorn.error")


def setup():
    if db.dialect.name == "sqlite":
        with db.connect() as c:
            c.exec_driver_sql("PRAGMA journal_mode=WAL")
    Base.metadata.create_all(db)
    with write_session() as s:
        if not s.scalar(select(Rule)):
            s.add_all(
                [
                    Rule(name="High temperature", kind="temperature", op=">", value=75),
                    Rule(name="Device silent", kind="offline", value=12),
                    Rule(name="Motor fault", kind="type", target="fault"),
                ]
            )


def accept(data):
    dialect = postgresql if db.dialect.name == "postgresql" else sqlite
    now = time.time()
    with write_session() as s:
        result = s.execute(
            dialect.insert(Event)
            .values(**data, received=now)
            .on_conflict_do_nothing(index_elements=["id"])
            .returning(Event.id)
        )
        if result.scalar_one_or_none() is None:
            old = s.get(Event, data["id"])
            if any(getattr(old, k) != v for k, v in data.items()):
                return "conflict"
            return "duplicate"
        s.execute(
            dialect.insert(Device)
            .values(
                id=data["device"],
                seen=now,
                site=data["payload"].get("site", "Unassigned"),
            )
            .on_conflict_do_update(
                index_elements=["id"], set_={"seen": now}, where=Device.seen < now
            )
        )
    return "accepted"


def trigger(s, d, r, reason, now):
    key = f"{d.id}/{r.id}"
    i = s.scalar(select(Incident).where(Incident.active == key).with_for_update())
    if not i:
        i = Incident(
            active=key, device=d.id, rule=r.id, name=r.name, opened=now, hits=0
        )
        s.add(i)
    i.hits += 1
    i.updated = now
    i.reason = reason
    s.flush()
    log.info("incident=%s device=%s rule=%s hits=%s", i.id, d.id, r.id, i.hits)
    return i.id


def evaluate(s, e, rules, now):
    d = s.get(Device, e.device)
    if d.latest and e.at < d.latest["at"]:
        e.decision = "Late · history only"
        return
    d.latest = dict(
        at=e.at,
        kind=e.kind,
        **{k: v for k, v in e.payload.items() if k in ("temperature", "battery")},
    )
    checked = []
    for r in rules:
        if r.kind == "offline":
            continue
        reading = e.payload.get(r.kind)
        if r.kind == "type":
            match = e.kind == r.target
            reason = f"Type = {r.target}"
        else:
            match = reading is not None and {">": operator.gt, "<": operator.lt}[r.op](
                reading, r.value
            )
            reason = f"{r.kind.title()} {reading} {r.op} {r.value:g}"
        checked.append(f"R{r.id} {reason} {'yes' if match else 'no'}")
        if match:
            e.links = [*e.links, trigger(s, d, r, reason, now)]
    e.decision = " · ".join(checked) or "No enabled event rules"


def tick():
    now = time.time()
    with write_session() as s:
        rules = s.scalars(select(Rule).where(Rule.enabled)).all()
        pending = s.scalars(
            select(Event)
            .where(Event.decision == None)
            .order_by(Event.received)
            .limit(100)
        ).all()
        for e in pending:
            try:
                with s.begin_nested():
                    evaluate(s, e, rules, now)
            except OperationalError:
                # Infrastructure failure. Roll back the batch and retry next tick.
                raise
            except Exception:
                log.exception("event failed id=%s", e.id)
                e.attempts += 1
                if e.attempts >= 3:
                    e.decision = "Failed · inspect server logs"
        for r in rules:
            if r.kind != "offline":
                continue
            for d in s.scalars(select(Device).where(Device.seen <= now - r.value)):
                # One alert per silence interval, even if resolved while still offline.
                existing = s.scalar(
                    select(Incident.id).where(
                        Incident.device == d.id,
                        Incident.rule == r.id,
                        Incident.updated >= d.seen,
                    )
                )
                if not existing:
                    trigger(s, d, r, f"No reports for {r.value:g}s", now)

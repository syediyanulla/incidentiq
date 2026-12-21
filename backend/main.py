import asyncio, json, threading, httpx
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func
import os, time
from sqlalchemy import select
from notifications import notify
from database import Session, write_session, db
from engine import setup, tick, accept, log
from models import Device, Event, Rule, Incident, public
from schemas import Incoming, Condition
import simulator

shutdown = threading.Event()
heartbeat = 0
duplicates = 0


def loop(stop, fn):
    global heartbeat
    while not stop.is_set():
        try:
            fn()
            if fn is tick:
                heartbeat = time.time()
        except Exception:
            log.exception("worker failure")
        stop.wait(0.5)


@asynccontextmanager
async def lifespan(app):
    setup()
    stop = shutdown
    stop.clear()
    with httpx.Client(timeout=3, trust_env=False) as client:
        jobs = [(loop, tick), (loop, lambda: notify(client, os.getenv("WEBHOOK_URL")))]
        if os.getenv("SIMULATE", "1") == "1":
            jobs.append((simulator.run,))
        threads = [
            threading.Thread(target=f, args=(stop, *args), daemon=True)
            for f, *args in jobs
        ]
        for t in threads:
            t.start()
        yield
        stop.set()
        for t in threads:
            t.join(4)


app = FastAPI(title="IncidentIQ", lifespan=lifespan)


@app.post("/api/events")
def ingest(event: Incoming):
    global duplicates
    result = accept(event.model_dump(exclude_none=True))
    if result == "conflict":
        raise HTTPException(409, "Event ID reused")
    if result == "duplicate":
        duplicates += 1
    return {"status": result}


@app.post("/api/rules")
def create(rule: Condition):
    with write_session() as s:
        r = Rule(**rule.model_dump())
        s.add(r)
        s.flush()
        return public(r)


@app.post("/api/rules/{key}/toggle")
def toggle(key: int):
    with write_session() as s:
        r = s.get(Rule, key, with_for_update=True)
        if not r:
            raise HTTPException(404)
        r.enabled = not r.enabled
        return public(r)


@app.post("/api/incidents/{key}/{action}")
def change(key: int, action: Literal["ack", "resolve"]):
    with write_session() as s:
        i = s.get(Incident, key, with_for_update=True)
        if not i:
            raise HTTPException(404)
        if action == "ack" and i.state == "Open":
            i.state = "Acknowledged"
            i.acknowledged = time.time()
        elif action == "resolve" and i.state == "Acknowledged":
            i.state = "Resolved"
            i.resolved = time.time()
            i.active = None
        else:
            raise HTTPException(409, "State changed. Refresh and retry.")
        return public(i)


@app.get("/api/incidents/{key}")
def detail(key: int):
    with Session() as s:
        i = s.get(Incident, key)
        if not i:
            raise HTTPException(404)
        events = s.scalars(
            select(Event)
            .where(Event.device == i.device, Event.received <= i.updated + 1)
            .order_by(Event.received.desc())
        )
        return dict(
            incident=public(i),
            events=[public(e) for e in events if key in e.links][:50],
        )


@app.post("/api/demo/{action}")
def demo(action: Literal["heat", "disconnect", "duplicate"]):
    simulator.commands.append(action)
    return {"queued": action}


def snapshot():
    with Session() as s:

        def rows(q):
            return [public(x) for x in s.scalars(q)]

        def count(*filters):
            return s.scalar(select(func.count()).select_from(Event).where(*filters))

        return dict(
            now=time.time(),
            database=db.dialect.name,
            worker=time.time() - heartbeat < 8,
            devices=rows(select(Device).order_by(Device.id)),
            rules=rows(select(Rule).order_by(Rule.id)),
            incidents=rows(
                select(Incident)
                .where(Incident.active != None)
                .order_by(Incident.updated.desc())
            )
            + rows(
                select(Incident)
                .where(Incident.active == None)
                .order_by(Incident.resolved.desc())
                .limit(100)
            ),
            events=rows(select(Event).order_by(Event.received.desc()).limit(80)),
            total=count(),
            pending=count(Event.decision == None),
            failed=count(Event.decision.like("Failed%")),
            duplicates=duplicates,
            sim=simulator.status,
        )


@app.get("/health")
def health():
    with Session() as s:
        s.execute(select(1))
    if time.time() - heartbeat > 8:
        raise HTTPException(503, "Worker unavailable")
    return {"database": "ok", "engine": db.dialect.name, "worker": "ok"}


@app.get("/api/stream")
async def stream():
    async def generate():
        yield "retry: 1000\n\n"
        while not shutdown.is_set():
            yield "data: " + json.dumps(await asyncio.to_thread(snapshot)) + "\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/")
def root():
    return {
        "service": "IncidentIQ API",
        "docs": "/docs",
        "health": "/health",
        "frontend": "http://127.0.0.1:5173",
    }

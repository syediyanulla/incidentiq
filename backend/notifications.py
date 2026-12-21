import logging, time
from sqlalchemy import select
from database import Session, write_session
from models import Incident, public

log = logging.getLogger("uvicorn.error")


def notify(client, url):
    with Session() as s:
        i = s.scalar(
            select(Incident)
            .where(Incident.delivery == "Pending", Incident.due <= time.time())
            .order_by(Incident.id)
        )
        if not i:
            return
        payload = public(i)
    # Never hold a database writer while waiting on an external service.
    delivery = "In-app"
    if url:
        try:
            client.post(
                url, json=payload, headers={"Idempotency-Key": str(payload["id"])}
            ).raise_for_status()
            delivery = "Sent"
        except Exception:
            delivery = "Pending"
    with write_session() as s:
        i = s.get(Incident, payload["id"])
        i.delivery = delivery
        if delivery == "Pending":
            i.retries += 1
            i.due = time.time() + 2**i.retries
            if i.retries >= 5:
                i.delivery = "Failed"
            log.warning("webhook failed incident=%s attempt=%s", i.id, i.retries)

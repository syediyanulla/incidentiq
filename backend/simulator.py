"""Lightweight HTTP fleet. Queue head survives lost acknowledgements in memory."""

import time, uuid, math, logging, os
from collections import deque
import httpx

commands = deque()
status = {"buffered": 0, "paused": False, "replayed": 0}


def run(stop):
    queues = [deque() for _ in range(8)]
    next_warning = 0
    until = 0
    n = 0
    with httpx.Client(timeout=2, trust_env=False) as client:
        while not stop.is_set():
            n += 1
            action = commands.popleft() if commands else ""
            if action == "disconnect":
                until = time.time() + 20
            for j, q in enumerate(queues):
                temp = round(44 + j * 3 + 11 * math.sin(n / 3 + j), 1)
                if j == 0 and action == "heat":
                    temp = 94
                if j == 2 and n % 40 in [1, 2, 3]:
                    temp = 86
                event = dict(
                    id=uuid.uuid4().hex,
                    device=f"UNIT-{j+1:02}",
                    at=time.time(),
                    kind="fault" if j == 4 and n % 60 == 1 else "reading",
                    payload=dict(
                        site=["Peenya", "Whitefield", "Hebbal", "Electronic City"][
                            j % 4
                        ],
                        temperature=temp,
                        battery=96 - j * 6,
                    ),
                )
                q.append(event)
                if not j and action == "duplicate":
                    q.append(event)
                if not j and time.time() < until:
                    continue
                while q and not stop.is_set():
                    try:
                        res = client.post(
                            os.getenv("EVENT_URL", "http://127.0.0.1:8000/api/events"),
                            json=q[0],
                        )
                        res.raise_for_status()
                    except httpx.HTTPError as exc:
                        if not stop.is_set() and time.monotonic() >= next_warning:
                            code = getattr(
                                getattr(exc, "response", None), "status_code", ""
                            )
                            logging.warning(
                                "Simulator buffering events (%s %s). Check ingestion endpoint.",
                                type(exc).__name__,
                                code,
                            )
                            next_warning = time.monotonic() + 15
                        break
                    if q[0]["at"] < event["at"]:
                        status["replayed"] += 1
                    q.popleft()
            status.update(buffered=sum(map(len, queues)), paused=time.time() < until)
            stop.wait(2)

from notifications import notify
import time, pytest, httpx
import engine as core
import main
from sqlalchemy import create_engine, select


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    db = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    monkeypatch.setattr(core, "db", db)
    core.Session.configure(bind=db)
    core.setup()
    yield
    db.dispose()
    core.Session.configure(bind=main_db)


main_db = core.db


def event(key="1", temp=88, delay=0):
    return dict(
        id=key,
        device="sensor",
        at=time.time() - delay,
        kind="reading",
        payload={"temperature": temp},
    )


def test_duplicate_and_conflict():
    x = event()
    assert core.accept(x) == "accepted"
    assert core.accept(x) == "duplicate"
    assert core.accept(event(temp=50)) == "conflict"
    assert main.snapshot()["total"] == 1


def test_restart_and_lifecycle():
    core.accept(event())
    core.db.dispose()
    core.accept(event("2"))
    core.tick()
    i = main.snapshot()["incidents"][0]
    assert i["hits"] == 2 and len(main.detail(i["id"])["events"]) == 2
    with pytest.raises(main.HTTPException):
        main.change(i["id"], "resolve")
    main.change(i["id"], "ack")
    main.change(i["id"], "resolve")
    core.accept(event("3"))
    core.tick()
    assert len(main.snapshot()["incidents"]) == 2


def test_late():
    core.accept(event(temp=25))
    core.accept(event("old", delay=90))
    core.tick()
    d = main.snapshot()
    assert not d["incidents"] and d["devices"][0]["latest"]["temperature"] == 25


def test_offline():
    core.accept(event(temp=10))
    with core.Session.begin() as s:
        s.get(core.Device, "sensor").seen -= 20
    core.tick()
    core.tick()
    assert main.snapshot()["incidents"][0]["hits"] == 1


def test_invalid():
    with pytest.raises(ValueError):
        main.Incoming(**event(temp=5000))


def test_unavailable_webhook():
    core.accept(event())
    core.tick()
    with httpx.Client(
        transport=httpx.MockTransport(lambda req: httpx.Response(503))
    ) as c:
        notify(c, "http://test/")
    i = main.snapshot()["incidents"][0]
    assert i["retries"] == 1 and i["delivery"] == "Pending"


def test_failed_processing(monkeypatch):
    core.accept(event())

    def broken(*args):
        raise RuntimeError()

    with monkeypatch.context() as m:
        m.setattr(core, "evaluate", broken)
        core.tick()
    assert main.snapshot()["pending"] == 1
    core.tick()
    assert main.snapshot()["incidents"][0]["hits"] == 1


def test_burst():
    for j in range(105):
        core.accept(event(str(j), 20))
    core.tick()
    assert main.snapshot()["pending"] == 5
    core.tick()
    assert main.snapshot()["pending"] == 0


def test_parallel_writers_and_snapshots():
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(core.accept, event(str(j))) for j in range(45)]
        jobs.extend(
            pool.submit(fn) for _ in range(6) for fn in (core.tick, main.snapshot)
        )
        for job in jobs:
            job.result()
    core.tick()
    data = main.snapshot()
    assert data["failed"] == 0 and data["pending"] == 0 and data["total"] == 45
    assert len(data["incidents"]) == 1

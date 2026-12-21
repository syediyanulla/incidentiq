import os
from pathlib import Path
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
url = os.getenv("DATABASE_URL") or "sqlite:///" + (ROOT / "fleet.db").as_posix()
db = create_engine(
    url,
    pool_pre_ping=True,
    connect_args={"timeout": 20} if url.startswith("sqlite") else {},
)
Session = sessionmaker(db)


@contextmanager
def write_session():
    with Session.begin() as session:
        # Reserve the SQLite writer before reading to avoid lock upgrades.
        if session.get_bind().dialect.name == "sqlite":
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield session

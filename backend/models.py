from sqlalchemy import Column, Integer, String, Float, JSON, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Device(Base):
    __tablename__ = "devices"
    id = Column(String, primary_key=True)
    site = Column(String)
    seen = Column(Float)
    latest = Column(JSON)


class Event(Base):
    __tablename__ = "events"
    id = Column(String, primary_key=True)
    device = Column(String, index=True)
    at = Column(Float)
    received = Column(Float, index=True)
    kind = Column(String)
    payload = Column(JSON)
    decision = Column(String, index=True)
    attempts = Column(Integer, default=0)
    links = Column(JSON, default=list)


class Rule(Base):
    __tablename__ = "rules"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    kind = Column(String)
    op = Column(String)
    value = Column(Float)
    target = Column(String)
    enabled = Column(Boolean, default=True)


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True)
    active = Column(String, unique=True)
    device = Column(String)
    rule = Column(Integer)
    name = Column(String)
    reason = Column(String)
    state = Column(String, default="Open")
    opened = Column(Float)
    updated = Column(Float)
    acknowledged = Column(Float)
    resolved = Column(Float)
    hits = Column(Integer)
    delivery = Column(String, default="Pending")
    retries = Column(Integer, default=0)
    due = Column(Float, default=0)


def public(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

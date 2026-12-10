import os
from collections.abc import Iterator

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, Integer, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

DEMO = os.getenv("FRESHERFLOW_DEMO") == "1"
DATABASE_URL = os.getenv("DATABASE_URL") or (
    "sqlite:///./demo.sqlite" if DEMO else "postgresql+psycopg://fresherflow@db/fresherflow"
)
# Supabase copies a generic PostgreSQL URI. SQLAlchemy defaults that URI to psycopg2.
for scheme in ("postgresql://", "postgres://"):
    if DATABASE_URL.startswith(scheme):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL.removeprefix(scheme)
        break
engine = create_engine(DATABASE_URL, pool_pre_ping=True)


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(240))
    company: Mapped[str] = mapped_column(String(160))
    location: Mapped[str] = mapped_column(String(200))
    mode: Mapped[str] = mapped_column(String(32))
    kind: Mapped[str] = mapped_column(String(32), index=True)
    source: Mapped[str] = mapped_column(String(100))
    url: Mapped[str] = mapped_column(String(2000))
    posted: Mapped[str | None] = mapped_column(String(40))
    verified: Mapped[str] = mapped_column(String(40))
    first_seen: Mapped[str | None] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(Text)
    skills: Mapped[list] = mapped_column(JSON)
    salary: Mapped[int | None] = mapped_column(Integer)
    currency: Mapped[str | None] = mapped_column(String(8))
    period: Mapped[str | None] = mapped_column(String(16))
    eligibility: Mapped[str] = mapped_column(String(220))
    category: Mapped[str] = mapped_column(String(32), default="Jobs", index=True)
    deadline: Mapped[str | None] = mapped_column(String(40))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    demo: Mapped[bool] = mapped_column(Boolean, default=False)
    embedding: Mapped[list | None] = mapped_column(Vector(384).with_variant(JSON, "sqlite"))


class Workspace(Base):
    __tablename__ = "workspaces"

    subject: Mapped[str] = mapped_column(String(100), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    __mapper_args__ = {"version_id_col": revision}


def session() -> Iterator[Session]:
    with Session(engine) as db:
        yield db


class AlertPreference(Base):
    __tablename__ = "alert_preferences"

    subject: Mapped[str] = mapped_column(String(100), primary_key=True)
    email: Mapped[str] = mapped_column(String(254))
    cadence: Mapped[str] = mapped_column(String(10))
    since: Mapped[str] = mapped_column(String(40))


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject: Mapped[str | None] = mapped_column(String(100), index=True)
    action: Mapped[str] = mapped_column(String(40))
    occurred: Mapped[str] = mapped_column(String(40))


class MessageSubscription(Base):
    __tablename__ = "message_subscriptions"
    __table_args__ = (
        UniqueConstraint("channel", "destination"),
        UniqueConstraint("channel", "challenge"),
    )

    subject: Mapped[str] = mapped_column(String(100), primary_key=True)
    channel: Mapped[str] = mapped_column(String(12), primary_key=True)
    destination: Mapped[str | None] = mapped_column(String(40))
    challenge: Mapped[str | None] = mapped_column(String(64))
    expires: Mapped[str | None] = mapped_column(String(40))
    since: Mapped[str] = mapped_column(String(40))

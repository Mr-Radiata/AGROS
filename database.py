import os
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import (
    MetaData,
    Table,
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
    JSON,
    DateTime,
    Index,
    create_engine,
    event,
)
from sqlalchemy.dialects.postgresql import JSONB

base = Path(os.environ.get("AGROSALT_DATA", Path(__file__).parent / "instance"))
base.mkdir(parents=True, exist_ok=True)

DEFAULT_PG_URL = "postgresql+psycopg://agros@127.0.0.1:5432/agros"
DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_PG_URL)

engine_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("postgresql"):
    engine_kwargs.update(pool_size=10, max_overflow=20, pool_recycle=1800)

engine = create_engine(DATABASE_URL, **engine_kwargs)
meta = MetaData()
JsonType = JSON().with_variant(JSONB(), "postgresql")


def pk():
    return Column("id", Integer, primary_key=True)


def org_ref():
    return Column(
        "org",
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


def timestamp():
    return datetime.now(timezone.utc)


orgs = Table(
    "organizations",
    meta,
    pk(),
    Column("name", String(120), nullable=False),
    Column("kind", String(30)),
    Column("demo", Boolean, default=False),
    Column("plan", String(30), default="Basic"),
    Index("idx_organizations_plan", "plan"),
)

users = Table(
    "users",
    meta,
    pk(),
    org_ref(),
    Column("email", String(180), unique=True, nullable=False),
    Column("password", String(255)),
    Column("role", String(24)),
    Index("idx_users_org_role", "org", "role"),
)

entries = Table(
    "records",
    meta,
    pk(),
    org_ref(),
    Column("kind", String(24), nullable=False),
    Column("data", JsonType, nullable=False),
    Column("created", DateTime(timezone=True), default=timestamp),
    Index("idx_records_org_kind_id", "org", "kind", "id"),
    Index("idx_records_org_kind_created", "org", "kind", "created"),
)

events = Table(
    "telemetry_events",
    meta,
    Column(
        "device",
        Integer,
        ForeignKey("records.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("event", String(100), primary_key=True),
)

demo_snapshots = Table(
    "demo_snapshots",
    meta,
    pk(),
    Column("key", String(64), unique=True, nullable=False),
    Column("payload", JsonType, nullable=False),
    Column("updated_at", DateTime(timezone=True), default=timestamp),
)

if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def sqlite_options(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=10000")

from sqlalchemy import (
    Table,
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    Index,
)
from database import meta, pk, org_ref, JsonType

fields = Table(
    "pilot_fields",
    meta,
    pk(),
    org_ref(),
    Column("version", Integer, nullable=False),
    Column("active", Boolean, nullable=False),
    Column("details", JsonType, nullable=False),
)
versions = Table(
    "pilot_field_versions",
    meta,
    pk(),
    Column("field", ForeignKey("pilot_fields.id"), nullable=False),
    Column("version", Integer, nullable=False),
    Column("geometry", JsonType, nullable=False),
    Column("metrics", JsonType, nullable=False),
    UniqueConstraint("field", "version"),
)
jobs = Table(
    "pilot_jobs",
    meta,
    pk(),
    Column(
        "revision", ForeignKey("pilot_field_versions.id"), nullable=False, index=True
    ),
    Column("slot", Integer, nullable=False),
    Column("status", String(30), nullable=False),
    Column("due", Integer, nullable=False),
    Column("attempt", Integer, nullable=False, default=0),
    Column("message", String(240)),
    UniqueConstraint("revision", "slot"),
    Index("pilot_dispatch", "status", "due"),
)
observations = Table(
    "pilot_observations",
    meta,
    pk(),
    Column("revision", ForeignKey("pilot_field_versions.id"), nullable=False),
    Column("scene", String(180), nullable=False),
    Column("day", String(10), nullable=False),
    Column("result", JsonType, nullable=False),
    UniqueConstraint("revision", "scene"),
)
weather = Table(
    "pilot_weather",
    meta,
    pk(),
    Column("revision", ForeignKey("pilot_field_versions.id"), nullable=False),
    Column("kind", String(12), nullable=False),
    Column("fetched", Integer, nullable=False),
    Column("data", JsonType, nullable=False),
    UniqueConstraint("revision", "kind"),
)

notes = Table(
    "pilot_field_notes",
    meta,
    pk(),
    org_ref(),
    Column("field", ForeignKey("pilot_fields.id"), nullable=False, index=True),
    Column("kind", String(20), nullable=False),
    Column("status", String(20), nullable=False),
    Column("payload", JsonType, nullable=False),
)

alerts = Table(
    "pilot_alerts",
    meta,
    pk(),
    Column("revision", ForeignKey("pilot_field_versions.id"), nullable=False),
    Column("day", String(10), nullable=False),
    Column("indicator", String(40), nullable=False),
    Column("status", String(16), nullable=False),
    Column("evidence", JsonType, nullable=False),
    UniqueConstraint("revision", "day", "indicator"),
)


def install_schema(c):
    meta.create_all(c)
    if c.dialect.name == "postgresql":
        c.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS postgis")
        c.exec_driver_sql("""CREATE INDEX IF NOT EXISTS pilot_revision_spatial ON pilot_field_versions
                          USING gist(ST_SetSRID(ST_GeomFromGeoJSON(geometry::text),4326))""")


def migrate():
    from alembic import command
    from alembic.config import Config
    from pathlib import Path

    command.upgrade(Config(str(Path(__file__).with_name("alembic.ini"))), "head")


if __name__ == "__main__":
    migrate()

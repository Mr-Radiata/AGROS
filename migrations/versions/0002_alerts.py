"""Persist dated weather evidence and preserve existing invitations."""

from alembic import op
from pilot_store import alerts
from experience import invites

revision = "0002_alerts"
down_revision = "0001_field_monitoring"
branch_labels = None
depends_on = None


def upgrade():
    for t in (alerts, invites):
        t.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError(
        "Tiklash uchun migratsiyadan oldingi zaxira nusxasidan foydalaning."
    )

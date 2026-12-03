"""Add field monitoring alongside existing organization accounts and water records."""

from alembic import op
import pilot_store
import support

revision = "0001_field_monitoring"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    pilot_store.install_schema(op.get_bind())


def downgrade():
    raise RuntimeError(
        "Dalalar va kuzatuvlar saqlanadi. Oldingi versiya uchun zaxira nusxasini alohida bazaga tiklang."
    )

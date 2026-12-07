"""Store per-service corporate partner discount policies."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261201_0083"
down_revision = "20261201_0082"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("partner_programs", sa.Column("service_policies", JSONB, nullable=False, server_default="[]"))


def downgrade():
    op.drop_column("partner_programs", "service_policies")

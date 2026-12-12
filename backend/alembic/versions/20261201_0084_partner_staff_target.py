"""Allow a partner program to target an internal staff member."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "20261201_0084"
down_revision = "20261201_0083"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("partner_programs", sa.Column("staff_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True))


def downgrade():
    op.drop_column("partner_programs", "staff_user_id")

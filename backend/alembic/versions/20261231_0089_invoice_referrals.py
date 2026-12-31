"""Keep optional second and third referral snapshots on each invoice."""
from alembic import op
import sqlalchemy as sa

revision = "20261231_0089"
down_revision = "20261229_0088"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("billing_invoices", sa.Column("additional_referrals", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("billing_invoices", "additional_referrals")

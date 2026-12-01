"""Add explicit fixed-price/discount eligibility control to billing items."""

from alembic import op
import sqlalchemy as sa


revision = "20261201_0085"
down_revision = "20261201_0084"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "billing_item_configs",
        sa.Column("discount_allowed", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    op.drop_column("billing_item_configs", "discount_allowed")

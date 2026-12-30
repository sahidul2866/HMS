"""Per-test prices and immutable report estimates for diagnostic billing."""
from alembic import op
import sqlalchemy as sa

revision = "20261229_0088"
down_revision = "20261212_0087"
branch_labels = None
depends_on = None


def upgrade():
    for name in ("urgent_price", "stat_price"):
        op.add_column("billing_item_configs", sa.Column(name, sa.Numeric(12, 2)))
    for name in ("normal_hours", "urgent_hours", "stat_hours"):
        op.add_column("billing_item_configs", sa.Column(name, sa.Integer()))
    op.add_column("billing_invoice_items", sa.Column("priority", sa.String(12)))
    op.add_column("billing_invoice_items", sa.Column("delivery_hours", sa.Integer()))
    for table in ("billing_invoice_items", "lab_orders", "radiology_orders"):
        op.add_column(table, sa.Column("report_due_at", sa.DateTime(timezone=True)))


def downgrade():
    for table in ("billing_invoice_items", "lab_orders", "radiology_orders"):
        op.drop_column(table, "report_due_at")
    for name in ("priority", "delivery_hours"):
        op.drop_column("billing_invoice_items", name)
    for name in ("urgent_price", "stat_price", "normal_hours", "urgent_hours", "stat_hours"):
        op.drop_column("billing_item_configs", name)

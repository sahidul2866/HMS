"""Allow sample collection to persist legacy OPD investigation orders."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision = "20261206_0081"
down_revision = "20261206_0080"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("diagnostic_samples", "lab_order_id", existing_type=UUID(as_uuid=True), nullable=True)
    op.alter_column("diagnostic_samples", "lab_order_item_id", existing_type=UUID(as_uuid=True), nullable=True)
    op.add_column("diagnostic_samples", sa.Column("legacy_order_id", UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_diagnostic_samples_legacy_order", "diagnostic_samples", "opd_visit_orders", ["legacy_order_id"], ["id"])
    op.create_index("ix_diagnostic_samples_legacy_order_id", "diagnostic_samples", ["legacy_order_id"])


def downgrade() -> None:
    op.drop_index("ix_diagnostic_samples_legacy_order_id", table_name="diagnostic_samples")
    op.drop_constraint("fk_diagnostic_samples_legacy_order", "diagnostic_samples", type_="foreignkey")
    op.drop_column("diagnostic_samples", "legacy_order_id")
    op.alter_column("diagnostic_samples", "lab_order_item_id", existing_type=UUID(as_uuid=True), nullable=False)
    op.alter_column("diagnostic_samples", "lab_order_id", existing_type=UUID(as_uuid=True), nullable=False)

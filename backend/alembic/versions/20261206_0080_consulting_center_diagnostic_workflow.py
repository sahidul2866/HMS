"""Add sample collection and report delivery records for the consulting-center flow."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision = "20261206_0080"
down_revision = "20261202_0091"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "diagnostic_samples",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("branch_id", UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
        sa.Column("patient_id", UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("visit_id", UUID(as_uuid=True), sa.ForeignKey("opd_visits.id"), nullable=True),
        sa.Column("lab_order_id", UUID(as_uuid=True), sa.ForeignKey("lab_orders.id"), nullable=False),
        sa.Column("lab_order_item_id", UUID(as_uuid=True), sa.ForeignKey("lab_order_items.id"), nullable=False),
        sa.Column("specimen_type", sa.String(60), nullable=False),
        sa.Column("sample_barcode", sa.String(120), nullable=False),
        sa.Column("destination", sa.String(120), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="collected"),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("collected_by_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("handed_over_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("handed_over_by_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.UniqueConstraint("sample_barcode", name="uq_diagnostic_samples_sample_barcode"),
    )
    op.create_index("ix_diagnostic_samples_sample_barcode", "diagnostic_samples", ["sample_barcode"])

    op.create_table(
        "report_deliveries",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("branch_id", UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
        sa.Column("patient_id", UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("invoice_id", UUID(as_uuid=True), sa.ForeignKey("billing_invoices.id"), nullable=False),
        sa.Column("lab_order_id", UUID(as_uuid=True), sa.ForeignKey("lab_orders.id"), nullable=True),
        sa.Column("radiology_order_id", UUID(as_uuid=True), sa.ForeignKey("radiology_orders.id"), nullable=True),
        sa.Column("report_number", sa.String(80), nullable=False),
        sa.Column("report_type", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="ready"),
        sa.Column("delivered_to", sa.String(180), nullable=True),
        sa.Column("receiver_relation", sa.String(80), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_by_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("envelope_label_printed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
    )
    op.create_index("ix_report_deliveries_report_number", "report_deliveries", ["report_number"])


def downgrade() -> None:
    op.drop_index("ix_report_deliveries_report_number", table_name="report_deliveries")
    op.drop_table("report_deliveries")
    op.drop_index("ix_diagnostic_samples_sample_barcode", table_name="diagnostic_samples")
    op.drop_table("diagnostic_samples")

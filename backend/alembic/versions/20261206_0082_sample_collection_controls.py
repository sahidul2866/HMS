"""Add M15 collection controls and specimen handover fields."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision = "20261206_0082"
down_revision = "20261206_0081"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = "diagnostic_samples"
    for column in (
        sa.Column("container_type", sa.String(80), nullable=True),
        sa.Column("collection_site", sa.String(120), nullable=True),
        sa.Column("fasting_status", sa.String(30), nullable=True),
        sa.Column("repeat_reason", sa.String(80), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_by_user_id", UUID(as_uuid=True), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("received_by_user_id", UUID(as_uuid=True), nullable=True),
    ):
        op.add_column(table, column)
    op.create_foreign_key("fk_diagnostic_samples_rejected_by", table, "users", ["rejected_by_user_id"], ["id"])
    op.create_foreign_key("fk_diagnostic_samples_received_by", table, "users", ["received_by_user_id"], ["id"])


def downgrade() -> None:
    table = "diagnostic_samples"
    op.drop_constraint("fk_diagnostic_samples_received_by", table, type_="foreignkey")
    op.drop_constraint("fk_diagnostic_samples_rejected_by", table, type_="foreignkey")
    for name in ("received_by_user_id", "received_at", "rejected_by_user_id", "rejected_at", "repeat_reason", "fasting_status", "collection_site", "container_type"):
        op.drop_column(table, name)

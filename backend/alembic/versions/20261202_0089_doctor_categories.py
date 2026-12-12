"""Add branch-scoped doctor category master data."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20261202_0089"
down_revision = "20261202_0088"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "doctor_categories",
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.UniqueConstraint("branch_id", "code", name="uq_doctor_categories_branch_code"),
    )
    op.create_index("ix_doctor_categories_code", "doctor_categories", ["code"])


def downgrade() -> None:
    op.drop_index("ix_doctor_categories_code", table_name="doctor_categories")
    op.drop_table("doctor_categories")

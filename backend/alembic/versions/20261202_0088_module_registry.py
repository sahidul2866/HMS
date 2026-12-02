"""Add branch-scoped module registry and activation workflow."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20261202_0088"
down_revision = "20261201_0087"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "module_registry_entries",
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
        sa.Column("module_code", sa.String(length=10), nullable=False),
        sa.Column("module_name", sa.String(length=180), nullable=False),
        sa.Column("version", sa.String(length=40), nullable=False, server_default="1.0.0"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("activation_status", sa.String(length=30), nullable=False, server_default="disabled"),
        sa.Column("requested_enabled", sa.Boolean(), nullable=True),
        sa.Column("phase", sa.String(length=80), nullable=False),
        sa.Column("tenant_scope", sa.String(length=80), nullable=False, server_default="branch"),
        sa.Column("branch_scope", sa.String(length=80), nullable=False, server_default="assigned"),
        sa.Column("route_manifest", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("event_manifest", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("permission_manifest", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("report_manifest", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("config_schema", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("ai_capabilities", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("data_classification", sa.String(length=80), nullable=False, server_default="operational"),
        sa.Column("migration_version", sa.String(length=40), nullable=True),
        sa.Column("compatibility_range", sa.String(length=80), nullable=False, server_default=">=1.0.0"),
        sa.Column("owner", sa.String(length=160), nullable=False, server_default="DDT IHMS"),
        sa.Column("request_reason", sa.Text(), nullable=True),
        sa.Column("activation_requested_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("activation_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.UniqueConstraint("branch_id", "module_code", name="uq_module_registry_branch_code"),
    )
    op.create_index("ix_module_registry_entries_module_code", "module_registry_entries", ["module_code"])


def downgrade() -> None:
    op.drop_index("ix_module_registry_entries_module_code", table_name="module_registry_entries")
    op.drop_table("module_registry_entries")

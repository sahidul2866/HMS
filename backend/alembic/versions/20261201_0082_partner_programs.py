"""Add corporate and community partner discount programs."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "20261201_0082"
down_revision = "20261201_0081"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "partner_programs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("branch_id", UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("partner_type", sa.String(40), nullable=False),
        sa.Column("organization_name", sa.String(180)),
        sa.Column("description", sa.Text()),
        sa.Column("contract_attachment_reference", sa.String(500)),
        sa.Column("discount_type", sa.String(20), nullable=False, server_default="percentage"),
        sa.Column("discount_value", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("service_scope", JSONB, nullable=False, server_default="[\"opd_consultation\"]"),
        sa.Column("evidence_types", JSONB, nullable=False, server_default="[\"member_id\"]"),
        sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("valid_from", sa.Date()), sa.Column("valid_until", sa.Date()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", UUID(as_uuid=True)), sa.Column("updated_by", UUID(as_uuid=True)),
        sa.UniqueConstraint("branch_id", "code", name="uq_partner_programs_branch_code"),
    )
    op.create_table(
        "patient_partner_enrollments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("branch_id", UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
        sa.Column("patient_id", UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("partner_program_id", UUID(as_uuid=True), sa.ForeignKey("partner_programs.id"), nullable=False),
        sa.Column("member_identifier", sa.String(80)), sa.Column("relationship_type", sa.String(40)),
        sa.Column("evidence_type", sa.String(40)), sa.Column("evidence_reference", sa.String(120)),
        sa.Column("issuer_or_committee", sa.String(180)), sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("verified_by", UUID(as_uuid=True)), sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("rejection_reason", sa.Text()), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", UUID(as_uuid=True)), sa.Column("updated_by", UUID(as_uuid=True)),
        sa.UniqueConstraint("patient_id", "partner_program_id", name="uq_patient_partner_enrollment"),
    )


def downgrade():
    op.drop_table("patient_partner_enrollments")
    op.drop_table("partner_programs")

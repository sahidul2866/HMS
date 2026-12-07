"""Add M15 origin and scheduled collection context."""

from alembic import op
import sqlalchemy as sa


revision = "20261206_0083"
down_revision = "20261206_0082"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = "diagnostic_samples"
    for column in (
        sa.Column("patient_origin", sa.String(30), nullable=True),
        sa.Column("ward_cabin", sa.String(120), nullable=True),
        sa.Column("collection_phase", sa.String(40), nullable=True),
        sa.Column("phase_interval_minutes", sa.Integer(), nullable=True),
        sa.Column("scheduled_collection_at", sa.DateTime(timezone=True), nullable=True),
    ):
        op.add_column(table, column)


def downgrade() -> None:
    table = "diagnostic_samples"
    for name in ("scheduled_collection_at", "phase_interval_minutes", "collection_phase", "ward_cabin", "patient_origin"):
        op.drop_column(table, name)

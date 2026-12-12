"""Store whether an appointment is new or a follow-up visit."""

import sqlalchemy as sa
from alembic import op


revision = "20261201_0087"
down_revision = "20261201_0086"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "appointments",
        sa.Column("visit_type", sa.String(length=20), nullable=False, server_default="new"),
    )


def downgrade() -> None:
    op.drop_column("appointments", "visit_type")

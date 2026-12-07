"""Set the default OPD follow-up validity to three days.

Existing doctor-specific values are intentionally preserved.
"""

from alembic import op


revision = "20261201_0086"
down_revision = "20261201_0085"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "opd_follow_up_days",
        server_default="3",
    )


def downgrade() -> None:
    op.alter_column(
        "users",
        "opd_follow_up_days",
        server_default="30",
    )

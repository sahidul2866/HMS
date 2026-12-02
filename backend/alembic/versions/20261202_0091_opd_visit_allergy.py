"""Add allergy field to OPD visits."""

import sqlalchemy as sa
from alembic import op


revision = "20261202_0091"
down_revision = "20261202_0090"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("opd_visits", sa.Column("allergy", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("opd_visits", "allergy")

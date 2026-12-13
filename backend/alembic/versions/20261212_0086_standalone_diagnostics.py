"""Allow report delivery in hospitals without Billing."""
from alembic import op
import sqlalchemy as sa

revision = '20261212_0086'
down_revision = '20261212_0085'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('report_deliveries', 'invoice_id', nullable=True)


def downgrade():
    # Never discard deliveries made by a standalone Diagnostics deployment.
    connection = op.get_bind()
    if connection.scalar(sa.text('SELECT count(*) FROM report_deliveries WHERE invoice_id IS NULL')):
        raise RuntimeError('Standalone report deliveries must be reconciled before downgrade')
    op.alter_column('report_deliveries', 'invoice_id', nullable=False)

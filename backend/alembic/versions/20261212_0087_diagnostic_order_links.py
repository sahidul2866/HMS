"""Link diagnostic intake lines to clinical department worklists."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20261212_0087'
down_revision = '20261212_0086'
branch_labels = None
depends_on = None


def upgrade():
    for column, table in [('lab_order_id','lab_orders'), ('radiology_order_id','radiology_orders')]:
        op.add_column('pharmacy_investigation_items', sa.Column(column, postgresql.UUID(as_uuid=True), sa.ForeignKey(table+'.id'), nullable=True))


def downgrade():
    op.drop_column('pharmacy_investigation_items', 'radiology_order_id')
    op.drop_column('pharmacy_investigation_items', 'lab_order_id')

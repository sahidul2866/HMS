"""Add retry keys and pending payment state without altering historical amounts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
revision='20261201_0081'
down_revision='20261201_0080'
branch_labels=None
depends_on=None
def upgrade():
    for table in ['billing_invoices','billing_payments']:
        op.add_column(table,sa.Column('request_id',UUID(as_uuid=True),nullable=True))
        op.add_column(table,sa.Column('request_hash',sa.String(64),nullable=True))
        op.create_unique_constraint('uq_'+table+'_request_id',table,['request_id'])
    op.add_column('billing_payments',sa.Column('status',sa.String(20),nullable=False,server_default='settled'))
    op.add_column('billing_payments',sa.Column('payment_details',sa.JSON(),nullable=True))
    op.add_column('billing_payments',sa.Column('settled_at',sa.DateTime(timezone=True),nullable=True))
def downgrade():
    for field in ['settled_at','payment_details','status']: op.drop_column('billing_payments',field)
    for table in ['billing_payments','billing_invoices']:
        op.drop_constraint('uq_'+table+'_request_id',table,type_='unique')
        op.drop_column(table,'request_hash');op.drop_column(table,'request_id')

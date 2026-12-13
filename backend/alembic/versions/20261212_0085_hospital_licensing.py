"""Hospital-bound signed module subscription."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20261212_0085'
down_revision = '20261208_0084'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('hospital_license',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('token', sa.Text(), nullable=False),
        sa.Column('issued_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('activated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('activated_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint('id = 1', name='singleton'))


def downgrade():
    op.drop_table('hospital_license')

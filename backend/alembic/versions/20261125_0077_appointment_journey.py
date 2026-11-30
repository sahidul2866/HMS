"""Separate appointment billing, attendance and nursing readiness."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from uuid import uuid4
revision = "20261125_0077"
down_revision = "20261125_0076"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("opd_visits", sa.Column("billing_serial_required", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("opd_visits", sa.Column("attendance_status", sa.String(30), nullable=False, server_default="present"))
    op.add_column("opd_visits", sa.Column("nursing_assessed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("opd_visits", sa.Column("nursing_assessed_by", postgresql.UUID(as_uuid=True), nullable=True))
    conn=op.get_bind()
    conn.execute(sa.text("INSERT INTO permissions (id,code,module,action,description,is_active) VALUES (:id,'opd.nursing.assess','opd','nursing.assess','Assess OPD patients before consultation',true) ON CONFLICT (code) DO NOTHING"),{"id":uuid4()})
    conn.execute(sa.text("INSERT INTO role_permissions (role_id,permission_id) SELECT r.id,p.id FROM roles r CROSS JOIN permissions p WHERE r.code IN ('SUPER_ADMIN','NURSE') AND p.code='opd.nursing.assess' ON CONFLICT DO NOTHING"))

def downgrade():
    for column in ["nursing_assessed_by","nursing_assessed_at","attendance_status","billing_serial_required"]:
        op.drop_column("opd_visits",column)

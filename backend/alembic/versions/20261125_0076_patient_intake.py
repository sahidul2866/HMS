"""Preserve reported ages and make registration retries idempotent."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = "20261125_0076"
down_revision = "20261101_0075"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("patients", "first_name", type_=sa.String(200), existing_type=sa.String(100))
    op.add_column("patients", sa.Column("reported_age_value", sa.Integer(), nullable=True))
    op.add_column("patients", sa.Column("reported_age_unit", sa.String(10), nullable=True))
    op.add_column("patients", sa.Column("age_reference_date", sa.Date(), nullable=True))
    op.add_column("patients", sa.Column("registration_request_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_unique_constraint("uq_patients_registration_request_id", "patients", ["registration_request_id"])
    op.execute("""CREATE INDEX ix_patients_mobile_exact ON patients ((CASE
      WHEN regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') LIKE '00880%' THEN substr(regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g'), 5)
      WHEN regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') LIKE '880%' THEN substr(regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g'), 3)
      ELSE regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') END), branch_id)""")


def downgrade():
    op.drop_index("ix_patients_mobile_exact", table_name="patients")
    op.drop_constraint("uq_patients_registration_request_id", "patients", type_="unique")
    for name in ["registration_request_id", "age_reference_date", "reported_age_unit", "reported_age_value"]:
        op.drop_column("patients", name)
    # Keep expanded name capacity to avoid truncating names on rollback.

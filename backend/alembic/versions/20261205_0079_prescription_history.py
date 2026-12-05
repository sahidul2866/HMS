"""Append-only prescription revisions and lifecycle events (finalize / amend history).

Idempotent: databases that already have these tables (e.g. built from another branch) are left untouched.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "20261205_0079"
down_revision = "20261128_0078"
branch_labels = None
depends_on = None


def _base():
    return [
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", UUID(as_uuid=True)),
        sa.Column("updated_by", UUID(as_uuid=True)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    ]


def upgrade():
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "prescription_revisions" not in existing:
        op.create_table(
            "prescription_revisions",
            *_base(),
            sa.Column("visit_id", UUID(as_uuid=True), sa.ForeignKey("opd_visits.id"), nullable=False, index=True),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False),
            sa.Column("doctor_id", UUID(as_uuid=True), sa.ForeignKey("users.id")),
            sa.Column("reason", sa.Text()),
            sa.Column("snapshot", sa.JSON(), nullable=False),
            sa.Column("signed_at", sa.DateTime(timezone=True)),
            sa.UniqueConstraint("visit_id", "version", name="uq_prescription_visit_version"),
        )
    if "prescription_events" not in existing:
        op.create_table(
            "prescription_events",
            *_base(),
            sa.Column("visit_id", UUID(as_uuid=True), sa.ForeignKey("opd_visits.id"), nullable=False, index=True),
            sa.Column("actor_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("kind", sa.String(40), nullable=False),
            sa.Column("detail", sa.JSON(), nullable=False),
        )
    op.execute(
        "CREATE OR REPLACE FUNCTION prescription_history_immutable() RETURNS trigger AS $$ "
        "BEGIN RAISE EXCEPTION 'Clinical history is append-only'; END; $$ LANGUAGE plpgsql"
    )
    for table in ("prescription_revisions", "prescription_events"):
        op.execute(f"DROP TRIGGER IF EXISTS clinical_history_immutable ON {table}")
        op.execute(
            f"CREATE TRIGGER clinical_history_immutable BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION prescription_history_immutable()"
        )


def downgrade():
    for table in ("prescription_events", "prescription_revisions"):
        op.execute(f"DROP TRIGGER IF EXISTS clinical_history_immutable ON {table}")
        op.drop_table(table)
    op.execute("DROP FUNCTION IF EXISTS prescription_history_immutable()")

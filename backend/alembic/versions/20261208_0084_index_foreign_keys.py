"""Index every single-column foreign key that has no index.

PostgreSQL does not index foreign keys automatically. Without these, child lookups
(e.g. billing_invoice_items by invoice or by OPD order) scan whole tables, which
made worklists and invoice screens take minutes on realistic data volumes.
"""
import hashlib

from alembic import op
import sqlalchemy as sa

revision = "20261208_0084"
down_revision = "20261206_0083"
branch_labels = None
depends_on = None

PREFIX = "ix_fk_"

UNINDEXED_FKS = """
SELECT DISTINCT c.conrelid::regclass::text AS tbl, a.attname AS col
FROM pg_constraint c
JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
JOIN pg_namespace n ON n.oid = (SELECT relnamespace FROM pg_class WHERE oid = c.conrelid)
WHERE c.contype = 'f' AND array_length(c.conkey, 1) = 1 AND n.nspname = 'public'
  AND NOT EXISTS (SELECT 1 FROM pg_index i WHERE i.indrelid = c.conrelid AND i.indkey[0] = c.conkey[1])
ORDER BY 1, 2
"""


def _index_name(table: str, column: str) -> str:
    name = f"{PREFIX}{table.strip(chr(34))}_{column}"
    if len(name) <= 63:
        return name
    digest = hashlib.sha1(name.encode()).hexdigest()[:8]
    return f"{name[:54]}_{digest}"


def upgrade():
    bind = op.get_bind()
    for table, column in bind.execute(sa.text(UNINDEXED_FKS)).all():
        op.execute(f'CREATE INDEX IF NOT EXISTS "{_index_name(table, column)}" ON {table} ("{column}")')
    # Fresh planner statistics so the new indexes are used immediately.
    op.execute("ANALYZE")


def downgrade():
    bind = op.get_bind()
    names = bind.execute(sa.text("SELECT indexname FROM pg_indexes WHERE schemaname='public' AND indexname LIKE :p"), {"p": PREFIX + "%"}).scalars().all()
    for name in names:
        op.execute(f'DROP INDEX IF EXISTS "{name}"')

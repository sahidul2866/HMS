"""Best-effort filler for any table the domain generators left empty."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import Boolean, Date, DateTime, Integer, Numeric, String, Text, select, text
from sqlalchemy.dialects.postgresql import UUID

from .core import NOW, TODAY, Inserter, money, pick, rng

SKIP = {"user_permissions", "alembic_version", "refresh_tokens", "patient_portal_refresh_tokens", "script_checkpoints", "roles", "permissions", "role_permissions"}


def _value(col, i):
    n, t = col.name, col.type
    if isinstance(t, (String, Text)):
        size = getattr(t, "length", None) or 200
        if "status" in n:
            v = "active"
        elif "email" in n:
            v = f"user{i}@dch.com.bd"
        elif "phone" in n or "mobile" in n:
            v = f"017{rng.randint(10000000, 99999999)}"
        elif n.endswith("code") or n.endswith("number"):
            v = f"{n[:3].upper()}-{i:05d}"
        elif "name" in n or "title" in n:
            v = f"Sample {n.replace('_', ' ')} {i}"
        else:
            v = f"{n.replace('_', ' ')} {i}"
        return v[:size]
    if isinstance(t, Boolean):
        return False
    if isinstance(t, Integer):
        return rng.randint(1, 10)
    if isinstance(t, Numeric):
        return money(rng.uniform(100, 5000))
    if isinstance(t, DateTime):
        return NOW - timedelta(days=rng.randint(0, 200))
    if isinstance(t, Date):
        return TODAY - timedelta(days=rng.randint(0, 200))
    return None


def build(db: Inserter, ctx, rows_per_table: int = 25) -> dict[str, str]:
    conn = db.conn
    result: dict[str, str] = {}
    for name, table in db.md.tables.items():
        if name in SKIP:
            continue
        if conn.execute(text(f'select exists(select 1 from "{name}")')).scalar():
            continue
        fk_pool, ok = {}, True
        for col in table.columns:
            for fk in col.foreign_keys:
                ref = fk.column
                ids = [r[0] for r in conn.execute(select(ref).limit(500))]
                if not ids and not col.nullable:
                    ok = False
                fk_pool[col.name] = ids
        if not ok:
            result[name] = "skipped (required parent empty)"
            continue
        rows = []
        for i in range(1, rows_per_table + 1):
            row = {}
            for col in table.columns:
                if col.name in ("id", "created_at", "updated_at", "created_by", "updated_by"):
                    continue
                if col.name in fk_pool:
                    row[col.name] = pick(fk_pool[col.name]) if fk_pool[col.name] else None
                elif col.name == "branch_id":
                    row[col.name] = ctx.branch_id
                elif not (isinstance(col.type, UUID)) and (not col.nullable or rng.random() < 0.7) and col.server_default is None:
                    row[col.name] = _value(col, i)
            rows.append(row)
        for attempt in ("full", "required-only"):
            sp = conn.begin_nested()
            try:
                if attempt == "required-only":
                    rows = [{k: v for k, v in r.items() if not table.c[k].nullable or k in fk_pool} for r in rows]
                db.insert(name, rows)
                sp.commit()
                result[name] = f"filled {len(rows)} ({attempt})"
                break
            except Exception as exc:  # noqa: BLE001
                sp.rollback()
                db.counts.pop(name, None)
                result[name] = f"failed: {str(exc).splitlines()[0][:160]}"
    return result

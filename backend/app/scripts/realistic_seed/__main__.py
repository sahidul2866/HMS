"""Wipe the database (keeping roles/permissions) and regenerate realistic data.

    cd backend
    RESEED_CONFIRM=YES PYTHONPATH=. .venv/Scripts/python.exe -m app.scripts.realistic_seed
"""
from __future__ import annotations

import os
import sys
import time
from types import SimpleNamespace

from sqlalchemy import create_engine, text

from app.core.config import get_settings

KEEP = ("alembic_version", "roles", "permissions", "role_permissions")


def wipe(engine) -> None:
    with engine.begin() as conn:
        tables = [r[0] for r in conn.execute(text("select tablename from pg_tables where schemaname='public'")) if r[0] not in KEEP]
        conn.execute(text("TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " RESTART IDENTITY CASCADE"))
    print(f"Truncated {len(tables)} tables")


def main() -> None:
    if os.environ.get("RESEED_CONFIRM") != "YES":
        sys.exit("Refusing to run: set RESEED_CONFIRM=YES (this deletes ALL data except roles/permissions).")
    engine = create_engine(get_settings().database_url)
    t0 = time.time()
    wipe(engine)

    from app.scripts import seed_access_control

    seed_access_control.main()
    # real (non-demo) configuration: profiles + patient assistant FAQs/rules; they look up branch "HQ", so run before org renames it
    from app.scripts import seed_configuration_demo, seed_patient_bot_demo

    seed_configuration_demo.main()
    seed_patient_bot_demo.main()

    from . import catalog, clinical, fill, finance, hr_inv, inpatient, misc, org
    from .core import Inserter

    with engine.begin() as conn:
        conn.execute(text("SET LOCAL statement_timeout = 0"))
        super_id = conn.execute(text("select id from users where username='superadmin'")).scalar()
        db = Inserter(conn, super_id)
        ctx = SimpleNamespace()
        for step in (org, catalog, clinical, inpatient, hr_inv, finance, misc):
            s = time.time()
            step.build(db, ctx)
            print(f"  {step.__name__.rsplit('.', 1)[-1]:<10} done in {time.time() - s:5.1f}s", flush=True)
        report = fill.build(db, ctx)

    print("\nFiller report:")
    for k, v in sorted(report.items()):
        print(f"  {k:<45} {v}")
    with engine.connect() as conn:
        rows = []
        for (t,) in conn.execute(text("select tablename from pg_tables where schemaname='public' order by 1")):
            rows.append((t, conn.execute(text(f'select count(*) from "{t}"')).scalar()))
        unbalanced = conn.execute(text("select count(*) from journal_entries where total_debit <> total_credit")).scalar()
    print("\nRow counts:")
    for t, n in rows:
        print(f"  {t:<45} {n:>9,}")
    empty = [t for t, n in rows if n == 0]
    print(f"\nTotal rows: {sum(n for _, n in rows):,}  |  empty tables: {len(empty)} {empty}")
    print(f"Unbalanced journals: {unbalanced}")
    print(f"Finished in {time.time() - t0:.0f}s")
    print("Logins: superadmin / Admin123!  |  staff: <username> / Staff@123  |  patient portal: Patient@123")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # compact error output: SQL parameter dumps are huge
        import traceback

        for f in traceback.extract_tb(exc.__traceback__):
            if "realistic_seed" in f.filename:
                print(f"  at {f.filename.rsplit(chr(92), 1)[-1]}:{f.lineno} {f.line}")
        msg = str(getattr(exc, "orig", None) or exc)
        print(f"{type(exc).__name__}: {msg[:1500]}")
        sys.exit(1)

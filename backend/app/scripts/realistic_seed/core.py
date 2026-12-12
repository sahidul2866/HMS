"""Insert engine: completes rows against the reflected schema and bulk-inserts them."""
from __future__ import annotations

import random
import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import JSON, Boolean, Date, DateTime, Integer, MetaData, Numeric, String, Text, Time, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.engine import Connection

TZ = timezone(timedelta(hours=6))  # Asia/Dhaka, no DST
NOW = datetime.now(TZ).replace(microsecond=0)
TODAY = NOW.date()
START = TODAY - timedelta(days=365)

rng = random.Random(20261204)


def uid() -> uuid.UUID:
    return uuid.UUID(int=rng.getrandbits(128), version=4)


def money(value: float) -> Decimal:
    return Decimal(str(round(value, 2)))


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour % 24, minute % 60), tzinfo=TZ)


def jitter(dt: datetime, max_minutes: int) -> datetime:
    return dt + timedelta(minutes=rng.randint(0, max(1, max_minutes)))


def weighted_day(start: date = START, end: date = TODAY) -> date:
    """Random day, weighted toward recent months (hospital growth) and away from Fridays."""
    span = (end - start).days
    while True:
        offset = int(span * (1 - rng.random() ** 1.35))
        day = start + timedelta(days=min(span, offset))
        if day.weekday() == 4 and rng.random() < 0.6:  # Friday is the weekend in Bangladesh
            continue
        return day


def pick(seq):
    return seq[rng.randrange(len(seq))]


def chance(p: float) -> bool:
    return rng.random() < p


class Inserter:
    def __init__(self, conn: Connection, actor_id: uuid.UUID | None):
        self.conn = conn
        self.md = MetaData()
        self.md.reflect(conn)
        self.actor_id = actor_id
        self.counts: dict[str, int] = {}

    def table(self, name: str):
        return self.md.tables[name]

    def _default(self, col):
        t = col.type
        if col.foreign_keys:
            raise ValueError(f"{col.table.name}.{col.name}: required foreign key not provided")
        if isinstance(t, UUID):
            return uid()
        if isinstance(t, Boolean):
            return False
        if isinstance(t, (Integer,)):
            return 0
        if isinstance(t, Numeric):
            return Decimal("0")
        if isinstance(t, (JSON, JSONB)):
            return {}
        if isinstance(t, DateTime):
            return NOW
        if isinstance(t, Date):
            return TODAY
        if isinstance(t, Time):
            return time(9, 0)
        if isinstance(t, (String, Text)):
            return ""
        return None

    def complete(self, name: str, row: dict) -> dict:
        table = self.table(name)
        ts = row.pop("_ts", None) or NOW
        out = {k: v for k, v in row.items() if not k.startswith("_")}
        for col in table.columns:
            key = col.name
            if key in out:
                continue
            if key == "id" and isinstance(col.type, UUID):
                out[key] = uid()
            elif key in ("created_at", "updated_at"):
                out[key] = ts
            elif key in ("created_by", "updated_by"):
                out[key] = self.actor_id
            elif key == "is_active":
                out[key] = True
            elif col.server_default is not None or col.nullable:
                continue
            else:
                out[key] = self._default(col)
        return out

    def insert(self, name: str, rows: list[dict], chunk: int = 2500) -> list[dict]:
        if not rows:
            return rows
        table = self.table(name)
        done = [self.complete(name, dict(r)) for r in rows]
        cols = {c.name: c for c in table.columns}
        keys = set().union(*(d.keys() for d in done))
        unknown = keys - set(cols)
        if unknown:
            raise KeyError(f"{name}: unknown columns {sorted(unknown)}")
        for d in done:
            for k in keys:
                if k not in d:
                    d[k] = None if cols[k].nullable else self._default(cols[k])
        for i in range(0, len(done), chunk):
            self.conn.execute(table.insert(), done[i : i + chunk])
        self.counts[name] = self.counts.get(name, 0) + len(done)
        # hand back completed rows (with ids) to callers, preserving private hints
        for src, d in zip(rows, done):
            src.update({k: v for k, v in d.items()})
        return rows

    def update(self, sql: str, params: list[dict] | dict | None = None):
        self.conn.execute(text(sql), params or {})


_serials: dict[str, int] = {}


def serial(key: str) -> int:
    """Monotonic counter per key, for identifiers that must be unique."""
    _serials[key] = _serials.get(key, 0) + 1
    return _serials[key]

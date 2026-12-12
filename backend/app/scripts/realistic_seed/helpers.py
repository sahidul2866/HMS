"""Shared generators: people, phones, addresses, document numbers."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone

from . import bd_data as D
from .core import TODAY, chance, pick, rng

_used_usernames: set[str] = set()
_used_phones: set[str] = set()
_seq: dict[str, int] = {}


def phone() -> str:
    while True:
        p = pick(D.PHONE_PREFIXES) + "".join(str(rng.randrange(10)) for _ in range(8))
        if p not in _used_phones:
            _used_phones.add(p)
            return p


def person(gender: str | None = None) -> tuple[str, str, str]:
    """Return (first_name, last_name, gender)."""
    gender = gender or ("male" if chance(0.5) else "female")
    r = rng.random()
    if r < 0.09:
        first, last = pick(D.HINDU_MALE if gender == "male" else D.HINDU_FEMALE), pick(D.HINDU_SURNAMES)
    elif r < 0.105:
        first, last = pick(D.CHRISTIAN_MALE if gender == "male" else D.CHRISTIAN_FEMALE), pick(D.CHRISTIAN_SURNAMES)
    elif r < 0.12:
        first, last = pick(D.BUDDHIST_MALE if gender == "male" else D.BUDDHIST_FEMALE), pick(D.BUDDHIST_SURNAMES)
    elif gender == "male":
        first = pick(D.MALE_FIRST)
        last = pick([s for s in D.SURNAMES if s not in D.FEMALE_ONLY_SURNAMES])
    else:
        first = pick(D.FEMALE_FIRST)
        last = pick(D.SURNAMES)
    return first, last, gender


def full(first: str, last: str) -> str:
    return f"{first} {last}"


def address() -> str:
    area, post = pick(D.AREAS)
    house = rng.randint(1, 120)
    road = rng.randint(1, 30)
    flat = f"Flat {pick('ABCDEF')}{rng.randint(1, 9)}, " if chance(0.5) else ""
    return f"{flat}House {house}, {pick(D.ROADS)} {road}, {area}, {post}"


def slug(text: str) -> str:
    text = re.sub(r"\b(md|mst|dr|prof)\.?\s*", "", text.lower())
    return re.sub(r"[^a-z]+", ".", text).strip(".")


def username(base: str) -> str:
    base = base[:40]
    name, n = base, 1
    while name in _used_usernames:
        n += 1
        name = f"{base}{n}"
    _used_usernames.add(name)
    return name


def docno(prefix: str, dt: datetime) -> str:
    utc = dt.astimezone(timezone.utc)
    return f"{prefix}-{utc:%Y%m%d%H%M%S}-{rng.getrandbits(32):08X}"


def seqno(prefix: str, width: int = 5) -> str:
    _seq[prefix] = _seq.get(prefix, 0) + 1
    return f"{prefix}-{_seq[prefix]:0{width}d}"


def dob_for_age(age_years: int) -> date:
    return TODAY - timedelta(days=age_years * 365 + rng.randint(0, 364))


def patient_age() -> int:
    r = rng.random()
    if r < 0.12:
        return rng.randint(0, 12)
    if r < 0.20:
        return rng.randint(13, 19)
    if r < 0.62:
        return rng.randint(20, 45)
    if r < 0.90:
        return rng.randint(46, 65)
    return rng.randint(66, 88)


def vitals_text(age: int) -> str:
    sys_bp = rng.randint(100, 150) + (15 if age > 50 and chance(0.4) else 0)
    dia = rng.randint(65, 95)
    weight = rng.randint(8, 30) if age < 12 else rng.randint(42, 92)
    return (f"Weight: {weight} kg\nPulse: {rng.randint(64, 104)} /min\nTemperature: {rng.choice([97.8, 98.2, 98.4, 98.6, 99.2, 100.4, 101.2])} °F\n"
            f"BP: {sys_bp}/{dia} mmHg\nSpO2: {rng.randint(95, 99)}%")

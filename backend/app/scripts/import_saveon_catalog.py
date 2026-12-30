"""Preview or add the encrypted Save On diagnostic catalogue and referral directory."""
import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Literal
from uuid import uuid5

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.billing import BillingItemConfig, ReferredDoctor
from app.models.branch import Branch
from app.models.pharmacy import PharmacyInvestigationSetting as Investigation

DATA = Path(__file__).resolve().parents[3] / "deployment" / "hospitals"
CONTEXT = b"Save On | diagnostic and referral catalogue | v1"


class Exam(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    area: Literal["laboratory", "radiology", "custom"]
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    urgent_price: Decimal | None = Field(ge=0, max_digits=12, decimal_places=2)
    stat_price: Decimal | None = Field(ge=0, max_digits=12, decimal_places=2)
    normal_hours: int | None = Field(gt=0)
    urgent_hours: int | None = Field(gt=0)
    stat_hours: int | None = Field(gt=0)
    discount_allowed: bool
    is_active: bool
    description: str
    category: str | None
    specimen: str | None
    turnaround: str | None


class Referral(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    doctor_code: str = Field(min_length=2, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    specialty: str | None = Field(max_length=120)
    phone: str | None = Field(max_length=30)
    referrer_type: Literal["external_doctor", "other"]


class Catalog(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    exams: list[Exam]
    referrals: list[Referral]


def load_catalog(bundle: Path, key_file: Path) -> Catalog:
    data = bundle.read_bytes()
    try:
        clear = AESGCM(key_file.read_bytes()).decrypt(data[:12], data[12:], CONTEXT)
        catalog = Catalog.model_validate_json(clear)
    except (InvalidTag, ValueError):
        raise ValueError("Cannot open the Save On catalogue. Check the file and private key.") from None
    if (len({x.code.casefold() for x in catalog.exams}) != len(catalog.exams)
            or len({x.doctor_code.casefold() for x in catalog.referrals}) != len(catalog.referrals)):
        raise ValueError("Duplicate codes in the catalogue")
    return catalog


def import_catalog(db: Session, branch: Branch, catalog: Catalog, *, apply: bool = False) -> dict:
    """Skip pre-existing codes, including shared services, without overwriting staff edits."""
    if apply:
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"billing-catalog:{branch.id}"})
    existing_tests = {code.casefold(): owner for code, owner in db.execute(
        select(Investigation.code, Investigation.branch_id)
    )}
    existing_bills = {code.casefold() for code in db.scalars(select(BillingItemConfig.service_code).where(
        (BillingItemConfig.branch_id == branch.id) | BillingItemConfig.branch_id.is_(None)
    ))}
    existing_refs = {code.casefold() for code in db.scalars(select(ReferredDoctor.doctor_code).where(
        (ReferredDoctor.branch_id == branch.id) | ReferredDoctor.branch_id.is_(None)
    ))}
    counts = Counter()
    tests, bills, refs = [], [], []
    for row in catalog.exams:
        code = row.code.casefold()
        if code in existing_tests and existing_tests[code] not in (None, branch.id):
            raise ValueError("A test code belongs to another branch. Resolve the conflict before importing.")
        if code in existing_tests or code in existing_bills:
            counts["existing_services"] += 1
            continue
        source = uuid5(branch.id, "saveon:exam:" + row.code)
        if row.area != "custom":
            if not row.category:
                raise ValueError("A diagnostic test is missing its department.")
            tests.append(dict(
                id=source, branch_id=branch.id, category_name=row.category, test_name=row.name,
                code=row.code, service_area=row.area, fee=row.price, description=row.description,
                specimen_type=row.specimen, turnaround_time=row.turnaround,
                requires_report=True, is_active=row.is_active,
            ))
        bills.append(dict(
            id=uuid5(branch.id, "saveon:item:" + row.code), branch_id=branch.id,
            source_module=row.area, source_entity_id=source, service_code=row.code, service_name=row.name,
            unit_price=row.price, urgent_price=row.urgent_price, stat_price=row.stat_price,
            normal_hours=row.normal_hours, urgent_hours=row.urgent_hours, stat_hours=row.stat_hours,
            discount_allowed=row.discount_allowed, doctor_share_percentage=Decimal(0),
            billing_instruction=row.description, is_active=row.is_active,
        ))
    for row in catalog.referrals:
        if row.doctor_code.casefold() in existing_refs:
            counts["existing_referrals"] += 1
            continue
        refs.append(dict(
            id=uuid5(branch.id, "saveon:referral:" + row.doctor_code),
            branch_id=branch.id, **row.model_dump(), is_active=True,
        ))
    if apply:
        for model, rows in ((Investigation, tests), (BillingItemConfig, bills), (ReferredDoctor, refs)):
            if rows:
                db.execute(model.__table__.insert(), rows)
    return dict(counts, new_services=len(bills), new_diagnostic_links=len(tests), new_referrals=len(refs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--database", required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    profile = json.loads((DATA / "saveon.json").read_text(encoding="utf-8"))
    with SessionLocal() as db:
        url = db.get_bind().url
        if url.database != args.database:
            raise ValueError("Configured database does not match --database")
        if get_settings().hospital_id:
            if get_settings().hospital_id != profile["hospital_id"] or args.branch != profile["branch_code"]:
                raise ValueError("Hospital or branch does not match the Save On profile")
        elif url.host not in {"localhost", "127.0.0.1", "::1"} or args.branch != "HQ":
            raise ValueError("Unprovisioned imports require the local HQ branch")
        branch = db.scalars(select(Branch).where(Branch.code == args.branch)).one()
        catalog = load_catalog(DATA / "saveon-catalog.enc", args.key_file)
        counts = import_catalog(db, branch, catalog, apply=args.apply)
        if args.apply:
            db.commit()
        print("Applied" if args.apply else "Preview", json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    main()

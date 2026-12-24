"""Import the Save On reference data in one transaction. Preview unless --apply is given."""
import argparse
import csv
import json
import secrets
from uuid import UUID, NAMESPACE_DNS, uuid5
from collections import Counter
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission
from app.utils.seed_data import ROLE_CATALOG
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.billing import BillingItemConfig, BillingSetting
from app.models.branch import Branch
from app.models.configuration import ConfigurationProfile
from app.models.doctor_room import DoctorRoom
from app.models.department import Department
from app.models.pharmacy import PharmacyInvestigationSetting as Investigation
from app.schemas.configuration import HospitalDirectory
from app.schemas.pharmacy import PharmacyInvestigationSettingCreate

DATA = Path(__file__).resolve().parents[3] / "deployment" / "hospitals"


def read_tests(path: Path):
    codes, names = set(), set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            amount = Decimal(row["fee_bdt"]) if row["fee_bdt"] else None
            if amount is not None and (
                not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal("0.01"))
                or not row["rate_row"]
            ):
                raise ValueError(f"Invalid or unsourced rate for {row['code']}")
            test = PharmacyInvestigationSettingCreate(
                service_area=row["service_area"], category_name=row["category_name"],
                code=row["code"], test_name=row["test_name"],
                fee=amount or Decimal(0), is_active=amount is not None,
            )
            key = test.service_area, test.test_name.casefold()
            if key in names or test.code in codes:
                raise ValueError(f"Duplicate investigation {test.code}")
            codes.add(test.code)
            names.add(key)
            yield test


def sync_directory_doctors(db: Session, branch: Branch, directory: HospitalDirectory):
    """Repair directory-only installs without resetting existing staff accounts."""
    role = db.scalar(select(Role).where(Role.code == "SAVEON_VISITING_DOCTOR"))
    if not role:
        role = Role(code="SAVEON_VISITING_DOCTOR", name="Save On visiting doctor",
                    is_doctor_role=True, is_referral_role=True,
                    permissions=list(db.scalars(select(Permission).where(
                        Permission.code.in_(ROLE_CATALOG["DOCTOR"])))))
        db.add(role)
        db.flush()
    links = db.scalar(select(ConfigurationProfile).where(
        ConfigurationProfile.branch_id == branch.id,
        ConfigurationProfile.profile_type == "doctor_import_links",
        ConfigurationProfile.code == "SAVEON-DOCTOR-LINKS"))
    if not links:
        links = ConfigurationProfile(branch_id=branch.id, profile_type="doctor_import_links",
            code="SAVEON-DOCTOR-LINKS", name="Imported physician account links", payload={})
        db.add(links)
    mapping = dict(links.payload)
    source = HospitalDirectory.model_validate_json((DATA / "saveon-directory.json").read_bytes())
    confirmed_fees = {d.name.casefold(): d.consultation_fee for d in source.doctors}
    created = 0
    for physician in directory.doctors:
        identity = uuid5(NAMESPACE_DNS, f"saveon-doctor:{branch.id}:{physician.name.casefold()}")
        # The stable ID also recognizes a doctor renamed by the operator.
        doctor = db.get(User, UUID(mapping[physician.name.casefold()])) if physician.name.casefold() in mapping else db.get(User, identity)
        if doctor:
            continue
        matches = list(db.scalars(select(User).where(
            User.branch_id == branch.id,
            func.lower(User.full_name) == physician.name.casefold())))
        if matches:
            if len(matches) != 1:
                raise ValueError(f"Multiple staff accounts match {physician.name}; link them manually")
            doctor = matches[0]
            mapping[physician.name.casefold()] = str(doctor.id)
            if not any(r.is_doctor_role for r in doctor.roles):
                doctor.roles.append(role)
            continue
        doctor = User(
            id=identity, branch_id=branch.id,
            username=f"saveon_dr_{identity.hex[:20]}",
            email=f"{identity.hex}@doctors.saveon.invalid",
            full_name=physician.name,
            # No shared or published password. An administrator must set one before login.
            hashed_password=get_password_hash(secrets.token_urlsafe(48)),
            must_reset_password=True, roles=[role],
            opd_consultation_fee=physician.consultation_fee or confirmed_fees.get(physician.name.casefold()) or Decimal(0),
            opd_prescription_header_name=physician.name,
            opd_prescription_header_degrees=physician.qualifications,
            opd_prescription_header_specialty=physician.specialty,
            opd_prescription_header_workplace=physician.workplace,
            opd_prescription_header_phone=physician.phone,
        )
        db.add(doctor)
        mapping[physician.name.casefold()] = str(identity)
        created += 1
    links.payload = mapping
    db.flush()
    return created


def supplement_photo_data(db: Session, branch: Branch, data_dir: Path = DATA):
    """Apply additional photo details once, retaining operator edits on every retry."""
    code = "SAVEON-PHOTOS-20261224"
    if db.scalar(select(ConfigurationProfile.id).where(
        ConfigurationProfile.branch_id == branch.id, ConfigurationProfile.code == code)):
        return
    source = HospitalDirectory.model_validate_json((data_dir / "saveon-directory.json").read_bytes())
    directory = db.scalar(select(ConfigurationProfile).where(
        ConfigurationProfile.branch_id == branch.id,
        ConfigurationProfile.profile_type == "hospital_directory"))
    payload = dict(directory.payload)
    payload['services'] = list(dict.fromkeys([*payload.get('services', []), *source.services]))
    for key in ('notices', 'unresolved_doctors', 'source_photos'):
        payload.setdefault(key, source.model_dump(mode='json')[key])
    directory.payload = payload
    links = db.scalar(select(ConfigurationProfile).where(
        ConfigurationProfile.branch_id == branch.id,
        ConfigurationProfile.code == "SAVEON-DOCTOR-LINKS"))
    department = db.scalar(select(Department).where(
        Department.branch_id == branch.id, Department.code == "SAVEON-OPD"))
    for physician in source.doctors:
        identity = (links.payload if links else {}).get(physician.name.casefold())
        doctor = db.get(User, UUID(identity)) if identity else None
        if not doctor:
            continue
        # Only fill absent display metadata. Never replace fees, credentials or status.
        fields = {
            'opd_prescription_header_name': physician.name,
            'opd_prescription_header_degrees': physician.qualifications,
            'opd_prescription_header_specialty': physician.specialty,
            'opd_prescription_header_workplace': physician.workplace,
            'opd_prescription_header_phone': physician.phone,
            'opd_prescription_header_chamber': f"Room {physician.room}" if physician.room else None,
            'opd_prescription_header_address': branch.address,
        }
        for field, value in fields.items():
            if value and not getattr(doctor, field):
                setattr(doctor, field, value)
        if department and not doctor.department_id:
            doctor.department_id = department.id
    with (data_dir / "saveon-investigations.csv").open(encoding='utf-8-sig', newline='') as file:
        rows = list(csv.DictReader(file))
    db.add(ConfigurationProfile(branch_id=branch.id, profile_type='photo_seed_review', code=code,
        name='Save On source photo review and catalog provenance', payload={
            'source_photos': source.source_photos,
            'notices': source.notices,
            'unresolved_doctors': source.unresolved_doctors,
            'investigations': rows,
            'priced_tests': sum(bool(row['fee_bdt']) for row in rows),
            'pending_prices': sum(not row['fee_bdt'] for row in rows),
            'note': 'Blank requisitions contain no patient records. Unclear names and prices require confirmation.',
        }))
    db.flush()


def import_directory(db: Session, branch: Branch, data_dir: Path = DATA):
    profile = json.loads((data_dir / "saveon.json").read_text(encoding="utf-8"))
    directory = HospitalDirectory.model_validate_json((data_dir / "saveon-directory.json").read_bytes())
    tests = list(read_tests(data_dir / "saveon-investigations.csv"))
    if len({doctor.name.casefold() for doctor in directory.doctors}) != len(directory.doctors):
        raise ValueError("Duplicate visiting physician")

    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": "billing-catalog:" + str(branch.id)})
    added = Counter()
    if not branch.address:
        branch.address = profile["branding"]["address"]
        added["addresses"] += 1
    existing = db.scalar(select(ConfigurationProfile.id).where(
        ConfigurationProfile.branch_id == branch.id,
        ConfigurationProfile.profile_type == "hospital_directory",
    ))
    if not existing:
        db.add(ConfigurationProfile(
            branch_id=branch.id, profile_type="hospital_directory", code="SAVEON-DIRECTORY",
            name="Save On Health Care visiting physicians and services", scope="branch",
            payload=directory.model_dump(mode="json", exclude_none=True), is_default=True,
        ))
        added["physicians"] += len(directory.doctors)

    created = sync_directory_doctors(db, branch, directory)
    if created:
        added["doctor_accounts"] = created

    rooms = set(db.scalars(select(DoctorRoom.room_number).where(DoctorRoom.branch_id == branch.id)))
    for room in sorted({doctor.room for doctor in directory.doctors if doctor.room} - rooms):
        db.add(DoctorRoom(branch_id=branch.id, code=f"SO-{room}", room_number=room))
        added["rooms"] += 1

    current = db.execute(select(Investigation.branch_id, Investigation.code, Investigation.test_name,
                                Investigation.service_area)).all()
    codes = {item.code.casefold(): item.branch_id for item in current}
    names = {(item.service_area, item.test_name.casefold()) for item in current
             if item.branch_id in (None, branch.id)}
    billing = db.execute(select(BillingItemConfig.service_code, BillingItemConfig.service_name).where(
        (BillingItemConfig.branch_id == branch.id) | BillingItemConfig.branch_id.is_(None)
    )).all()
    billing_codes = {code.casefold() for code, _ in billing}
    billing_names = {name.casefold() for _, name in billing}
    share = db.scalar(select(BillingSetting.default_referral_percentage).where(
        BillingSetting.branch_id == branch.id
    )) or Decimal(0)
    priced = []
    for test in tests:
        key = test.code.casefold()
        if key in codes and codes[key] not in (None, branch.id):
            raise ValueError(f"Code {test.code} belongs to another branch")
        if key in codes or (test.service_area, test.test_name.casefold()) in names:
            added["already_present"] += 1
            continue
        item = Investigation(branch_id=branch.id, **test.model_dump())
        if item.is_active and (key in billing_codes or item.test_name.casefold() in billing_names):
            # Retain the existing price and prevent a second charge for the same service.
            item.is_active = False
            item.fee = Decimal(0)
            added["billing_conflicts"] += 1
        db.add(item)
        added[item.service_area] += 1
        if item.is_active:
            priced.append(item)
        else:
            added["inactive"] += 1

    db.flush()
    for item in priced:
        db.add(BillingItemConfig(
            branch_id=branch.id, source_module=item.service_area, source_entity_id=item.id,
            service_code=item.code, service_name=item.test_name, unit_price=item.fee,
            billing_instruction=f"{item.service_area.title()} · {item.category_name}",
            doctor_share_percentage=share,
        ))
        added["billable"] += 1
    db.flush()
    return dict(added)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--database", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    profile = json.loads((DATA / "saveon.json").read_text(encoding="utf-8"))
    with SessionLocal() as db:
        url = db.get_bind().url
        if url.database != args.database:
            raise ValueError("Database name does not match the configured connection")
        if get_settings().hospital_id:
            if get_settings().hospital_id != profile["hospital_id"] or args.branch != profile["branch_code"]:
                raise ValueError("Hospital ID or branch does not match the Save On profile")
        else:
            if url.host not in {"localhost", "127.0.0.1", "::1"} or args.branch != "HQ":
                raise ValueError("Unprovisioned imports require the local HQ branch")
            branding = json.loads((DATA.parents[1] / "frontend/src/assets/app-config.json").read_text(
                encoding="utf-8"))["hospitalBranding"]
            if branding["name"] != profile["branding"]["name"] or branding["address"] != profile["branding"]["address"]:
                raise ValueError("Local site branding does not match Save On")
        branch = db.scalars(select(Branch).where(Branch.code == args.branch, Branch.is_active.is_(True))).one()
        counts = import_directory(db, branch)
        supplement_photo_data(db, branch)
        if args.apply:
            db.commit()
        else:
            db.rollback()
        print(json.dumps({"applied": args.apply, "branch": args.branch, **counts}, sort_keys=True))


if __name__ == "__main__":
    main()

from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.models.billing import BillingInvoice, BillingItemConfig
from app.models.branch import Branch
from app.models.doctor_room import DoctorRoom
from app.models.pharmacy import PharmacyInvestigationSetting as Investigation
from app.models.user import User
from app.modules.billing.service import BillingServiceManager
from app.modules.configuration.service import ConfigurationService
from app.modules.diagnostics.service import DiagnosticsService
from app.schemas.pharmacy import PharmacyInvestigationSettingUpdate
from app.scripts.import_saveon_directory import DATA, import_directory, read_tests
from test_opd_workflow_integration import database, db, seed


def test_price_provenance_and_unique_codes():
    tests = list(read_tests(DATA / "saveon-investigations.csv"))
    assert len(tests) == len({item.code for item in tests}) == 336
    assert sum(item.is_active for item in tests) == 44
    assert all(item.is_active == (item.fee > 0) for item in tests)


@pytest.mark.parametrize("rate", ["0", "-1", "NaN", "450.123"])
def test_invalid_price_rejected_before_import(tmp_path, rate):
    source = tmp_path / "invalid.csv"
    source.write_text("service_area,category_name,code,test_name,rate_row,fee_bdt\n"
                      f"laboratory,Lab,ABC,Test,1,{rate}\n")
    with pytest.raises(ValueError):
        list(read_tests(source))


def test_directory_creates_operational_doctors_and_linked_catalog(db):
    actor, *_ = seed(db)
    before = db.scalar(select(func.count()).select_from(User))
    branch = db.get(Branch, actor.branch_id)
    first = import_directory(db, branch)
    assert first == {"physicians": 17, "addresses": 1, "doctor_accounts": 17, "rooms": 3, "laboratory": 207,
                     "radiology": 129, "billable": 44, "inactive": 292}
    assert db.scalar(select(func.count()).select_from(User)) == before + 17
    from app.modules.users.repository import UsersRepository
    doctors = UsersRepository(db).list_doctors()
    imported = [d for d in doctors if d.username.startswith('saveon_dr_')]
    assert len(imported) == 17
    assert len(UsersRepository(db).list_doctors(referral_only=True)) == 17
    ismail = next(d for d in imported if 'Ismail' in d.full_name)
    assert ismail.opd_consultation_fee == Decimal('600')
    assert ismail.opd_prescription_header_degrees.startswith('MBBS')
    assert ismail.must_reset_password
    assert len({d.hashed_password for d in imported}) == 17
    assert db.scalar(select(func.count()).select_from(BillingInvoice)) == 0
    assert set(db.scalars(select(DoctorRoom.room_number))) == {"302", "306", "408"}
    directory = ConfigurationService(db).hospital_directory(actor)
    assert len(directory.doctors) == 17
    assert {d.name for d in directory.doctors if d.room == "302"} == {
        "Dr. Abdullah Al Masud", "Dr. Mohammad Rumi Alam",
    }
    assert "৳600" in next(d.fees for d in directory.doctors if "Ismail" in d.name)
    assert ConfigurationService(db).hospital_directory(User(branch_id=uuid4())) is None

    def billable():
        return {s["service_code"]: s for s in BillingServiceManager(db).list_services(actor)
                if s["is_active"] and s["service_code"].startswith("SO-")}

    services = BillingServiceManager(db).list_services(actor)
    consultations = [s for s in services if s['source_module'] == 'opd' and s['service_code'].startswith('OPD-CONS-SAVEON_DR_')]
    assert len(consultations) == 17
    assert sorted(s['unit_price'] for s in consultations if s['unit_price'] > 0) == [Decimal('600'), Decimal('700')]
    assert sum(s['unit_price'] == 0 for s in consultations) == 15
    followups = [s for s in services if s['service_code'].startswith('OPD-FOLLOWUP-SAVEON_DR_')]
    assert len(followups) == 17
    assert all(s['unit_price'] == 0 for s in followups)
    catalog = billable()
    assert len(catalog) == 44
    assert catalog["SO-LAB-HBA1C"]["unit_price"] == Decimal("1000")
    assert catalog["SO-IMG-MR-BR"]["unit_price"] == Decimal("7000")
    assert "SO-LAB-CBC" not in catalog
    service = DiagnosticsService(db)
    pending = service.list_investigation_settings(actor, page=1, page_size=20, q="SO-LAB-CBC", is_active=False)
    item = next(row for row in pending.items if row.code == "SO-LAB-CBC")
    change = PharmacyInvestigationSettingUpdate(**{**item.model_dump(exclude={"id"}), "fee": 555, "is_active": True})
    service.update_investigation_setting(item.id, change, actor, {})
    assert import_directory(db, branch) == {"already_present": 336}
    assert billable()["SO-LAB-CBC"]["unit_price"] == Decimal("555")
    assert db.scalar(select(func.count()).select_from(Investigation)) == 336


def test_matching_legacy_charges_are_preserved(db):
    actor, *_ = seed(db)
    branch = db.get(Branch, actor.branch_id)
    branch.address = "Operator-edited address"
    old = BillingItemConfig(branch_id=branch.id, source_module="custom", source_entity_id=uuid4(),
                            service_name="CT Scan of Chest", service_code="CHEST-CT", unit_price=777)
    db.add(old)
    db.flush()
    counts = import_directory(db, branch)
    assert counts["billing_conflicts"] == 1
    assert branch.address == "Operator-edited address"
    assert old.unit_price == 777 and old.is_active
    assert not db.scalar(select(Investigation).where(Investigation.code == "SO-IMG-CT-CHEST")).is_active

"""Prescription imports use the normal invoice pipeline in an isolated PostgreSQL schema."""
import os
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.core.exceptions import AppException
from app.models.branch import Branch
from app.models.encounter import OPDVisitOrder
from app.models.patient import Patient
from app.models.pharmacy import (
    PharmacyCompany, PharmacyDispense, PharmacyGeneric, PharmacyInvestigationSetting, PharmacyMedicine, PharmacyMedicineType,
)
from app.modules.billing.service import BillingServiceManager
from app.modules.opd.service import OPDService
from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate, BillingPaymentCreate
from app.schemas.encounter import OPDVisitConsultationUpdate, OPDVisitOrderCreate
from test_opd_workflow_integration import database, db, seed, visit


def setup_prescription(db):
    actor, doctors, patient, slot = seed(db)
    patient.phone = "+880 1712-345678"
    group = PharmacyMedicineType(name="Tablet")
    generic = PharmacyGeneric(name="Test generic")
    company = PharmacyCompany(name="Test company")
    db.add_all([group, generic, company])
    db.flush()
    db.add_all([
        PharmacyMedicine(name="Sample", strength=strength, sku=sku, branch_id=actor.branch_id,
                         medicine_type_id=group.id, generic_id=generic.id, company_id=company.id, sale_price=price)
        for strength, sku, price in [("10 mg", "MED-10", 15), ("20 mg", "MED-20", 24)]
    ])
    for name, code, area, fee in [
        ("Another lab test", "OTHER", "laboratory", 17), ("Blood count", "CBC", "laboratory", 250),
        ("Chest X-ray", "CXR", "radiology", 400),
    ]:
        db.add(PharmacyInvestigationSetting(branch_id=actor.branch_id, category_name="Tests",
                                           service_area=area, test_name=name, code=code, fee=fee))
    db.flush()
    doctor = doctors[0]
    current = visit(db, actor, doctor, patient, slot)
    opd = OPDService(db)
    opd.update_status(current.id, "in_consultation", doctor, {})
    for kind, area, name, quantity in [
        ("investigation", "laboratory", "Blood count", 1),
        ("investigation", "radiology", "Chest X-ray", 1),
        ("prescription", "pharmacy", "Sample 20 mg", 5),
    ]:
        opd.create_order(current.id, OPDVisitOrderCreate(
            order_type=kind, service_area=area, item_name=name, quantity=quantity,
        ), doctor, {})
    opd.finalize_prescription(current.id, OPDVisitConsultationUpdate(final_diagnosis="Test diagnosis"), doctor, {})
    return actor, patient, current


def invoice_request(draft, items):
    return BillingInvoiceCreate(
        patient_id=draft.patient_id, source_opd_visit_id=draft.source_opd_visit_id,
        source_module=draft.source_module, billing_stage=draft.billing_stage,
        internal_referral_user_id=draft.internal_referral_user_id,
        items=[BillingInvoiceItemCreate.model_validate(item.model_dump()) for item in items],
    )


def test_receipt_keeps_code_and_looks_up_legacy_lines_without_exposing_policy(db):
    from app.models.billing import BillingItemConfig
    from app.modules.billing.router import get_billing_invoice
    actor, patient, current = setup_prescription(db)
    manager = BillingServiceManager(db)
    draft = manager.build_opd_prescription_draft(current.visit_number, actor)
    lab = next(item for item in draft.items if item.catalog_code == "CBC")
    bill = manager.create_invoice(invoice_request(draft, [lab]), actor, {})
    item = bill.items[0]
    config = db.scalar(select(BillingItemConfig).where(
        BillingItemConfig.source_module == item.source_module,
        BillingItemConfig.source_entity_id == item.source_entity_id,
    ))
    assert item.financial_snapshot["service_code"] == "CBC"
    config.service_code = "CBC-NEW"
    db.flush()
    read = get_billing_invoice(bill.id, user=actor, db=db)
    assert read.items[0].service_code == "CBC"
    assert set(read.items[0].financial_snapshot.model_dump()) == {"rules"}
    item.financial_snapshot = None
    db.flush()
    legacy = get_billing_invoice(bill.id, user=actor, db=db)
    assert legacy.items[0].service_code == "CBC-NEW"
    assert legacy.total_amount == read.total_amount


def test_bill_edited_subset_then_remaining_orders(db):
    actor, patient, current = setup_prescription(db)
    manager = BillingServiceManager(db)
    draft = manager.build_opd_prescription_draft("01712345678", actor)
    assert draft.patient_id == patient.id and draft.patient_number == patient.patient_number
    assert draft.source_opd_visit_id == current.id and draft.billing_stage == "opd_orders"
    assert draft.internal_referral_user_id is None  # The prescribing doctor has no referral role.
    assert len(draft.items) == 3
    by_area = {item.source_module: item for item in draft.items}
    assert by_area["pharmacy"].catalog_code == "MED-20"
    assert by_area["pharmacy"].quantity == 5 and by_area["pharmacy"].unit_price == 24
    assert by_area["radiology"].catalog_code == "CXR"
    lab = by_area["laboratory"]
    assert lab.catalog_code == "CBC" and lab.unit_price == 250
    lab.quantity = Decimal("2")
    request = invoice_request(draft, [lab])
    bill = manager.create_invoice(request, actor, {})
    assert bill.total_amount == 500 and len(bill.items) == 1
    assert bill.items[0].source_opd_visit_order_id == lab.source_opd_visit_order_id
    assert db.get(OPDVisitOrder, lab.source_opd_visit_order_id).quantity == 1
    paid = manager.create_payment(bill.id, BillingPaymentCreate(amount=500, payment_method="cash"), actor, {})
    assert paid.payment_status == "paid"
    with pytest.raises(AppException, match="already been billed"):
        manager.create_invoice(request, actor, {})
    for code in (patient.patient_number.lower(), str(patient.id), current.visit_number, str(current.id), "+8801712345678"):
        remaining = manager.build_opd_prescription_draft(code, actor)
        assert {item.catalog_code for item in remaining.items} == {"CXR", "MED-20"}
    combined = manager.create_invoice(invoice_request(remaining, remaining.items), actor, {})
    assert combined.total_amount == 520 and len(combined.items) == 2
    with pytest.raises(AppException, match="No finalized prescription"):
        manager.build_opd_prescription_draft(patient.patient_number, actor)


def test_shared_phone_requires_a_scoped_choice(db):
    actor, patient, current = setup_prescription(db)
    branch = Branch(name="Second", code="SECOND")
    db.add(branch)
    db.flush()
    for number, branch_id in [("PAT-SHARED", actor.branch_id), ("PAT-OUTSIDE", branch.id)]:
        db.add(Patient(first_name="Another", last_name="Patient", patient_number=number,
                       phone="01712345678", branch_id=branch_id))
    db.flush()
    manager = BillingServiceManager(db)
    result = manager.build_opd_prescription_draft("00880 1712 345678", actor)
    assert {p.patient_number for p in result.patients} == {patient.patient_number, "PAT-SHARED"}
    assert manager.build_opd_prescription_draft(patient.patient_number, actor).source_reference == current.visit_number
    with pytest.raises(AppException, match="No patient"):
        manager.build_opd_prescription_draft("PAT-OUTSIDE", actor)


def test_unmatched_withdrawn_and_cancelled_lines(db):
    actor, patient, current = setup_prescription(db)
    manager = BillingServiceManager(db)
    rows = {row.service_area: row for row in db.scalars(select(OPDVisitOrder).where(OPDVisitOrder.visit_id == current.id))}
    rows["pharmacy"].item_name = "Sample"
    rows["laboratory"].item_name = "Unknown test"
    rows["radiology"].status = "cancelled"
    db.flush()
    draft = manager.build_opd_prescription_draft(patient.patient_number, actor)
    assert len(draft.items) == 2
    assert all(item.warning and not item.source_item_id and not item.billing_service_id for item in draft.items)
    rows["laboratory"].prescription_detail = {"_withdrawn_from_rx": True}
    db.flush()
    assert len(manager.build_opd_prescription_draft(patient.patient_number, actor).items) == 1
    current.prescription_status = "voided"
    db.flush()
    with pytest.raises(AppException, match="not finalized"):
        manager.build_opd_prescription_draft(str(current.id), actor)


def test_medicine_only_and_stale_prescription(db):
    actor, patient, current = setup_prescription(db)
    manager = BillingServiceManager(db)
    draft = manager.build_opd_prescription_draft(patient.patient_number, actor)
    medicine = next(item for item in draft.items if item.source_item_type == "medicine")
    medicine.quantity = Decimal("3")
    invoice = manager.create_invoice(invoice_request(draft, [medicine]), actor, {})
    assert invoice.total_amount == 72
    dispense = db.scalar(select(PharmacyDispense).where(PharmacyDispense.billing_invoice_id == invoice.id))
    assert dispense.requested_quantity == 5 and dispense.quantity == 3
    pending = manager.build_opd_prescription_draft(patient.patient_number, actor)
    assert {item.catalog_code for item in pending.items} == {"CBC", "CXR"}
    current.prescription_status = "amended"
    db.flush()
    with pytest.raises(AppException, match="prescription changed"):
        manager.create_invoice(invoice_request(pending, pending.items), actor, {})


def test_new_test_does_not_rewrite_signed_prescription(db):
    actor, patient, current = setup_prescription(db)
    manager = BillingServiceManager(db)
    draft = manager.build_opd_prescription_draft(patient.patient_number, actor)
    replacement = db.scalar(select(PharmacyInvestigationSetting).where(PharmacyInvestigationSetting.code == "OTHER"))
    request = invoice_request(draft, [draft.items[0]])
    request.items = [BillingInvoiceItemCreate(
        source_module="laboratory", source_item_type="investigation_setting", source_item_id=replacement.id,
        quantity=1, source_label=replacement.test_name,
    )]
    invoice = manager.create_invoice(request, actor, {})
    assert invoice.source_opd_visit_id == current.id
    assert invoice.total_amount == 17
    added = db.get(OPDVisitOrder, invoice.items[0].source_opd_visit_order_id)
    assert added.visit_id != current.id
    assert len(manager.build_opd_prescription_draft(current.visit_number, actor).items) == 3


@pytest.mark.skipif(os.getenv("HMS_RUN_BROWSER_TESTS") != "1", reason="Requires Angular build and Chrome")
def test_prescription_checkout_browser(database, monkeypatch, tmp_path):
    """Serve Angular and the real API on a random loopback port with a disposable test schema."""
    import socket
    import subprocess
    import threading
    import time
    from pathlib import Path

    import uvicorn
    from fastapi import Depends
    from fastapi.staticfiles import StaticFiles
    from sqlalchemy.orm import Session

    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    from app.main import app
    from app.models.user import User

    root = Path(__file__).resolve().parents[2]
    build = root / "frontend/dist" / os.getenv("HMS_TEST_BUILD", "mediprofit-frontend") / "browser"
    with Session(database, expire_on_commit=False) as session:
        from app.models.billing import ReferredDoctor, BillingItemConfig
        actor, patient, current = setup_prescription(session)
        actor_id, mrn = actor.id, patient.patient_number
        family = Patient(branch_id=actor.branch_id, first_name="Family", last_name="Member",
                         gender="Female", reported_age_value=40, reported_age_unit="years",
                         phone="01712345678", patient_number="PAT-20261231090100-ABCD")
        session.add(family)
        session.add_all(ReferredDoctor(branch_id=actor.branch_id, doctor_code=f"RF{i}",
                                      full_name=f"Demo referral {i}") for i in (1, 2, 3))
        session.add_all(PharmacyInvestigationSetting(
            branch_id=actor.branch_id, category_name="Tests", service_area="laboratory",
            test_name=f"Keyboard test {i:02d}", code=f"KBD{i:02d}", fee=100) for i in range(15))
        session.flush()
        manager = BillingServiceManager(session)
        manager.list_services(actor)
        settings = {row.service_code: row for row in session.scalars(select(BillingItemConfig))}
        settings["CXR"].discount_allowed = False
        due_bill = manager.create_invoice(BillingInvoiceCreate(patient_id=family.id, items=[
            BillingInvoiceItemCreate(billing_service_id=settings[code].id, quantity=1)
            for code in ("CBC", "OTHER", "CXR")
        ]), actor, {})
        manager.create_payment(due_bill.id, BillingPaymentCreate(amount=100, payment_method="cash"), actor, {})
        due_invoice_id = str(due_bill.id)
        session.commit()

    def test_db():
        with Session(database, expire_on_commit=False, autoflush=False) as session:
            yield session

    def test_user(db=Depends(get_db)):
        return db.get(User, actor_id)

    monkeypatch.setitem(app.dependency_overrides, get_db, test_db)
    monkeypatch.setitem(app.dependency_overrides, get_current_user, test_user)
    monkeypatch.setattr(app.router, "routes", [route for route in app.router.routes if getattr(route, "path", None) != "/"])
    app.mount("/", StaticFiles(directory=build, html=True))
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", lifespan="off"))
    thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        result = subprocess.run(
            ["node", "frontend/e2e/prescription-billing.cjs"], cwd=root, capture_output=True, text=True,
            encoding="utf-8", timeout=150,
            env={**os.environ, "HMS_TEST_UI": base, "HMS_TEST_MRN": mrn, "HMS_TEST_OUTPUT": str(tmp_path),
                 "HMS_TEST_DUE_INVOICE": due_invoice_id},
        )
        assert result.returncode == 0, result.stdout + result.stderr
    finally:
        server.should_exit = True
        thread.join(10)
        sock.close()

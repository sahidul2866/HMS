"""Per-line diagnostic tariffs, including worklist and frozen receipt values."""
import hashlib
from datetime import timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.core.exceptions import AppException
from app.models.billing import BillingItemConfig
from app.modules.billing.router import get_billing_invoice
from app.modules.billing.service import BillingServiceManager
from app.modules.billing.split_payments import fingerprint
from app.modules.laboratory.service import LaboratoryService
from app.modules.radiology.service import RadiologyService
from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate, BillingInvoicePreviewRequest
from test_opd_workflow_integration import database, db  # noqa: F401
from test_prescription_billing import setup_prescription, invoice_request


def test_priority_is_part_of_retry_identity_but_normal_is_backward_compatible():
    data = BillingInvoicePreviewRequest(items=[BillingInvoiceItemCreate(quantity=1)])
    old = data.model_dump_json(exclude={"items": {0: {"priority"}}})
    assert fingerprint(data) == hashlib.sha256(old.encode()).hexdigest()
    data.items[0].priority = "urgent"
    assert fingerprint(data) != hashlib.sha256(old.encode()).hexdigest()
    with pytest.raises(ValidationError):
        BillingInvoiceItemCreate(quantity=1, priority="express")


def test_mixed_priorities_use_server_tariffs_and_freeze_deadlines(db):
    actor, patient, _ = setup_prescription(db)
    manager = BillingServiceManager(db)
    manager.list_services(actor)
    configs = {row.service_code: row for row in db.scalars(select(BillingItemConfig))}
    cbc, xray = configs["CBC"], configs["CXR"]
    cbc.urgent_price, cbc.urgent_hours = Decimal("315.25"), 2
    xray.stat_price, xray.stat_hours = Decimal("525"), 1
    configs["OTHER"].normal_hours = 6
    db.flush()
    lines = [
        BillingInvoiceItemCreate(billing_service_id=cbc.id, priority="urgent", quantity=2),
        BillingInvoiceItemCreate(billing_service_id=xray.id, priority="stat", quantity=1),
        BillingInvoiceItemCreate(billing_service_id=configs["OTHER"].id, quantity=1),
    ]
    preview = manager.preview_invoice(BillingInvoicePreviewRequest(items=lines), actor)
    bill = manager.create_invoice(BillingInvoiceCreate(patient_id=patient.id, items=lines), actor, {})
    assert preview.total_amount == bill.total_amount == Decimal("1172.50")
    cbc.urgent_price = 999
    db.flush()
    receipt = get_billing_invoice(bill.id, user=actor, db=db)
    frozen = {line.service_code: line for line in receipt.items}
    assert frozen["CBC"].unit_price == Decimal("315.25")
    assert frozen["CBC"].report_due_at == bill.created_at + timedelta(hours=2)
    assert frozen["CXR"].priority == "stat"
    assert frozen["OTHER"].delivery_hours == 6
    lab = LaboratoryService(db).list_worklist(actor, patient_id=patient.id)
    rad = RadiologyService(db).list_worklist(actor, patient_id=patient.id)
    assert any(i.priority == "urgent" and i.tentative_report_at == frozen["CBC"].report_due_at for i in lab)
    assert any(i.priority == "stat" and i.tentative_report_at == frozen["CXR"].report_due_at for i in rad)


def test_prescription_priority_reaches_existing_order_and_missing_hours_stay_unknown(db):
    actor, patient, visit = setup_prescription(db)
    manager = BillingServiceManager(db)
    manager.list_services(actor)
    draft = manager.build_opd_prescription_draft(visit.visit_number, actor)
    line = next(i for i in draft.items if i.catalog_code == "CBC")
    config = db.scalar(select(BillingItemConfig).where(BillingItemConfig.service_code == "CBC"))
    config.stat_price = 350
    db.flush()
    request = invoice_request(draft, [line])
    request.items[0].priority = "stat"
    bill = manager.create_invoice(request, actor, {})
    assert bill.total_amount == 350
    assert bill.items[0].report_due_at is None
    orders = LaboratoryService(db).list_worklist(actor, patient_id=patient.id)
    assert sum(i.priority == "stat" for i in orders) == 1


def test_priority_needs_supported_test_and_cannot_be_overridden(db):
    actor, _, _ = setup_prescription(db)
    manager = BillingServiceManager(db)
    manager.list_services(actor)
    configs = {row.service_code: row for row in db.scalars(select(BillingItemConfig))}
    for code, extra, message in [
        ("CBC", {}, "No urgent tariff"),
        ("MED-10", {}, "active diagnostic"),
        ("CBC", {"unit_price_override": 1, "override_reason": "manual"}, "fee override"),
    ]:
        item = BillingInvoiceItemCreate(billing_service_id=configs[code].id, priority="urgent", quantity=1, **extra)
        with pytest.raises(AppException, match=message):
            manager.preview_invoice(BillingInvoicePreviewRequest(items=[item]), actor)

"""Isolated billing and M15 label tests. No real patient records or printer."""
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.exceptions import AppException
from app.models.billing import BillingItemConfig, ReferredDoctor
from app.models.branch import Branch
from app.models.diagnostic_workflow import DiagnosticSample
from app.models.patient import Patient
from app.modules.billing.router import get_billing_invoice
from app.modules.billing.service import BillingServiceManager
from app.modules.diagnostic_workflow.service import DiagnosticWorkflowService
from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate, BillingPaymentCreate
from app.schemas.diagnostic_workflow import SampleActionCreate, SampleCollectionCreate, SampleLabelRequest, SampleCollectionLookupRead
from test_opd_workflow_integration import database, db  # noqa: F401
from test_prescription_billing import setup_prescription


def setup_bill(db):
    actor, patient, _ = setup_prescription(db)
    manager = BillingServiceManager(db)
    manager.list_services(actor)
    configs = {row.service_code: row for row in db.scalars(select(BillingItemConfig))}

    def post(*codes, paid=False, **fields):
        items = [BillingInvoiceItemCreate(billing_service_id=configs[code].id, quantity=1) for code in codes]
        bill = manager.create_invoice(BillingInvoiceCreate(patient_id=patient.id, items=items, **fields), actor, {})
        if paid:
            return manager.create_payment(bill.id, BillingPaymentCreate(amount=1, payment_method="cash"), actor, {})
        return bill
    return actor, patient, post, DiagnosticWorkflowService(db)


def test_independent_referrals_snapshot_names_and_validate_branch(db):
    actor, patient, post, _ = setup_bill(db)
    other = Branch(code="ELSEWHERE", name="Other")
    refs = [ReferredDoctor(branch_id=actor.branch_id, doctor_code=str(i), full_name=f"Ref {i}") for i in range(3)]
    db.add_all([other, *refs])
    db.flush()
    extra = [dict(position=i+1, id=refs[i].id, source="directory") for i in (1, 2)]
    invoice = post("CBC", referred_doctor_id=refs[0].id, additional_referrals=extra)
    refs[1].full_name = "Changed"
    db.flush()
    receipt = get_billing_invoice(invoice.id, user=actor, db=db)
    assert receipt.referred_doctor_name == "Ref 0"
    assert [(row.position, row.name) for row in receipt.additional_referrals] == [(2, "Ref 1"), (3, "Ref 2")]
    only_third = post("OTHER", additional_referrals=extra[1:])
    assert only_third.referred_doctor_id is None and only_third.additional_referrals[0]["position"] == 3
    with pytest.raises(AppException):
        post("OTHER", referred_doctor_id=refs[1].id, additional_referrals=extra)
    refs[2].branch_id = other.id
    db.flush()
    with pytest.raises(AppException):
        post("OTHER", additional_referrals=extra)


def test_phone_suggestions_shared_number_and_scope(db):
    actor, patient, _, workflow = setup_bill(db)
    other = Branch(code="ELSEWHERE", name="Other")
    db.add(other)
    db.flush()
    for i, branch in enumerate([actor.branch_id, other.id]):
        db.add(Patient(branch_id=branch, first_name="Family", last_name=str(i),
                       patient_number=f"FAMILY-{i}", phone="01712345678"))
    db.flush()
    for query in ("01712", "+880 1712-345678", "01712345678"):
        assert {row["patient_number"] for row in workflow.suggest_patients(query, actor)} == {patient.patient_number, "FAMILY-0"}
    with pytest.raises(AppException, match="Several patients"):
        workflow.lookup_samples("01712345678", actor)
    assert workflow.lookup_samples(str(patient.id), actor)["patient_id"] == patient.id


def test_reprint_alias_resolves_only_the_original_record(db):
    actor, patient, post, workflow = setup_bill(db)
    post("CBC", "OTHER", paid=True)
    item = workflow.lookup_samples(str(patient.id), actor)["items"][0]
    sample = workflow.collect_sample(SampleCollectionCreate(lab_order_item_id=item["lab_order_item_id"],
                                                           specimen_type="Test"), actor)
    sticker = workflow.specimen_label(sample.id, actor)
    assert sticker == workflow.specimen_label(sample.id, actor)
    assert len(sticker["barcode"]) == 15
    for key in (sticker["barcode"], sample.sample_barcode):
        rows = workflow.lookup_samples(key, actor)["items"]
        assert [row["id"] for row in rows] == [sample.id]
    workflow.update_sample(sample.id, SampleActionCreate(action="reject", reason="Test rejection"), actor)
    with pytest.raises(AppException):
        workflow.lookup_samples(sticker["barcode"], actor)


def test_latest_bill_group_scan_reprint_and_old_bill_isolation(db):
    actor, patient, post, workflow = setup_bill(db)
    old = post("CBC", paid=True)
    current = post("CBC", "OTHER", "CXR", paid=True)
    db.expire_all()
    result = SampleCollectionLookupRead.model_validate(workflow.lookup_samples("01712345678", actor))
    assert result.invoice_id == current.id
    assert {test.code for test in result.tests} == {"CBC", "OTHER", "CXR"}
    assert len(result.items) == 2
    assert workflow.lookup_samples(old.invoice_number, actor)["invoice_id"] == old.id
    labs = [test.id for test in result.tests if test.department == "laboratory"]
    imaging = [test.id for test in result.tests if test.department == "radiology"]
    request = SampleLabelRequest(patient_id=patient.id, invoice_id=current.id, groups=[labs, imaging])
    labels = workflow.sample_labels(request, actor)
    assert len(labels) == 2 and labels[0]["barcode"] != labels[1]["barcode"]
    assert workflow.sample_labels(request, actor) == labels
    assert not db.scalar(select(DiagnosticSample))
    separate = workflow.sample_labels(request.model_copy(update={"groups": [[key] for key in labs]}), actor)
    assert len(separate) == 2
    assert len(workflow.lookup_samples(separate[0]["barcode"], actor)["items"]) == 1
    new = post("OTHER")
    assert workflow.lookup_samples(str(patient.id), actor)["invoice_id"] == new.id
    unpaid = workflow.lookup_samples(new.invoice_number, actor)
    assert unpaid["items"] == [] and len(unpaid["tests"]) == 1
    assert workflow.sample_labels(SampleLabelRequest(patient_id=patient.id, invoice_id=new.id,
                                  groups=[[new.items[0].id]]), actor)[0]["barcode"]
    scanned = workflow.lookup_samples(labels[0]["barcode"], actor)
    assert scanned["invoice_id"] == current.id and len(scanned["items"]) == 2
    assert {t["id"] for t in scanned["tests"]} == set(labs)
    for invalid in ([labs, labs], [labs + imaging], [[old.items[0].id]], [[]]):
        with pytest.raises(AppException):
            workflow.sample_labels(request.model_copy(update={"groups": invalid}), actor)
    with pytest.raises(AppException):
        workflow.sample_labels(request.model_copy(update={"patient_id": uuid4()}), actor)
    current.status = "void"
    db.flush()
    with pytest.raises(AppException):
        workflow.lookup_samples(labels[0]["barcode"], actor)

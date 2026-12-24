"""Read-only lookup for billing the unbilled orders on a doctor's prescription."""
import re
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.billing import BillingInvoice, BillingInvoiceItem, BillingItemConfig
from app.models.encounter import OPDVisit, OPDVisitOrder
from app.models.patient import Patient
from app.models.pharmacy import PharmacyInvestigationSetting, PharmacyMedicine
from app.models.user import User
from app.modules.patients.repository import PatientsRepository
from app.schemas.billing import (
    BillingDraftItemRead, BillingDraftRead, PrescriptionPatientChoices, PrescriptionPatientMatch,
)


def _patient_name(patient: Patient) -> str:
    return f"{patient.first_name} {patient.last_name}".strip()


def _lookup_patients(db: Session, code: str, identity: UUID | None, actor: User) -> list[Patient]:
    stmt = select(Patient).where(Patient.is_active.is_(True))
    if actor.branch_id:
        stmt = stmt.where(Patient.branch_id == actor.branch_id)
    patient = db.scalar(stmt.where(Patient.id == identity if identity else func.upper(Patient.patient_number) == code.upper()))
    if patient:
        return [patient]
    mobile = re.sub(r"[\s()+-]", "", code)
    mobile = re.sub(r"^(?:0088|88)(?=01)", "", mobile)
    if not re.fullmatch(r"01[0-9]{9}", mobile):
        return []
    return [p for p in PatientsRepository(db).list_patients_by_phone(mobile, actor.branch_id) if p.is_active]


def _unbilled_orders():
    billed = select(BillingInvoiceItem.id).join(BillingInvoiceItem.invoice).where(
        BillingInvoiceItem.source_opd_visit_order_id == OPDVisitOrder.id,
        BillingInvoiceItem.is_active.is_(True), BillingInvoice.is_active.is_(True), BillingInvoice.status != "void",
    ).exists()
    return select(OPDVisitOrder).where(
        OPDVisitOrder.is_active.is_(True), OPDVisitOrder.status != "cancelled",
        OPDVisitOrder.order_type.in_(("prescription", "investigation")),
        OPDVisitOrder.prescription_detail["_withdrawn_from_rx"].as_string().is_distinct_from("true"),
        ~billed,
    )


def _catalog_match(db: Session, model, branch_id, condition):
    stmt = select(model).where(model.is_active.is_(True), condition)
    if branch_id:
        stmt = stmt.where(or_(model.branch_id == branch_id, model.branch_id.is_(None)))
    rows = db.scalars(stmt.limit(2)).all()
    # A partial name, ambiguous strength or department must never pick an arbitrary price.
    return rows[0] if len(rows) == 1 else None


def _draft_item(db: Session, order: OPDVisitOrder, branch_id) -> BillingDraftItemRead:
    name = order.item_name.strip()
    key = name.lower()
    medicine = order.order_type == "prescription"
    module = "pharmacy" if medicine else (order.service_area or "opd_investigation")
    if module == "lab":
        module = "laboratory"
    item = BillingDraftItemRead(
        source_opd_visit_order_id=order.id, source_module=module, source_label=name, quantity=order.quantity,
        source_item_type="medicine" if medicine else "investigation_setting",
    )
    if medicine:
        med = PharmacyMedicine
        catalog_id = (order.prescription_detail or {}).get("catalog_id")
        if catalog_id:
            try:
                match = med.id == UUID(str(catalog_id))
            except ValueError:
                match = False
        else:
            match = or_(
                func.lower(med.name) == key, func.lower(med.sku) == key, func.lower(med.barcode) == key,
                func.lower(func.trim(func.concat_ws(" ", med.name, med.strength))) == key,
            )
        record = _catalog_match(db, med, branch_id, match)
        if record:
            item.source_item_id = record.id
            item.billing_service_name = " ".join(part for part in (record.name, record.strength) if part)
            item.unit_price = record.sale_price
            item.catalog_code = record.sku or record.barcode
    else:
        test = PharmacyInvestigationSetting
        areas = ["laboratory", "lab"] if module == "laboratory" else [module]
        if module == "opd_investigation":
            areas = ["laboratory", "lab", "radiology"]
        match = test.service_area.in_(areas) & or_(func.lower(test.test_name) == key, func.lower(test.code) == key)
        record = _catalog_match(db, test, branch_id, match)
        if record:
            item.source_item_id = record.id
            item.source_module = "laboratory" if record.service_area == "lab" else record.service_area
            item.billing_service_name = record.test_name
            item.unit_price = record.fee
            item.catalog_code = record.code
        else:
            # A hospital may bill an external test through its own service catalog.
            service = BillingItemConfig
            match = (service.source_module == "custom") & or_(
                func.lower(service.service_name) == key, func.lower(service.service_code) == key,
            )
            custom = _catalog_match(db, service, branch_id, match)
            if custom:
                item.source_item_type = "billing_service"
                item.billing_service_id = custom.id
                item.billing_service_name = custom.service_name
                item.unit_price = custom.unit_price
                item.catalog_code = custom.service_code
    if not item.source_item_id and not item.billing_service_id:
        item.warning = "Choose a matching catalog item or remove this line."
    return item


def prescription_draft(db: Session, code: str, actor: User) -> BillingDraftRead | PrescriptionPatientChoices:
    code = code.strip()
    if len(code) < 3:
        raise AppException(422, "prescription_code_required", "Enter a phone number, patient ID or prescription ID.")
    try:
        identity = UUID(code)
    except ValueError:
        identity = None
    visits = select(OPDVisit).join(OPDVisit.patient).where(OPDVisit.is_active.is_(True), Patient.is_active.is_(True))
    if actor.branch_id:
        visits = visits.where(OPDVisit.branch_id == actor.branch_id, Patient.branch_id == actor.branch_id)
    visit = db.scalar(visits.where(OPDVisit.id == identity if identity else func.upper(OPDVisit.visit_number) == code.upper()))
    orders = _unbilled_orders()
    if visit:
        if visit.status not in ("prescribed", "completed") or visit.prescription_status != "finalized":
            raise AppException(409, "prescription_not_finalized", "This prescription is not finalized by the doctor.")
    else:
        patients = _lookup_patients(db, code, identity, actor)
        if not patients:
            raise AppException(404, "prescription_not_found", "No patient or prescription found. Check the phone number or ID.")
        if len(patients) > 1:
            return PrescriptionPatientChoices(patients=[
                PrescriptionPatientMatch(patient_number=p.patient_number, patient_name=_patient_name(p)) for p in patients
            ])
        visit = db.scalar(visits.where(
            OPDVisit.patient_id == patients[0].id, OPDVisit.status.in_(("prescribed", "completed")),
            OPDVisit.prescription_status == "finalized", orders.where(OPDVisitOrder.visit_id == OPDVisit.id).exists(),
        ).order_by(OPDVisit.visit_date.desc(), OPDVisit.created_at.desc(), OPDVisit.id.desc()).limit(1))

    rows = db.scalars(orders.where(OPDVisitOrder.visit_id == visit.id).order_by(OPDVisitOrder.created_at, OPDVisitOrder.id)).all() if visit else []
    if not rows:
        raise AppException(404, "prescription_nothing_to_bill", "No finalized prescription with unbilled tests or medicines was found.")
    doctor = visit.consulting_doctor
    can_refer = doctor and doctor.is_active and any(
        role.is_active and role.is_doctor_role and role.is_referral_role for role in doctor.roles
    )
    return BillingDraftRead(
        patient_id=visit.patient_id, patient_name=_patient_name(visit.patient), patient_number=visit.patient.patient_number,
        source_module="opd", billing_stage="opd_orders", source_opd_visit_id=visit.id,
        internal_referral_user_id=doctor.id if can_refer else None,
        note=f"Prescription {visit.visit_number} · {visit.consulting_doctor_name}",
        source_reference=visit.visit_number, doctor_name=visit.consulting_doctor_name, visit_date=visit.visit_date,
        items=[_draft_item(db, order, visit.branch_id) for order in rows],
    )

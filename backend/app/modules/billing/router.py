from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, get_request_context
from app.dependencies.permissions import require_any_permissions, require_permissions
from app.modules.billing.service import BillingServiceManager
from app.modules.appointments.journey import AppointmentJourney
from app.models.encounter import OPDVisit
from app.models.billing import BillingItemConfig
from app.schemas.billing import (
    BillingDraftRead,
    PrescriptionPatientChoices,
    BillingInvoiceCreate,
    BillingInvoiceFilterParams,
    BillingInvoiceListItem,
    BillingInvoicePreview,
    BillingInvoicePreviewRequest,
    BillingInvoiceRead,
    BillingInvoiceStickerRead,
    BillingSettingsRead,
    BillingSettingsUpdate,
    BillingServiceControlsUpdate,
    BillingInvoiceVoidRequest,
    BillingInvoiceCancelRequest,
    BillingPaymentCreate,
    BillingRefundCreate,
    BillingReturnCreate,
    BillingReferralSummaryRead,
    BillingSummaryRead,
    BillingServiceCreate,
    BillingServiceRead,
    ReferredDoctorCreate,
    ReferredDoctorRead,
)

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/settings", response_model=BillingSettingsRead, dependencies=[Depends(require_permissions("billing.view"))])
def get_billing_settings(user=Depends(get_current_user), db: Session = Depends(get_db)) -> BillingSettingsRead:
    return BillingServiceManager(db).get_settings(user)


@router.patch("/settings", response_model=BillingSettingsRead, dependencies=[Depends(require_permissions("billing.service.manage"))])
def update_billing_settings(
    payload: BillingSettingsUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingSettingsRead:
    return BillingServiceManager(db).update_settings(payload, user, context)


@router.get("/services", response_model=list[BillingServiceRead], dependencies=[Depends(require_any_permissions("billing.view", "information.view"))])
def list_billing_services(user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[BillingServiceRead]:
    return [BillingServiceRead.model_validate(item) for item in BillingServiceManager(db).list_services(user)]


@router.post(
    "/services",
    response_model=BillingServiceRead,
    dependencies=[Depends(require_permissions("billing.service.manage"))],
)
def create_billing_service(
    payload: BillingServiceCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingServiceRead:
    service = BillingServiceManager(db).create_service(payload, user, context)
    return BillingServiceRead.model_validate(service)


@router.patch(
    "/services/{service_id}/controls",
    response_model=BillingServiceRead,
    dependencies=[Depends(require_permissions("billing.service.manage"))],
)
def update_billing_service_controls(
    service_id: UUID,
    payload: BillingServiceControlsUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingServiceRead:
    service = BillingServiceManager(db).update_service_controls(service_id, payload, user, context)
    return BillingServiceRead.model_validate(service)


@router.get("/doctors", response_model=list[ReferredDoctorRead], dependencies=[Depends(require_permissions("billing.view"))])
def list_billing_doctors(user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[ReferredDoctorRead]:
    doctors = BillingServiceManager(db).list_doctors(user)
    return [ReferredDoctorRead.model_validate(doctor) for doctor in doctors]


@router.post(
    "/doctors",
    response_model=ReferredDoctorRead,
    dependencies=[Depends(require_permissions("billing.doctor.manage"))],
)
def create_billing_doctor(
    payload: ReferredDoctorCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReferredDoctorRead:
    doctor = BillingServiceManager(db).create_doctor(payload, user, context)
    return ReferredDoctorRead.model_validate(doctor)


@router.get("/invoices", response_model=list[BillingInvoiceListItem], dependencies=[Depends(require_permissions("billing.view"))])
def list_billing_invoices(
    referral_name: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: str | None = None,
    internal_referral_user_id: UUID | None = None,
    status: str | None = None,
    payment_status: str | None = None,
    source_module: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BillingInvoiceListItem]:
    filters = BillingInvoiceFilterParams(
        q=q, referral_name=referral_name, limit=limit, offset=offset,
        internal_referral_user_id=internal_referral_user_id,
        status=status,
        payment_status=payment_status,
        source_module=source_module,
        date_from=date_from,
        date_to=date_to,
    )
    return [BillingInvoiceListItem.model_validate(item, from_attributes=True) for item in BillingServiceManager(db).list_invoices(user, filters)]


@router.get("/invoices/{invoice_id}", response_model=BillingInvoiceRead, dependencies=[Depends(require_permissions("billing.view"))])
def get_billing_invoice(invoice_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)) -> BillingInvoiceRead:
    invoice = BillingServiceManager(db).get_invoice(invoice_id, user)
    result = BillingInvoiceRead.model_validate(invoice, from_attributes=True)
    # Older invoices predate code snapshots. Match only the unique module/entity
    # pair from this branch or a shared catalog, never a similar service name.
    missing = {i.source_entity_id for i in result.items if not i.service_code and i.source_entity_id}
    if missing:
        c = BillingItemConfig
        codes = {(module, entity): code for module, entity, code in db.execute(
            select(c.source_module, c.source_entity_id, c.service_code).where(
                c.source_entity_id.in_(missing),
                (c.branch_id == invoice.branch_id) | c.branch_id.is_(None),
            )
        )}
        for item in result.items:
            if not item.service_code:
                item.service_code = codes.get((item.source_module, item.source_entity_id))
    return result


@router.get("/invoices/{invoice_id}/appointment-confirmation", dependencies=[Depends(require_permissions("billing.view"))])
def get_appointment_confirmation(invoice_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    invoice = BillingServiceManager(db).get_invoice(invoice_id, user)
    visit = db.scalar(select(OPDVisit).where(OPDVisit.id == invoice.source_opd_visit_id)) if invoice.source_opd_visit_id else None
    if not visit or not visit.source_appointment_id:
        from app.core.exceptions import AppException

        raise AppException(404, "appointment_confirmation_not_found", "This invoice is not linked to an appointment")
    return AppointmentJourney(db).confirmation(visit.source_appointment_id, user)


@router.get(
    "/invoices/{invoice_id}/stickers",
    response_model=list[BillingInvoiceStickerRead],
    dependencies=[Depends(require_permissions("billing.sticker.print"))],
)
def get_billing_invoice_stickers(invoice_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[BillingInvoiceStickerRead]:
    return BillingServiceManager(db).get_invoice_stickers(invoice_id, user)


@router.get("/reports/summary", response_model=BillingSummaryRead, dependencies=[Depends(require_permissions("reporting.financial.view"))])
def get_billing_summary(
    internal_referral_user_id: UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingSummaryRead:
    filters = BillingInvoiceFilterParams(internal_referral_user_id=internal_referral_user_id, date_from=date_from, date_to=date_to)
    return BillingServiceManager(db).get_summary(user, filters)


@router.get("/reports/referrals", response_model=list[BillingReferralSummaryRead], dependencies=[Depends(require_permissions("reporting.financial.view"))])
def get_billing_referral_summary(
    q: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    doctors_only: bool = False,
    date_from: date | None = None,
    date_to: date | None = None,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BillingReferralSummaryRead]:
    filters = BillingInvoiceFilterParams(date_from=date_from, date_to=date_to)
    return BillingServiceManager(db).get_referral_summary(user, filters, q=q, limit=limit, offset=offset, doctors_only=doctors_only)


@router.post("/invoices/preview", response_model=BillingInvoicePreview, dependencies=[Depends(require_permissions("billing.view"))])
def preview_billing_invoice(
    payload: BillingInvoicePreviewRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoicePreview:
    return BillingServiceManager(db).preview_invoice(payload, user)


@router.get("/drafts/opd-prescription", dependencies=[Depends(require_permissions("billing.view"))])
def get_opd_prescription_billing_draft(code: str = Query(min_length=3, max_length=80), user=Depends(get_current_user), db: Session = Depends(get_db)) -> BillingDraftRead | PrescriptionPatientChoices:
    """Look up a prescription by phone, patient ID or barcode. Shared phones require a patient choice."""
    return BillingServiceManager(db).build_opd_prescription_draft(code, user)


@router.get("/drafts/opd-visit/{visit_id}", response_model=BillingDraftRead, dependencies=[Depends(require_permissions("billing.view"))])
def get_opd_billing_draft(visit_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)) -> BillingDraftRead:
    return BillingServiceManager(db).build_opd_visit_draft(visit_id, user)


@router.get("/drafts/ipd-admission/{admission_id}", response_model=BillingDraftRead, dependencies=[Depends(require_permissions("billing.view"))])
def get_ipd_billing_draft(
    admission_id: UUID,
    stage: str = "interim",
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingDraftRead:
    return BillingServiceManager(db).build_ipd_admission_draft(admission_id, user, stage=stage)


@router.post(
    "/invoices",
    response_model=BillingInvoiceRead,
    dependencies=[Depends(require_permissions("billing.invoice.create"))],
)
def create_billing_invoice(
    payload: BillingInvoiceCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoiceRead:
    from app.modules.billing.split_payments import batch
    from app.schemas.billing import BillingPaymentBatch
    if payload.initial_payments:
        require_permissions("billing.payment.collect")(user,db)
        if not payload.request_id:
            from app.core.exceptions import AppException
            raise AppException(422,"request_id_required","A request ID is required for invoice payment batches")
    manager=BillingServiceManager(db)
    invoice = manager.create_invoice(payload,user,context,commit=False)
    if payload.initial_payments:
        invoice=batch(manager,invoice.id,BillingPaymentBatch(request_id=payload.request_id,payments=payload.initial_payments),user,context,commit=False)
    db.commit()
    invoice=manager.get_invoice(invoice.id,user)
    return BillingInvoiceRead.model_validate(invoice, from_attributes=True)


@router.post(
    "/invoices/{invoice_id}/payments",
    response_model=BillingInvoiceRead,
    dependencies=[Depends(require_permissions("billing.payment.collect"))],
)
def collect_billing_payment(
    invoice_id: UUID,
    payload: BillingPaymentCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoiceRead:
    invoice = BillingServiceManager(db).create_payment(invoice_id, payload, user, context)
    return BillingInvoiceRead.model_validate(invoice, from_attributes=True)


@router.post(
    "/invoices/{invoice_id}/refunds",
    response_model=BillingInvoiceRead,
    dependencies=[Depends(require_permissions("billing.payment.refund"))],
)
def create_billing_refund(
    invoice_id: UUID,
    payload: BillingRefundCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoiceRead:
    invoice = BillingServiceManager(db).create_refund(invoice_id, payload, user, context)
    return BillingInvoiceRead.model_validate(invoice, from_attributes=True)


@router.post(
    "/invoices/{invoice_id}/return",
    response_model=BillingInvoiceRead,
    dependencies=[Depends(require_permissions("billing.payment.refund"))],
)
def create_billing_return(
    invoice_id: UUID,
    payload: BillingReturnCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoiceRead:
    invoice = BillingServiceManager(db).create_return(invoice_id, payload, user, context)
    return BillingInvoiceRead.model_validate(invoice, from_attributes=True)


@router.post(
    "/invoices/{invoice_id}/void",
    response_model=BillingInvoiceRead,
    dependencies=[Depends(require_permissions("billing.invoice.void"))],
)
def void_billing_invoice(
    invoice_id: UUID,
    payload: BillingInvoiceVoidRequest,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoiceRead:
    invoice = BillingServiceManager(db).void_invoice(invoice_id, payload, user, context)
    return BillingInvoiceRead.model_validate(invoice, from_attributes=True)

# Operations use billing administration for configuration/corrections and receipt custody.
from fastapi.encoders import jsonable_encoder
from app.modules.billing.operations import BillingOperations
from app.schemas.billing import BillingTypeCreate, BillingInvoiceAmend, BillingHandoverCreate, BillingHandoverAccept


def operation_payload(value):
    # SQLAlchemy public columns only; never serialize internal session state.
    if isinstance(value,list):return [operation_payload(v) for v in value]
    return jsonable_encoder({column.name:getattr(value,column.name) for column in value.__table__.columns})


@router.get('/types', dependencies=[Depends(require_permissions('billing.view'))])
def billing_types(user=Depends(get_current_user),db: Session=Depends(get_db)):
    return operation_payload(BillingOperations(db).types(user))


@router.post('/types', dependencies=[Depends(require_permissions('billing.service.manage'))])
def create_billing_type(payload: BillingTypeCreate,user=Depends(get_current_user),db: Session=Depends(get_db)):
    return operation_payload(BillingOperations(db).create_type(payload,user))


@router.patch('/invoices/{invoice_id}',response_model=BillingInvoiceRead,dependencies=[Depends(require_permissions('billing.service.manage'))])
def amend_billing_invoice(invoice_id: UUID,payload: BillingInvoiceAmend,user=Depends(get_current_user),db: Session=Depends(get_db)):
    return BillingOperations(db).amend(invoice_id,payload,user)


@router.get('/invoices/{invoice_id}/history',dependencies=[Depends(require_permissions('billing.view'))])
def invoice_history(invoice_id: UUID,user=Depends(get_current_user),db: Session=Depends(get_db)):
    return operation_payload(BillingOperations(db).history(invoice_id,user))


@router.get('/cash/balance',dependencies=[Depends(require_permissions('billing.payment.collect'))])
def cashier_balance(user=Depends(get_current_user),db: Session=Depends(get_db)):
    return BillingOperations(db).cash_balance(user)


@router.get('/cash/handovers',dependencies=[Depends(require_permissions('billing.payment.collect'))])
def cash_handovers(user=Depends(get_current_user),db: Session=Depends(get_db)):
    return operation_payload(BillingOperations(db).handovers(user))


@router.post('/cash/handovers',dependencies=[Depends(require_permissions('billing.payment.collect'))])
def submit_cash_handover(payload: BillingHandoverCreate,user=Depends(get_current_user),db: Session=Depends(get_db)):
    return operation_payload(BillingOperations(db).submit_handover(payload,user))


@router.post('/cash/handovers/{handover_id}/accept',dependencies=[Depends(require_permissions('billing.service.manage'))])
def accept_cash_handover(handover_id: UUID,payload: BillingHandoverAccept,user=Depends(get_current_user),db: Session=Depends(get_db)):
    return operation_payload(BillingOperations(db).accept_handover(handover_id,payload,user))


@router.get('/reports/operations',dependencies=[Depends(require_permissions('reporting.financial.view'))])
def billing_operations_report(date_from: date | None=None,date_to: date | None=None,user=Depends(get_current_user),db: Session=Depends(get_db)):
    return BillingOperations(db).statistics(user,date_from,date_to)


@router.get('/cash/receivers',dependencies=[Depends(require_permissions('billing.payment.collect'))])
def cash_receivers(user=Depends(get_current_user),db: Session=Depends(get_db)):
    from sqlalchemy import select
    from app.models.user import User
    from app.modules.auth.service import AuthService
    stmt=select(User).where(User.is_active.is_(True),User.id!=user.id)
    if user.branch_id:stmt=stmt.where(User.branch_id==user.branch_id)
    return [{'id':str(u.id),'name':u.full_name} for u in db.scalars(stmt) if 'billing.service.manage' in AuthService(db).get_effective_permissions(u)]


@router.get('/reports/snapshots',dependencies=[Depends(require_permissions('reporting.financial.view'))])
def saved_billing_reports(user=Depends(get_current_user),db: Session=Depends(get_db)):
    from sqlalchemy import select
    from app.models.billing import BillingReportSnapshot
    stmt=BillingOperations(db).scoped(select(BillingReportSnapshot),BillingReportSnapshot,user).order_by(BillingReportSnapshot.created_at.desc()).limit(100)
    return operation_payload(list(db.scalars(stmt)))


@router.get("/invoices/{invoice_id}/appointment-confirmation", dependencies=[Depends(require_permissions("billing.view"))])
def invoice_appointment_confirmation(invoice_id: UUID,user=Depends(get_current_user),db: Session=Depends(get_db)):
    from app.modules.appointments.journey import AppointmentJourney
    invoice=BillingServiceManager(db).get_invoice(invoice_id,user)
    visit=invoice.source_opd_visit
    if not visit or not visit.source_appointment_id: return None
    return AppointmentJourney(db).confirmation(visit.source_appointment_id,user)


from app.schemas.billing import BillingPaymentBatch, BillingPaymentStatusUpdate
@router.post("/invoices/{invoice_id}/payment-batches",response_model=BillingInvoiceRead,dependencies=[Depends(require_permissions("billing.payment.collect"))])
def collect_payment_batch(invoice_id:UUID,payload:BillingPaymentBatch,user=Depends(get_current_user),context=Depends(get_request_context),db:Session=Depends(get_db)):
    from app.modules.billing.split_payments import batch
    return batch(BillingServiceManager(db),invoice_id,payload,user,context)

@router.put("/invoices/{invoice_id}/payments/{payment_id}/status",response_model=BillingInvoiceRead,dependencies=[Depends(require_permissions("billing.payment.collect"))])
def confirm_pending_payment(invoice_id:UUID,payment_id:UUID,payload:BillingPaymentStatusUpdate,user=Depends(get_current_user),context=Depends(get_request_context),db:Session=Depends(get_db)):
    from app.modules.billing.split_payments import resolve
    return resolve(BillingServiceManager(db),invoice_id,payment_id,payload,user,context)

@router.get("/payment-options",dependencies=[Depends(require_permissions("billing.view"))])
def payment_options(user=Depends(get_current_user),db:Session=Depends(get_db)):
    from sqlalchemy import select
    from app.models.accounting import BankAccount
    stmt=select(BankAccount).where(BankAccount.is_active.is_(True))
    if user.branch_id: stmt=stmt.where(BankAccount.branch_id==user.branch_id)
    return {"mobile_providers":["bkash","nagad","rocket","upay","other"],"bank_accounts":[{"id":str(b.id),"name":b.account_name} for b in db.scalars(stmt)],"manual_recording":True}


# Billing policy administration is part of Billing, independent of the full
# Accounting workspace. Keep legacy settings UI paths compatible.
from app.schemas.billing_policy import PolicyCreate, SettlementCreate
from app.modules.billing.policies import FinancialPolicies


@router.get('/policies', dependencies=[Depends(require_permissions('billing.view'))])
def financial_policies(user=Depends(get_current_user), db: Session=Depends(get_db)):
    return operation_payload(FinancialPolicies(db).list(user))


@router.post('/policies', dependencies=[Depends(require_permissions('billing.service.manage'))])
def create_financial_policy(payload: PolicyCreate, user=Depends(get_current_user), db: Session=Depends(get_db)):
    return operation_payload(FinancialPolicies(db).create(payload,user))


@router.get('/allocations', dependencies=[Depends(require_permissions('reporting.financial.view'))])
def financial_allocations(user=Depends(get_current_user), db: Session=Depends(get_db)):
    return operation_payload(FinancialPolicies(db).entries(user))


@router.post('/settlements', dependencies=[Depends(require_permissions('billing.service.manage'))])
def settle_financial_account(payload: SettlementCreate, user=Depends(get_current_user), db: Session=Depends(get_db)):
    return operation_payload(FinancialPolicies(db).settle(payload,user))


@router.get('/referrers', response_model=list[ReferredDoctorRead], dependencies=[Depends(require_permissions('billing.view'))])
def registered_referrers(
    q: str | None = Query(None, max_length=150),
    referrer_id: UUID | None = None,
    user=Depends(get_current_user),
    db: Session=Depends(get_db),
):
    return BillingServiceManager(db).list_doctors(user, q=q, referrer_id=referrer_id)


@router.post('/referrers', response_model=ReferredDoctorRead, dependencies=[Depends(require_permissions('billing.service.manage'))])
def register_referrer(payload: ReferredDoctorCreate, context=Depends(get_request_context), user=Depends(get_current_user), db: Session=Depends(get_db)):
    return BillingServiceManager(db).create_doctor(payload,user,context)


@router.post('/invoices/{invoice_id}/cancel', response_model=BillingInvoiceRead, dependencies=[Depends(require_permissions('billing.invoice.void', 'billing.payment.refund'))])
def cancel_invoice(invoice_id: UUID, payload: BillingInvoiceCancelRequest, context=Depends(get_request_context), user=Depends(get_current_user), db: Session=Depends(get_db)):
    return BillingServiceManager(db).cancel_invoice(invoice_id,payload,user,context)

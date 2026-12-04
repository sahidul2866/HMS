from datetime import date
from uuid import UUID

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, get_request_context
from app.dependencies.permissions import require_any_permissions, require_permissions
from app.modules.opd.service import OPDService
from app.schemas.encounter import (
    IPDAdmissionRead,
    OPDConvertToIPD,
    OPDPrescriptionAmendRequest,
    OPDPrescriptionHistory,
    OPDSummary,
    OPDVisitConsultationUpdate,
    OPDVisitCreate,
    OPDVisitPaymentUpdate,
    OPDVisitOrderCreate,
    OPDVisitOrderUpdate,
    OPDVisitPage,
    OPDVisitRead,
    OPDVisitStatusUpdate,
    OPDVisitUpdate,
)

router = APIRouter(prefix="/opd", tags=["OPD"])


@router.get("/visits", response_model=list[OPDVisitRead], dependencies=[Depends(require_permissions("opd.view"))])
def list_opd_visits(
    doctor_user_id: UUID | None = None,
    visit_date_from: date | None = None,
    visit_date_to: date | None = None,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OPDVisitRead]:
    visits = OPDService(db).list_visits(user, doctor_user_id, visit_date_from=visit_date_from, visit_date_to=visit_date_to)
    return [OPDVisitRead.model_validate(item, from_attributes=True) for item in visits]


@router.get("/visits/page", response_model=OPDVisitPage, dependencies=[Depends(require_permissions("opd.view"))])
def page_opd_visits(
    doctor_user_id: UUID | None = None,
    search: str | None = Query(default=None, max_length=100),
    status: str | None = None,
    payment_status: str | None = None,
    visit_date: date | None = None,
    sort: Literal["visit_number", "patient", "department", "doctor", "fee", "payment", "status"] = "visit_number",
    direction: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=0, le=100000, description="0 returns every matching visit"),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitPage:
    items, total = OPDService(db).page_visits(
        user, doctor_user_id, search=search, status=status, payment_status=payment_status, visit_date=visit_date,
        sort=sort, direction=direction, page=page, page_size=page_size,
    )
    return OPDVisitPage(items=[OPDVisitRead.model_validate(item, from_attributes=True) for item in items], total=total, page=page, page_size=page_size)


@router.get("/visits/{visit_id}", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.view"))])
def get_opd_visit(visit_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)) -> OPDVisitRead:
    visit = OPDService(db).get_visit(visit_id, user)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.get("/summary", response_model=OPDSummary, dependencies=[Depends(require_permissions("opd.view"))])
def get_opd_summary(doctor_user_id: UUID | None = None, user=Depends(get_current_user), db: Session = Depends(get_db)) -> OPDSummary:
    return OPDService(db).get_summary(user, doctor_user_id)


@router.post("/visits", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.visit.create"))])
def create_opd_visit(
    payload: OPDVisitCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).create_visit(payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.put("/visits/{visit_id}", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.visit.edit"))])
def update_opd_visit(
    visit_id: UUID,
    payload: OPDVisitUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).update_visit(visit_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.put(
    "/visits/{visit_id}/status",
    response_model=OPDVisitRead,
    dependencies=[Depends(require_permissions("opd.visit.manage"))],
)
def update_opd_status(
    visit_id: UUID,
    payload: OPDVisitStatusUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).update_status(visit_id, payload.status, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.put("/visits/{visit_id}/payment", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("billing.payment.collect"))])
def update_opd_payment(
    visit_id: UUID,
    payload: OPDVisitPaymentUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).update_payment(visit_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.post("/visits/{visit_id}/orders", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.prescribe"))])
def create_opd_order(
    visit_id: UUID,
    payload: OPDVisitOrderCreate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).create_order(visit_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.put("/visits/{visit_id}/orders/{order_id}", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.prescribe"))])
def update_opd_order(
    visit_id: UUID,
    order_id: UUID,
    payload: OPDVisitOrderUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).update_order(visit_id, order_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.delete("/visits/{visit_id}/orders/{order_id}", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.prescribe"))])
def delete_opd_order(
    visit_id: UUID,
    order_id: UUID,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).delete_order(visit_id, order_id, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.put("/visits/{visit_id}/consultation", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.prescribe"))])
def update_opd_consultation(
    visit_id: UUID,
    payload: OPDVisitConsultationUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).update_consultation(visit_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.post("/visits/{visit_id}/finalize", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.prescribe"))])
def finalize_opd_prescription(
    visit_id: UUID,
    payload: OPDVisitConsultationUpdate,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = OPDService(db).finalize_prescription(visit_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.post("/visits/{visit_id}/amend", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("opd.prescribe"))])
def amend_opd_prescription(
    visit_id: UUID,
    payload: OPDPrescriptionAmendRequest,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    """Re-open a finalized prescription; finalize again to sign the amended version."""
    visit = OPDService(db).start_amendment(visit_id, payload.reason, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)


@router.get("/visits/{visit_id}/prescription-history", response_model=OPDPrescriptionHistory, dependencies=[Depends(require_permissions("opd.view"))])
def opd_prescription_history(visit_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)) -> OPDPrescriptionHistory:
    return OPDPrescriptionHistory(**OPDService(db).prescription_history(visit_id, user))


@router.post(
    "/visits/{visit_id}/convert-to-ipd",
    response_model=IPDAdmissionRead,
    dependencies=[Depends(require_any_permissions("ipd.admit", "ipd.admission.manage"))],
)
def convert_opd_to_ipd(
    visit_id: UUID,
    payload: OPDConvertToIPD,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IPDAdmissionRead:
    admission = OPDService(db).convert_to_ipd(visit_id, payload, user, context)
    return IPDAdmissionRead.model_validate(admission, from_attributes=True)

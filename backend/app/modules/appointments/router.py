from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, get_request_context
from app.dependencies.permissions import require_any_permissions, require_permissions
from app.modules.appointments.service import AppointmentsService
from app.schemas.appointment import (
    AppointmentCheckInRequest,
    AppointmentCreate,
    AppointmentRead,
    AppointmentStatusUpdate,
    AppointmentUpdate,
    DoctorOPDScheduleRead,
    DoctorOPDScheduleUpsert,
    DoctorSlotsResponse,
    VitalReportRequest,
)
from app.schemas.encounter import OPDVisitRead

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.get("", response_model=list[AppointmentRead], dependencies=[Depends(require_permissions("appointment.view"))])
def list_appointments(user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[AppointmentRead]:
    return AppointmentsService(db).list_appointments(user)


@router.post("", response_model=AppointmentRead, dependencies=[Depends(require_permissions("appointment.book"))])
def create_appointment(
    payload: AppointmentCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentRead:
    return AppointmentsService(db).create_appointment(payload, user)


@router.get("/doctor-schedules", response_model=list[DoctorOPDScheduleRead], dependencies=[Depends(require_any_permissions("opd.view", "information.view"))])
def list_doctor_schedules(
    doctor_user_id: UUID | None = None,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DoctorOPDScheduleRead]:
    return AppointmentsService(db).list_doctor_schedules(user, doctor_user_id)


@router.post("/doctor-schedules", response_model=DoctorOPDScheduleRead, dependencies=[Depends(require_permissions("settings.user.manage"))])
def upsert_doctor_schedule(
    payload: DoctorOPDScheduleUpsert,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DoctorOPDScheduleRead:
    return AppointmentsService(db).upsert_doctor_schedule(payload, user)


@router.get(
    "/doctor-slots",
    response_model=DoctorSlotsResponse,
    dependencies=[Depends(require_any_permissions("opd.view", "information.view", "appointment.book", "telemedicine.view", "telemedicine.appointment.create"))],
)
def get_doctor_slots(
    doctor_user_id: UUID,
    slot_date: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DoctorSlotsResponse:
    return AppointmentsService(db).get_doctor_slots(doctor_user_id, date.fromisoformat(slot_date), user)


@router.put("/{appointment_id}", response_model=AppointmentRead, dependencies=[Depends(require_permissions("appointment.manage"))])
def update_appointment(
    appointment_id: UUID,
    payload: AppointmentUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentRead:
    return AppointmentsService(db).update_appointment(appointment_id, payload, user)


@router.put("/{appointment_id}/status", response_model=AppointmentRead, dependencies=[Depends(require_permissions("appointment.manage"))])
def update_appointment_status(
    appointment_id: UUID,
    payload: AppointmentStatusUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentRead:
    return AppointmentsService(db).update_status(appointment_id, payload.status, user)


@router.post("/{appointment_id}/check-in", response_model=OPDVisitRead, dependencies=[Depends(require_permissions("appointment.manage"))])
def check_in_appointment(
    appointment_id: UUID,
    payload: AppointmentCheckInRequest,
    context=Depends(get_request_context),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OPDVisitRead:
    visit = AppointmentsService(db).check_in_to_opd(appointment_id, payload, user, context)
    return OPDVisitRead.model_validate(visit, from_attributes=True)
from pydantic import BaseModel, Field, model_validator
from app.modules.appointments.journey import AppointmentJourney

class NursingAssessmentRequest(BaseModel):
    vital_signs: str | None = Field(default=None, min_length=3, max_length=4000)
    vital_report: VitalReportRequest | None = None
    current_problem: str | None = Field(default=None, max_length=4000)
    history: str | None = Field(default=None, max_length=4000)
    allergy: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_vitals(self):
        if self.vital_report is None and not self.vital_signs:
            raise ValueError("A structured vital report or legacy vital signs text is required")
        return self

@router.get("/handover-search", dependencies=[Depends(require_permissions("billing.view"))])
def handover_search(q: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return AppointmentJourney(db).lookup(q,user)

@router.get("/nursing-queue", dependencies=[Depends(require_permissions("opd.nursing.assess"))])
def nursing_queue(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return AppointmentJourney(db).nursing_queue(user)

@router.get("/{appointment_id}/confirmation", dependencies=[Depends(require_any_permissions("appointment.view","appointment.book","billing.view","opd.nursing.assess"))])
def appointment_confirmation(appointment_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return AppointmentJourney(db).confirmation(appointment_id,user)

@router.post("/{appointment_id}/billing-handover", dependencies=[Depends(require_permissions("billing.invoice.create"))])
def appointment_handover(appointment_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return AppointmentJourney(db).handover(appointment_id,user)

@router.post("/{appointment_id}/nursing-assessment", dependencies=[Depends(require_permissions("opd.nursing.assess"))])
def nursing_assessment(appointment_id: UUID, payload: NursingAssessmentRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    vital_signs = payload.vital_report.as_text() if payload.vital_report else payload.vital_signs
    return AppointmentJourney(db).assess(appointment_id,vital_signs,user,payload.current_problem,payload.history,payload.allergy)

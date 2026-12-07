from fastapi import APIRouter, Depends
from datetime import date
from uuid import UUID
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_patient_account_or_superadmin_demo
from app.modules.patient_portal.service import PatientPortalService
from app.modules.appointments.journey import AppointmentJourney
from app.core.exceptions import AppException
from app.schemas.portal import PatientAppointmentCreate, PatientAppointmentRead, PatientAppointmentStatusUpdate, PatientPortalOverviewRead
from app.schemas.appointment import DoctorSlotsResponse

router = APIRouter(prefix="/portal", tags=["Patient Portal"])


@router.get("/overview", response_model=PatientPortalOverviewRead)
def portal_overview(user=Depends(get_current_patient_account_or_superadmin_demo), db: Session = Depends(get_db)) -> PatientPortalOverviewRead:
    return PatientPortalService(db).get_overview(user)


@router.get("/appointments", response_model=list[PatientAppointmentRead])
def list_patient_appointments(user=Depends(get_current_patient_account_or_superadmin_demo), db: Session = Depends(get_db)) -> list[PatientAppointmentRead]:
    return PatientPortalService(db).list_appointments(user)


@router.post("/appointments", response_model=PatientAppointmentRead)
def create_patient_appointment(
    payload: PatientAppointmentCreate,
    user=Depends(get_current_patient_account_or_superadmin_demo),
    db: Session = Depends(get_db),
) -> PatientAppointmentRead:
    return PatientPortalService(db).create_appointment(payload, user)


@router.get("/doctor-slots", response_model=DoctorSlotsResponse)
def get_patient_doctor_slots(
    doctor_user_id: UUID,
    slot_date: str,
    user=Depends(get_current_patient_account_or_superadmin_demo),
    db: Session = Depends(get_db),
) -> DoctorSlotsResponse:
    return PatientPortalService(db).get_doctor_slots(doctor_user_id, date.fromisoformat(slot_date), user)


@router.put("/appointments/{appointment_id}/status", response_model=PatientAppointmentRead)
def update_patient_appointment_status(
    appointment_id: UUID,
    payload: PatientAppointmentStatusUpdate,
    user=Depends(get_current_patient_account_or_superadmin_demo),
    db: Session = Depends(get_db),
) -> PatientAppointmentRead:
    return PatientPortalService(db).update_appointment_status(appointment_id, payload.status, user)


@router.get("/appointments/{appointment_id}/confirmation")
def patient_appointment_confirmation(
    appointment_id: UUID,
    user=Depends(get_current_patient_account_or_superadmin_demo),
    db: Session = Depends(get_db),
):
    if not user.patient_id:
        raise AppException(403, "patient_account_required", "A patient portal account is required")
    return AppointmentJourney(db).confirmation(appointment_id, user, patient_id=user.patient_id)

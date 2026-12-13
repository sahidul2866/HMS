"""OPD-only deployments reach clinical care without inventing billing receipts."""
from uuid import uuid4
from sqlalchemy import select, func
from test_opd_workflow_integration import database, db, seed
from test_hospital_licensing import signing_keys, signed_token
from app.core.config import get_settings
from app.models.billing import BillingInvoice, BillingPayment
from app.models.encounter import OPDVisit
from app.models.queue import QueueToken
from app.modules.licensing.service import LicenseService
from app.modules.appointments.service import AppointmentsService
from app.modules.appointments.journey import AppointmentJourney
from app.modules.opd.service import OPDService
from app.schemas.appointment import AppointmentCreate, AppointmentCheckInRequest
from app.schemas.encounter import OPDVisitCreate, OPDVisitConsultationUpdate


def test_opd_only_appointment_and_walkin_reach_prescription_without_billing(db, signing_keys, monkeypatch):
    actor, doctors, patient, slot=seed(db)
    settings=get_settings()
    monkeypatch.setattr(settings,'license_enforcement',True)
    monkeypatch.setattr(settings,'hospital_id',str(uuid4()))
    monkeypatch.setattr(settings,'license_public_key',signing_keys[1])
    LicenseService(db).activate(signed_token(signing_keys,settings,modules=['M08']),actor,{})
    booked=AppointmentsService(db).create_appointment(AppointmentCreate(patient_id=patient.id,doctor_user_id=doctors[0].id,slot_start_at=slot),actor)
    journey=AppointmentJourney(db)
    visit=AppointmentsService(db).check_in_to_opd(booked.id,AppointmentCheckInRequest(department_name='OPD'),actor,{})
    assert visit.consultation_payment_status=='unpaid'
    assert visit.status=='waiting_nursing'
    assert any(row['appointment_id']==booked.id for row in journey.nursing_queue(actor))
    journey.assess(booked.id,'BP 120/80, pulse 72',actor)
    opd=OPDService(db)
    opd.update_status(visit.id,'in_consultation',doctors[0],{})
    signed=opd.finalize_prescription(visit.id,OPDVisitConsultationUpdate(final_diagnosis='Standalone OPD consultation'),doctors[0],{})
    assert signed.prescription_status=='finalized' and signed.consultation_payment_status=='unpaid'
    walkin=opd.create_visit(OPDVisitCreate(patient_id=patient.id,doctor_user_id=doctors[1].id,consulting_doctor_name=doctors[1].full_name,visit_date=slot.date(),slot_start_at=slot,department_name='OPD'),actor,{})
    assert walkin.status=='waiting' and walkin.queue_number
    assert db.scalar(select(QueueToken.id).where(QueueToken.visit_id==walkin.id))
    assert db.scalar(select(func.count()).select_from(BillingInvoice))==0
    assert db.scalar(select(func.count()).select_from(BillingPayment))==0

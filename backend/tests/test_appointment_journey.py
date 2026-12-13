from decimal import Decimal
from uuid import uuid4
from sqlalchemy import select,func
import pytest
from test_opd_workflow_integration import database,db,seed
from app.modules.appointments.service import AppointmentsService
from app.modules.appointments.journey import AppointmentJourney
from app.modules.billing.service import BillingServiceManager
from app.models.encounter import OPDVisit, DoctorOPDSchedule
from app.models.queue import QueueToken
from app.models.scanner import ScanCode
from app.schemas.appointment import AppointmentCreate,AppointmentCheckInRequest
from app.schemas.billing import BillingInvoiceCreate,BillingInvoiceItemCreate,BillingPaymentCreate
from app.core.exceptions import AppException


def test_refund_holds_serial_and_repayment_reuses_it(db):
    from app.schemas.billing import BillingRefundCreate
    actor,patient,a,journey,billing,invoice,body=setup(db)
    billing.create_payment(invoice.id,BillingPaymentCreate(amount=500,payment_method='cash'),actor,{})
    serial=journey.confirmation(a.id,actor)['serial_number']
    billing.create_refund(invoice.id,BillingRefundCreate(amount=100,reason='Test refund'),actor,{})
    c=journey.confirmation(a.id,actor)
    assert not c['serial_confirmed'] and c['queue_status']=='billing_hold'
    billing.create_payment(invoice.id,BillingPaymentCreate(amount=100,payment_method='cash'),actor,{})
    c=journey.confirmation(a.id,actor)
    assert c['serial_confirmed'] and c['serial_number']==serial


def test_paid_marker_cannot_bypass_invoice_and_cancelled_cannot_be_assessed(db):
    from app.modules.opd.service import OPDService
    from app.schemas.encounter import OPDVisitPaymentUpdate
    actor,patient,a,journey,billing,invoice,body=setup(db)
    with pytest.raises(AppException,match='consultation invoice'):
        OPDService(db).update_payment(invoice.source_opd_visit_id,OPDVisitPaymentUpdate(amount=500),actor,{})
    billing.create_payment(invoice.id,BillingPaymentCreate(amount=500,payment_method='cash'),actor,{})
    AppointmentsService(db).check_in_to_opd(a.id,AppointmentCheckInRequest(department_name="Medicine"),actor,{})
    a.status='cancelled';journey.cancelled(a);db.commit()
    with pytest.raises(AppException): journey.assess(a.id,'Recorded vitals',actor)
    assert not journey.confirmation(a.id,actor)['serial_confirmed']


def test_http_confirmation_invoice_link_and_portal_ownership(db):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user, get_current_patient_account_or_superadmin_demo
    actor,patient,a,journey,billing,invoice,body=setup(db)
    original=app.dependency_overrides.copy()
    app.dependency_overrides[get_db]=lambda:db
    app.dependency_overrides[get_current_user]=lambda:actor
    app.dependency_overrides[get_current_patient_account_or_superadmin_demo]=lambda:actor
    try:
        with TestClient(app) as client:
            response=client.get(f'/api/v1/billing/invoices/{invoice.id}/appointment-confirmation')
            assert response.status_code==200,response.text
            assert response.json()['appointment_id']==str(a.id)
            actor.patient_id=patient.id
            assert client.get(f'/api/v1/portal/appointments/{a.id}/confirmation').status_code==200
            actor.patient_id=None
            assert client.get(f'/api/v1/portal/appointments/{a.id}/confirmation').status_code==403
            actor.direct_permissions=[];actor.roles=[]
            assert client.get('/api/v1/appointments/nursing-queue').status_code==403
            assert client.post(f'/api/v1/appointments/{a.id}/billing-handover').status_code==403
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(original)


def setup(db):
    actor,doctors,patient,slot=seed(db)
    appointment=AppointmentsService(db).create_appointment(AppointmentCreate(patient_id=patient.id,doctor_user_id=doctors[0].id,slot_start_at=slot),actor)
    journey=AppointmentJourney(db)
    assert not journey.confirmation(appointment.id,actor)["serial_number"]
    target=journey.handover(appointment.id,actor)
    assert journey.handover(appointment.id,actor)["visit_id"]==target["visit_id"]
    billing=BillingServiceManager(db)
    draft=billing.build_opd_visit_draft(target["visit_id"],actor)
    body=BillingInvoiceCreate(patient_id=patient.id,source_opd_visit_id=target["visit_id"],source_module="opd",billing_stage="opd",items=[BillingInvoiceItemCreate(billing_service_id=draft.items[0].billing_service_id,quantity=1,source_module="opd_visit")])
    invoice=billing.create_invoice(body,actor,{})
    return actor,patient,appointment,journey,billing,invoice,body


def test_booking_billing_arrival_nursing_doctor(db):
    actor,patient,a,journey,billing,invoice,body=setup(db)
    c=journey.confirmation(a.id,actor)
    assert c["billing_status"]=="pending" and c["attendance_status"]=="not_arrived" and c["serial_number"] is None


def test_paid_appointment_leaves_appointment_list_but_remains_in_journey(db):
    actor,patient,a,journey,billing,invoice,body=setup(db)
    assert a.id in {item.id for item in AppointmentsService(db).list_appointments(actor)}

    billing.create_payment(invoice.id,BillingPaymentCreate(amount=500,payment_method='cash'),actor,{})

    assert a.id not in {item.id for item in AppointmentsService(db).list_appointments(actor)}
    assert journey.confirmation(a.id,actor)["billing_status"] == "completed"


def test_paid_appointment_enters_vitals_and_opd_queue_without_checkin(db):
    actor,patient,a,journey,billing,invoice,body=setup(db)

    billing.create_payment(invoice.id,BillingPaymentCreate(amount=500,payment_method='cash'),actor,{})

    confirmation = journey.confirmation(a.id,actor)
    assert confirmation["attendance_status"] == "not_arrived"
    assert confirmation["queue_status"] == "waiting_nursing"
    assert any(item["appointment_id"] == a.id for item in journey.nursing_queue(actor))

    journey.assess(a.id,"BP: 120/80 mmHg",actor)
    assert journey.confirmation(a.id,actor)["queue_status"] == "waiting"
    assert not any(item["appointment_id"] == a.id for item in journey.nursing_queue(actor))

    from app.modules.opd.service import OPDService
    visit_id = journey.confirmation(a.id,actor)["visit_id"]
    OPDService(db).update_status(visit_id,"in_consultation",actor,{})
    OPDService(db).update_status(visit_id,"prescribed",actor,{})
    assert journey.confirmation(a.id,actor)["queue_status"] == "completed"


def test_billing_handover_keeps_booked_slot_after_schedule_change(db):
    actor,doctors,patient,slot=seed(db)
    appointment=AppointmentsService(db).create_appointment(
        AppointmentCreate(patient_id=patient.id,doctor_user_id=doctors[0].id,slot_start_at=slot),actor
    )
    db.query(DoctorOPDSchedule).filter(DoctorOPDSchedule.doctor_user_id == doctors[0].id).delete()
    db.commit()

    target=AppointmentJourney(db).handover(appointment.id,actor)

    assert target["patient_id"] == patient.id
    assert target["visit_id"]
    visit = db.get(OPDVisit, target["visit_id"])
    assert visit is not None
    assert visit.slot_start_at == slot


def test_early_checkin_no_serial_and_lookup_ownership(db):
    actor,patient,a,journey,billing,invoice,_=setup(db)
    AppointmentsService(db).check_in_to_opd(a.id,AppointmentCheckInRequest(department_name="Medicine"),actor,{})
    assert journey.confirmation(a.id,actor)["serial_number"] is None
    assert journey.lookup(a.appointment_number,actor)[0]["id"]==a.id
    assert journey.lookup(patient.patient_number,actor)[0]["id"]==a.id
    patient.phone="01712345678";db.add(ScanCode(code_value="TEST-PATIENT-BARCODE",purpose="patient_id",record_type="patient",record_id=patient.id,branch_id=actor.branch_id));db.commit()
    assert journey.lookup("01712345678",actor)[0]["id"]==a.id
    assert journey.lookup("TEST-PATIENT-BARCODE",actor)[0]["id"]==a.id
    with pytest.raises(AppException): journey.confirmation(a.id,actor,patient_id=uuid4())
    assert journey.confirmation(a.id,actor,patient_id=patient.id)["patient_id"]==patient.id


def test_cancelled_booking_cannot_be_handed_to_billing(db):
    actor,doctors,patient,slot=seed(db)
    svc=AppointmentsService(db)
    a=svc.create_appointment(AppointmentCreate(patient_id=patient.id,doctor_user_id=doctors[0].id,slot_start_at=slot),actor)
    svc.update_status(a.id,"cancelled",actor)
    with pytest.raises(AppException): AppointmentJourney(db).handover(a.id,actor)


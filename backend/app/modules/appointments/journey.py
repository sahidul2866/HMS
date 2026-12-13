"""Appointment handover and paid consultation readiness; no payment gateway assumptions."""
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from sqlalchemy import select, or_, func
from app.core.exceptions import AppException
from app.core.licensing import domain_allowed
from app.models.encounter import Appointment, OPDVisit, DoctorSlotBooking
from app.models.billing import BillingInvoice, BillingPayment
from app.models.patient import Patient
from app.models.queue import QueueToken
from app.models.scanner import ScanCode
from app.models.configuration import ConfigurationProfile
from app.modules.queue.service import QueueService, patient_label
from app.schemas.queue import QueueTokenCreate
from app.schemas.encounter import OPDVisitCreate

class AppointmentJourney:
    def __init__(self, db): self.db = db

    def financial_ready(self, visit):
        return bool(visit) and (not domain_allowed(self.db, "billing") or visit.consultation_payment_status == "paid")

    def accessible(self, appointment_id, actor, patient_id=None, lock=False):
        stmt=select(Appointment).where(Appointment.id==appointment_id)
        if patient_id is not None: stmt=stmt.where(Appointment.patient_id==patient_id)
        if actor.branch_id: stmt=stmt.where(Appointment.branch_id==actor.branch_id)
        if lock: stmt=stmt.with_for_update(of=Appointment)
        appointment=self.db.scalar(stmt)
        if not appointment: raise AppException(404,"appointment_not_found","Appointment not found")
        if patient_id is None:
            from app.modules.appointments.service import AppointmentsService
            AppointmentsService(self.db)._get_accessible_appointment(appointment_id,actor)
        return appointment

    def visit(self, appointment):
        return self.db.scalar(select(OPDVisit).where(OPDVisit.source_appointment_id==appointment.id).order_by(OPDVisit.created_at.asc()))

    def invoice(self, visit):
        if not visit: return None
        return self.db.scalar(select(BillingInvoice).where(BillingInvoice.source_opd_visit_id==visit.id,BillingInvoice.billing_stage=="opd",BillingInvoice.status!="void").order_by(BillingInvoice.created_at.desc()))

    def handover(self, appointment_id, actor):
        appointment=self.accessible(appointment_id,actor,lock=True)
        if appointment.status in {"cancelled","completed"}: raise AppException(409,"appointment_closed","This appointment is closed")
        visit=self.visit(appointment)
        if not visit:
            from app.modules.opd.service import OPDService
            visit=OPDService(self.db).create_visit(OPDVisitCreate(patient_id=appointment.patient_id,doctor_user_id=appointment.doctor_user_id,
                visit_date=appointment.appointment_at.astimezone(ZoneInfo("Asia/Dhaka")).date(),slot_start_at=appointment.slot_start_at or appointment.appointment_at,
                consulting_doctor_name=appointment.doctor.full_name,department_name=appointment.doctor.department.name if appointment.doctor.department else "General OPD",
                chief_complaint=appointment.reason,visit_type=appointment.visit_type or "new",note=appointment.note),actor,{},source_appointment_id=appointment.id,
                commit=False,defer_arrival=True,validate_slot_schedule=False,create_slot_booking=False)
        if not domain_allowed(self.db,"billing"):
            self.sync_serial(visit,actor)
        invoice=self.invoice(visit)
        self.db.commit()
        return {"appointment_id":appointment.id,"patient_id":appointment.patient_id,"visit_id":visit.id,"invoice_id":invoice.id if invoice else None}

    def lookup(self, query, actor):
        from app.utils.phone import patient_phone_expr, normalize_phone
        query=query.strip()
        if not query: return []
        scan=self.db.scalar(select(ScanCode).where(ScanCode.code_value==query,ScanCode.is_active.is_(True)))
        conditions=[Appointment.appointment_number==query,Patient.patient_number==query]
        name_pattern = f"%{query}%"
        conditions.extend([Patient.first_name.ilike(name_pattern), Patient.last_name.ilike(name_pattern), func.concat(Patient.first_name, " ", Patient.last_name).ilike(name_pattern)])
        digits=normalize_phone(query)
        if digits:
            if digits.startswith("00880"): digits=digits[4:]
            elif digits.startswith("880"): digits=digits[2:]
            if len(digits)==11 and digits.startswith("01"): conditions.append(patient_phone_expr(Patient.phone)==digits)
        if scan and scan.record_type in {"patient","appointment"}:
            conditions.append((Patient.id if scan.record_type=="patient" else Appointment.id)==scan.record_id)
        receipt_appointment_ids = select(OPDVisit.source_appointment_id).join(
            BillingInvoice, BillingInvoice.source_opd_visit_id == OPDVisit.id,
        ).join(
            BillingPayment, BillingPayment.invoice_id == BillingInvoice.id,
        ).where(
            BillingPayment.receipt_number == query,
            BillingPayment.status == "settled",
            BillingInvoice.status != "void",
            OPDVisit.source_appointment_id.is_not(None),
        )
        conditions.append(Appointment.id.in_(receipt_appointment_ids))
        invoice_appointment_ids = select(OPDVisit.source_appointment_id).join(
            BillingInvoice, BillingInvoice.source_opd_visit_id == OPDVisit.id,
        ).where(
            BillingInvoice.invoice_number == query,
            BillingInvoice.status != "void",
            OPDVisit.source_appointment_id.is_not(None),
        )
        conditions.append(Appointment.id.in_(invoice_appointment_ids))
        stmt=select(Appointment).join(Patient,Patient.id==Appointment.patient_id).where(or_(*conditions)).order_by(Appointment.appointment_at.desc())
        if actor.branch_id: stmt=stmt.where(Appointment.branch_id==actor.branch_id)
        rows=[]
        for appointment in self.db.scalars(stmt):
            try: self.accessible(appointment.id,actor)
            except AppException: continue
            rows.append({"id":appointment.id,"appointment_number":appointment.appointment_number,"patient_name":patient_label(appointment.patient),"patient_number":appointment.patient.patient_number,"doctor_name":appointment.doctor.full_name,"appointment_at":appointment.appointment_at,"status":appointment.status})
        return rows

    def sync_serial(self, visit, actor):
        if not visit.billing_serial_required: return
        self.db.flush()
        self.db.refresh(visit,with_for_update={"of":OPDVisit})
        token=self.db.scalar(select(QueueToken).where(QueueToken.visit_id==visit.id,QueueToken.queue_scope=="opd"))
        eligible=self.financial_ready(visit)
        if not eligible:
            if token and token.status not in {"in_progress","completed","cancelled"}: token.status="billing_hold"; visit.queue_status="billing_hold"
            if visit.status not in {"in_consultation","completed","prescribed","cancelled"}: visit.status="awaiting_billing"
            return
        if visit.source_appointment and visit.source_appointment.status=="cancelled": return
        if not token:
            token=QueueService(self.db).ensure_token(QueueTokenCreate(queue_scope="opd",module="opd",service_area="consultation",department_name=visit.department_name,
                doctor_user_id=visit.consulting_doctor_user_id,patient_id=visit.patient_id,patient_label=patient_label(visit.patient),source_type="opd_visit",source_id=visit.id,
                visit_id=visit.id,appointment_id=visit.source_appointment_id,due_at=visit.slot_start_at,meta={"entry_type":"appointment","billing_required":True}),actor,commit=False)
        if token.status not in {"called","recalled","in_progress","completed","cancelled","no_show"}:
            token.status="waiting_nursing" if not visit.nursing_assessed_at else "waiting"
            visit.queue_status=token.status
            visit.status=token.status
        visit.queue_number=token.token_number

    def cancelled(self, appointment):
        visit=self.visit(appointment)
        if visit and visit.billing_serial_required:
            visit.status="cancelled"
            token=self.db.scalar(select(QueueToken).where(QueueToken.visit_id==visit.id,QueueToken.queue_scope=="opd"))
            if token: token.status="cancelled"; visit.queue_status="cancelled"

    def assess(self, appointment_id, vitals, actor, current_problem=None, history=None, allergy=None):
        appointment=self.accessible(appointment_id,actor,lock=True)
        visit=self.visit(appointment)
        if appointment.status in {"cancelled", "completed"} or not visit or not visit.billing_serial_required or visit.status == "cancelled" or not self.financial_ready(visit):
            raise AppException(409,"nursing_not_ready","Complete consultation payment first")
        if not visit.nursing_assessed_at:
            visit.vital_signs=vitals.strip()
            if current_problem and current_problem.strip(): visit.chief_complaint=current_problem.strip()
            if history and history.strip(): visit.history_of_present_illness=history.strip()
            if allergy and allergy.strip():
                visit.allergy = allergy.strip()
                visit.note = f"Allergy: {allergy.strip()}"
            visit.nursing_assessed_at=datetime.now(UTC)
            visit.nursing_assessed_by=actor.id
            self.sync_serial(visit,actor)
            from app.modules.audit.service import AuditService
            AuditService(self.db).log(user_id=actor.id,action="opd.nursing.assess",module="opd",entity_type="opd_visit",entity_id=str(visit.id),detail={"appointment_id":str(appointment.id)},context={})
            self.db.commit()
        return self.confirmation(appointment_id,actor)

    def nursing_queue(self, actor):
        stmt=select(OPDVisit).where(OPDVisit.billing_serial_required.is_(True),OPDVisit.nursing_assessed_at.is_(None),OPDVisit.status!="cancelled")
        if domain_allowed(self.db,"billing"): stmt=stmt.where(OPDVisit.consultation_payment_status=="paid")
        if actor.branch_id: stmt=stmt.where(OPDVisit.branch_id==actor.branch_id)
        return [self.confirmation(v.source_appointment_id,actor) for v in self.db.scalars(stmt)]

    def confirmation(self, appointment_id, actor, patient_id=None):
        a=self.accessible(appointment_id,actor,patient_id)
        visit=self.visit(a); invoice=self.invoice(visit)
        token=self.db.scalar(select(QueueToken).where(QueueToken.visit_id==visit.id,QueueToken.queue_scope=="opd")) if visit else None
        booking=self.db.scalar(select(DoctorSlotBooking).where(DoctorSlotBooking.appointment_id==a.id))
        contact={}
        profiles=list(self.db.scalars(select(ConfigurationProfile).where(ConfigurationProfile.is_active.is_(True),ConfigurationProfile.profile_type.in_(["patient_portal_settings","invoice_layout"]),or_(ConfigurationProfile.branch_id==a.branch_id,ConfigurationProfile.branch_id.is_(None))).order_by(ConfigurationProfile.is_default.desc())))
        profiles.sort(key=lambda p:p.branch_id!=a.branch_id)
        for profile in profiles:
            data=profile.payload or {}
            for key in ["hospital_name","hospital_address","hospital_phone"]:
                if not contact.get(key) and isinstance(data.get(key),str): contact[key]=data[key]
        eligible=bool(visit and (not domain_allowed(self.db,"billing") or (invoice and invoice.status!="void" and invoice.due_amount<=0 and self.financial_ready(visit))))
        return {"appointment_id":a.id,"appointment_number":a.appointment_number,"patient_id":a.patient_id,"patient_name":" ".join(filter(None,[a.patient.first_name,a.patient.last_name])),"patient_number":a.patient.patient_number,
            "doctor_name":a.doctor.full_name,"department":a.doctor.department.name if a.doctor.department else "General OPD","specialization":a.doctor.opd_prescription_header_specialty,
            "appointment_at":a.appointment_at,"slot_end_at":booking.slot_end_at if booking else None,"branch_name":a.branch.name if a.branch else contact.get("hospital_name"),
            "location":a.branch.address if a.branch and a.branch.address else contact.get("hospital_address"),"hospital_phone":contact.get("hospital_phone"),
            "consultation_fee":visit.consultation_fee if visit else a.doctor.opd_consultation_fee,"appointment_status":a.status,
            "billing_status":"completed" if eligible else "pending","payment_status":invoice.payment_status if invoice else "unpaid",
            "serial_number":token.token_number if token else None,"serial_confirmed":bool(eligible and token and token.status not in {"cancelled","billing_hold","no_show"}),
            "queue_status":token.status if token else "not_assigned","attendance_status":visit.attendance_status if visit else "not_arrived",
            "nursing_assessed":bool(visit and visit.nursing_assessed_at),"vital_signs":visit.vital_signs if visit else None,"invoice_id":invoice.id if invoice else None,"invoice_number":invoice.invoice_number if invoice else None,
            "total_amount":invoice.total_amount if invoice else None,"paid_amount":invoice.paid_amount if invoice else Decimal("0"),"due_amount":invoice.due_amount if invoice else None,
            "receipt_references":[p.receipt_number for p in invoice.payments if p.status == "settled"] if invoice else [],"visit_id":visit.id if visit else None}

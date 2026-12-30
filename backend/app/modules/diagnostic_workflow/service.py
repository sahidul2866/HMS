from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import String, or_, select, text
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models.billing import BillingInvoice, BillingInvoiceItem
from app.models.billing_links import BillingItemLink
from app.models.diagnostic_workflow import DiagnosticSample, ReportDelivery
from app.models.laboratory import LabOrder, LabOrderItem, LabResult
from app.models.radiology import RadiologyReport, RadiologyOrder
from app.models.encounter import OPDVisitOrder
from app.models.patient import Patient
from app.models.scanner import ScanCode
from app.models.user import User
from app.modules.laboratory.service import LaboratoryService
from app.modules.radiology.service import RadiologyService
from app.modules.audit.service import AuditService
from app.schemas.diagnostic_workflow import ReportDeliveryCreate, SampleActionCreate, SampleCollectionCreate


class DiagnosticWorkflowService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _has_eligible_diagnostic_payment(self, patient_id, branch_id, source_ids: list, legacy_order_id=None) -> bool:
        from app.core.licensing import domain_allowed
        if not domain_allowed(self.db, 'billing'):
            return True
        source_ids = [value for value in source_ids if value]
        source_match = [
            BillingInvoiceItem.source_entity_id.in_(source_ids),
            BillingItemLink.source_entity_id.in_(source_ids),
        ]
        if legacy_order_id:
            source_match.append(BillingInvoiceItem.source_opd_visit_order_id == legacy_order_id)
        stmt = (
            select(BillingInvoice.id)
            .join(BillingInvoiceItem, BillingInvoiceItem.invoice_id == BillingInvoice.id)
            .outerjoin(BillingItemLink, BillingItemLink.invoice_item_id == BillingInvoiceItem.id)
            .where(
                BillingInvoice.patient_id == patient_id,
                BillingInvoice.status.not_in(["void", "consolidated"]),
                BillingInvoice.payment_status.in_(["paid", "partial"]),
                or_(*source_match),
            )
        )
        if branch_id:
            stmt = stmt.where(BillingInvoice.branch_id == branch_id)
        return self.db.scalar(stmt.limit(1)) is not None

    def _paid_diagnostic_sources(self, candidates: list[tuple]) -> set:
        """Batched form of _has_eligible_diagnostic_payment.

        candidates: (key, patient_id, branch_id, source_ids, legacy_order_id). Returns the keys whose
        source is billed on a paid/partial, non-void invoice of the same patient (and branch).
        """
        if not candidates:
            return set()
        from app.core.licensing import domain_allowed
        if not domain_allowed(self.db, 'billing'):
            return {candidate[0] for candidate in candidates}
        wanted = {sid for _, _, _, ids, legacy in candidates for sid in [*ids, legacy] if sid}
        hits: dict = {}
        wanted_list = list(wanted)
        for start in range(0, len(wanted_list), 5000):
            chunk = wanted_list[start:start + 5000]
            base = (
                select(BillingInvoice.patient_id, BillingInvoice.branch_id, BillingInvoiceItem.source_entity_id, BillingInvoiceItem.source_opd_visit_order_id, BillingItemLink.source_entity_id)
                .join(BillingInvoiceItem, BillingInvoiceItem.invoice_id == BillingInvoice.id)
                .outerjoin(BillingItemLink, BillingItemLink.invoice_item_id == BillingInvoiceItem.id)
                .where(BillingInvoice.status.not_in(["void", "consolidated"]), BillingInvoice.payment_status.in_(["paid", "partial"]))
            )
            # Three index-friendly lookups instead of one OR that forces a full scan.
            for condition in (
                BillingInvoiceItem.source_entity_id.in_(chunk),
                BillingInvoiceItem.source_opd_visit_order_id.in_(chunk),
                BillingItemLink.source_entity_id.in_(chunk),
            ):
                for patient_id, branch_id, entity_id, opd_order_id, link_entity_id in self.db.execute(base.where(condition)):
                    for kind, value in (("entity", entity_id), ("opd", opd_order_id), ("entity", link_entity_id)):
                        if value in wanted:
                            hits.setdefault((kind, value), set()).add((patient_id, branch_id))
        paid = set()
        for key, patient_id, branch_id, source_ids, legacy_order_id in candidates:
            owners = set()
            for sid in source_ids:
                owners |= hits.get(("entity", sid), set())
            if legacy_order_id:
                owners |= hits.get(("opd", legacy_order_id), set())
            if any(owner_patient == patient_id and (not branch_id or owner_branch == branch_id) for owner_patient, owner_branch in owners):
                paid.add(key)
        return paid

    def list_sample_worklist(self, actor: User) -> list[dict]:
        stmt = (
            select(LabOrder)
            .options(selectinload(LabOrder.items), selectinload(LabOrder.patient))
            .where(LabOrder.status.not_in(["cancelled", "verified"]))
            .order_by(LabOrder.created_at.asc())
        )
        if actor.branch_id:
            stmt = stmt.where(LabOrder.branch_id == actor.branch_id)
        rows = []
        orders = list(self.db.scalars(stmt))
        pairs = [(order, item) for order in orders for item in order.items]
        paid = self._paid_diagnostic_sources([(item.id, order.patient_id, order.branch_id, [order.id, item.id], None) for order, item in pairs])
        item_ids = [item.id for _, item in pairs if item.id in paid]
        samples = {
            sample.lab_order_item_id: sample
            for sample in (self.db.scalars(select(DiagnosticSample).where(DiagnosticSample.lab_order_item_id.in_(item_ids), DiagnosticSample.is_active.is_(True))) if item_ids else [])
        }
        for order, item in pairs:
                if item.id not in paid:
                    continue
                sample = samples.get(item.id)
                rows.append({
                    "id": sample.id if sample else item.id,
                    "lab_order_id": order.id,
                    "lab_order_item_id": item.id,
                    "patient_id": order.patient_id,
                    "patient_number": order.patient.patient_number,
                    "patient_name": f"{order.patient.first_name} {order.patient.last_name}".strip(),
                    "order_number": order.order_number,
                    "test_name": item.test_name,
                    "specimen_type": sample.specimen_type if sample else (item.specimen_type or "Blood"),
                    "sample_barcode": sample.sample_barcode if sample else None,
                    "destination": sample.destination if sample else None,
                    "status": sample.status if sample else ("collected" if order.collected_at else "pending"),
                    "collected_at": sample.collected_at if sample else order.collected_at,
                    "handed_over_at": sample.handed_over_at if sample else None,
                    "received_at": sample.received_at if sample else None,
                    "container_type": sample.container_type if sample else None,
                    "collection_site": sample.collection_site if sample else None,
                    "fasting_status": sample.fasting_status if sample else None,
                    "patient_origin": sample.patient_origin if sample else ("ipd" if order.admission_id else "opd"),
                    "ward_cabin": sample.ward_cabin if sample else None,
                    "collection_phase": sample.collection_phase if sample else None,
                    "phase_interval_minutes": sample.phase_interval_minutes if sample else None,
                    "scheduled_collection_at": sample.scheduled_collection_at if sample else None,
                    "repeat_reason": sample.repeat_reason if sample else None,
                    "can_collect": not sample and item.status not in {"cancelled", "verified"},
                    "can_handover": bool(sample and sample.status == "collected"),
                    "can_reprint": bool(sample and sample.sample_barcode),
                    "source_type": "laboratory",
                })
        from app.modules.opd.repository import OPDRepository
        legacy_orders = [order for order in OPDRepository(self.db).list_investigation_orders("laboratory", actor.branch_id, unlinked_only=True) if not order.lab_order_id]
        legacy_paid = self._paid_diagnostic_sources([(order.id, order.visit.patient_id, order.visit.branch_id, [order.id], order.id) for order in legacy_orders])
        legacy_ids = [order.id for order in legacy_orders if order.id in legacy_paid]
        legacy_samples = {
            sample.legacy_order_id: sample
            for sample in (self.db.scalars(select(DiagnosticSample).where(DiagnosticSample.legacy_order_id.in_(legacy_ids), DiagnosticSample.is_active.is_(True))) if legacy_ids else [])
        }
        for order in legacy_orders:
            if order.id not in legacy_paid:
                continue
            sample = legacy_samples.get(order.id)
            rows.append({
                "id": sample.id if sample else order.id,
                "lab_order_id": order.lab_order_id or order.id,
                "lab_order_item_id": order.id,
                "patient_id": order.visit.patient_id,
                "patient_number": order.visit.patient.patient_number,
                "patient_name": f"{order.visit.patient.first_name} {order.visit.patient.last_name}".strip(),
                "order_number": order.visit.visit_number,
                "test_name": order.item_name,
                "specimen_type": sample.specimen_type if sample else "Blood",
                "sample_barcode": sample.sample_barcode if sample else None,
                "destination": sample.destination if sample else None,
                "status": sample.status if sample else ("collected" if order.sample_collected_at else order.status),
                "collected_at": sample.collected_at if sample else order.sample_collected_at,
                "handed_over_at": sample.handed_over_at if sample else None,
                "received_at": sample.received_at if sample else None,
                "container_type": sample.container_type if sample else None,
                "collection_site": sample.collection_site if sample else None,
                "fasting_status": sample.fasting_status if sample else None,
                "patient_origin": sample.patient_origin if sample else "opd",
                "ward_cabin": sample.ward_cabin if sample else None,
                "collection_phase": sample.collection_phase if sample else None,
                "phase_interval_minutes": sample.phase_interval_minutes if sample else None,
                "scheduled_collection_at": sample.scheduled_collection_at if sample else None,
                "repeat_reason": sample.repeat_reason if sample else None,
                "can_collect": not sample and order.status not in {"cancelled", "verified", "completed"},
                "can_handover": bool(sample and sample.status == "collected"),
                "can_reprint": bool(sample and sample.sample_barcode),
                "source_type": "legacy_opd",
            })
        return rows

    def lookup_samples(self, query: str, actor: User) -> dict:
        value = query.strip()
        if not value:
            raise AppException(400, "sample_lookup_required", "Enter a barcode, patient number, patient ID, mobile number or order number")
        patient = self.db.scalar(
            select(Patient).where(
                or_(
                    Patient.patient_number.ilike(value),
                    Patient.phone == value,
                    Patient.id.cast(String) == value,
                )
            )
        )
        if not patient:
            code = self.db.scalar(select(ScanCode).where(ScanCode.code_value == value, ScanCode.is_active.is_(True)))
            if code and code.record_id and code.record_type == "patient":
                patient = self.db.get(Patient, code.record_id)
        if not patient:
            sample = self.db.scalar(select(DiagnosticSample).where(DiagnosticSample.sample_barcode == value, DiagnosticSample.is_active.is_(True)))
            if sample:
                patient = self.db.get(Patient, sample.patient_id)
        if not patient:
            lab_order = self.db.scalar(select(LabOrder).where(LabOrder.order_number.ilike(value)))
            if lab_order:
                patient = self.db.get(Patient, lab_order.patient_id)
        if not patient:
            legacy = self.db.scalar(select(OPDVisitOrder).where(OPDVisitOrder.id.cast(String) == value))
            if legacy and legacy.visit:
                patient = self.db.get(Patient, legacy.visit.patient_id)
        if not patient:
            raise AppException(404, "sample_patient_not_found", "No patient or diagnostic order matched the lookup")
        if actor.branch_id and patient.branch_id and actor.branch_id != patient.branch_id:
            raise AppException(403, "forbidden", "Patient belongs to a different branch")
        items = [row for row in self.list_sample_worklist(actor) if row["patient_id"] == patient.id]
        return {
            "patient_id": patient.id,
            "patient_number": patient.patient_number,
            "patient_name": f"{patient.first_name} {patient.last_name}".strip(),
            "mobile": patient.phone,
            "items": items,
        }

    def sample_collection_stats(self, actor: User) -> dict:
        today = datetime.now(UTC).date()
        rows = self.list_sample_worklist(actor)
        return {
            "total_daily_collections": sum(1 for row in rows if row.get("collected_at") and row["collected_at"].date() == today),
            "pending_orders": sum(1 for row in rows if row["status"] in {"pending", "rejected"}),
            "collected": sum(1 for row in rows if row["status"] == "collected"),
            "handed_over": sum(1 for row in rows if row["status"] == "handed_over"),
            "received": sum(1 for row in rows if row["status"] == "received"),
        }

    def collect_sample(self, payload: SampleCollectionCreate, actor: User) -> DiagnosticSample:
        item = self.db.scalar(
            select(LabOrderItem)
            .options(selectinload(LabOrderItem.order).selectinload(LabOrder.patient))
            .where(LabOrderItem.id == payload.lab_order_item_id)
            .with_for_update()
        )
        if not item or not item.order or item.order.status == "cancelled":
            legacy_order = self.db.scalar(select(OPDVisitOrder).where(OPDVisitOrder.id == payload.lab_order_item_id).with_for_update())
            if not legacy_order or legacy_order.order_type != "investigation" or legacy_order.service_area != "laboratory":
                raise AppException(404, "sample_order_not_found", "The laboratory sample order was not found")
            if actor.branch_id and legacy_order.visit.branch_id and actor.branch_id != legacy_order.visit.branch_id:
                raise AppException(403, "forbidden", "The sample order belongs to a different branch")
            existing = self.db.scalar(select(DiagnosticSample).where(DiagnosticSample.legacy_order_id == legacy_order.id, DiagnosticSample.is_active.is_(True)))
            if existing and existing.status in {"collected", "handed_over", "received"}:
                return existing
            if existing:
                existing.is_active = False
            now = datetime.now(UTC)
            sample = DiagnosticSample(
                branch_id=legacy_order.visit.branch_id,
                patient_id=legacy_order.visit.patient_id,
                visit_id=legacy_order.visit_id,
                legacy_order_id=legacy_order.id,
                specimen_type=payload.specimen_type.strip(),
                sample_barcode=f"SMP-{now.strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
                destination=payload.destination.strip() if payload.destination else None,
                container_type=payload.container_type.strip() if payload.container_type else None,
                collection_site=payload.collection_site.strip() if payload.collection_site else None,
                fasting_status=payload.fasting_status,
                patient_origin=payload.patient_origin,
                ward_cabin=payload.ward_cabin.strip() if payload.ward_cabin else None,
                collection_phase=payload.collection_phase.strip() if payload.collection_phase else None,
                phase_interval_minutes=payload.phase_interval_minutes,
                scheduled_collection_at=payload.scheduled_collection_at,
                repeat_reason=payload.repeat_reason.strip() if payload.repeat_reason else None,
                status="collected",
                collected_at=now,
                collected_by_user_id=actor.id,
                note=payload.note.strip() if payload.note else None,
                created_by=actor.id,
                updated_by=actor.id,
            )
            self.db.add(sample)
            legacy_order.status = "collected"
            legacy_order.sample_collected_at = legacy_order.sample_collected_at or now
            legacy_order.sample_collected_by_user_id = legacy_order.sample_collected_by_user_id or actor.id
            AuditService(self.db).log(actor.id, "sample.collection.create", "diagnostic_workflow", "diagnostic_sample", str(sample.id), {"source": "legacy_opd", "origin": sample.patient_origin}, {})
            self.db.commit()
            self.db.refresh(sample)
            return sample
        order = item.order
        if actor.branch_id and order.branch_id and actor.branch_id != order.branch_id:
            raise AppException(403, "forbidden", "The sample order belongs to a different branch")
        existing = self.db.scalar(select(DiagnosticSample).where(DiagnosticSample.lab_order_item_id == item.id, DiagnosticSample.is_active.is_(True)))
        if existing and existing.status in {"collected", "handed_over", "received"}:
            return existing
        if existing:
            existing.is_active = False
        now = datetime.now(UTC)
        sample = DiagnosticSample(
            branch_id=order.branch_id,
            patient_id=order.patient_id,
            visit_id=order.visit_id,
            lab_order_id=order.id,
            lab_order_item_id=item.id,
            specimen_type=payload.specimen_type.strip(),
            sample_barcode=f"SMP-{now.strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
            destination=payload.destination.strip() if payload.destination else None,
            container_type=payload.container_type.strip() if payload.container_type else None,
            collection_site=payload.collection_site.strip() if payload.collection_site else None,
            fasting_status=payload.fasting_status,
            patient_origin=payload.patient_origin,
            ward_cabin=payload.ward_cabin.strip() if payload.ward_cabin else None,
            collection_phase=payload.collection_phase.strip() if payload.collection_phase else None,
            phase_interval_minutes=payload.phase_interval_minutes,
            scheduled_collection_at=payload.scheduled_collection_at,
            repeat_reason=payload.repeat_reason.strip() if payload.repeat_reason else None,
            status="collected",
            collected_at=now,
            collected_by_user_id=actor.id,
            note=payload.note.strip() if payload.note else None,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.db.add(sample)
        order.status = "collected" if order.status == "pending" else order.status
        order.collected_at = order.collected_at or now
        order.collected_by_user_id = order.collected_by_user_id or actor.id
        order.updated_by = actor.id
        AuditService(self.db).log(actor.id, "sample.collection.create", "diagnostic_workflow", "diagnostic_sample", str(sample.id), {"source": "laboratory", "origin": sample.patient_origin}, {})
        self.db.commit()
        self.db.refresh(sample)
        return sample

    def update_sample(self, sample_id, payload: SampleActionCreate, actor: User) -> DiagnosticSample:
        sample = self.db.scalar(
            select(DiagnosticSample)
            .where(DiagnosticSample.id == sample_id, DiagnosticSample.is_active.is_(True))
            .with_for_update()
        )
        if not sample:
            raise AppException(404, "sample_not_found", "The sample record was not found")
        if actor.branch_id and sample.branch_id and actor.branch_id != sample.branch_id:
            raise AppException(403, "forbidden", "The sample belongs to a different branch")
        now = datetime.now(UTC)
        if payload.action == "handover":
            if sample.status != "collected":
                raise AppException(409, "sample_handover_invalid", "Only a collected sample can be handed over")
            sample.status = "handed_over"
            sample.handed_over_at = now
            sample.handed_over_by_user_id = actor.id
        elif payload.action == "receive":
            if sample.status not in {"collected", "handed_over"}:
                raise AppException(409, "sample_receive_invalid", "Only collected or handed-over samples can be received")
            sample.status = "received"
            sample.received_at = now
            sample.received_by_user_id = actor.id
        else:
            if not payload.reason or not payload.reason.strip():
                raise AppException(400, "repeat_reason_required", "A rejection or repeat reason is required")
            sample.status = "rejected"
            sample.repeat_reason = payload.reason.strip()[:80]
            sample.rejected_at = now
            sample.rejected_by_user_id = actor.id
        sample.updated_by = actor.id
        AuditService(self.db).log(actor.id, f"sample.collection.{payload.action}", "diagnostic_workflow", "diagnostic_sample", str(sample.id), {"status": sample.status, "reason": payload.reason}, {})
        self.db.commit()
        self.db.refresh(sample)
        return sample

    def deliver_report(self, payload: ReportDeliveryCreate, actor: User) -> ReportDelivery:
        from app.core.licensing import domain_allowed
        if domain_allowed(self.db, 'billing'):
            invoice = self.db.scalar(select(BillingInvoice).where(BillingInvoice.id == payload.invoice_id).with_for_update())
            if not invoice or invoice.status in {"void", "consolidated"}:
                raise AppException(404, "invoice_not_found", "The report invoice was not found")
            if invoice.patient_id != payload.patient_id:
                raise AppException(403, "patient_mismatch", "The invoice does not belong to this patient")
            if invoice.due_amount > 0:
                raise AppException(409, "report_payment_due", "Complete the outstanding invoice before report delivery")
            if actor.branch_id and invoice.branch_id and actor.branch_id != invoice.branch_id:
                raise AppException(403, "forbidden", "The invoice belongs to a different branch")
            branch_id, patient_id, invoice_id = invoice.branch_id, invoice.patient_id, invoice.id
            order = self._delivery_report(payload, actor)
            candidate_ids = {order.id, *[source.id for source in order.source_visit_orders]}
            if isinstance(order, LabOrder): candidate_ids.update(item.id for item in order.items)
            linked = any(item.source_opd_visit_order_id in candidate_ids or item.source_entity_id in candidate_ids
                         or any(link.source_entity_id in candidate_ids for link in item.item_links) for item in invoice.items)
            if not linked:
                raise AppException(409,'report_invoice_mismatch','The paid invoice must cover this report')
        else:
            order = self._delivery_report(payload, actor)
            branch_id, patient_id, invoice_id = order.branch_id, order.patient_id, None
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:reference))"), {"reference":f"report-delivery:{patient_id}:{payload.report_type}:{payload.report_number.strip()}"})
        existing = self.db.scalar(select(ReportDelivery).where(ReportDelivery.patient_id == patient_id,
                                    ReportDelivery.report_type == payload.report_type,
                                    ReportDelivery.report_number == payload.report_number))
        if existing:
            return existing
        now = datetime.now(UTC)
        delivery = ReportDelivery(
            branch_id=branch_id,
            patient_id=patient_id,
            invoice_id=invoice_id,
            lab_order_id=payload.lab_order_id,
            radiology_order_id=payload.radiology_order_id,
            report_number=payload.report_number.strip(),
            report_type=payload.report_type,
            status="delivered",
            delivered_to=payload.delivered_to.strip(),
            receiver_relation=payload.receiver_relation.strip() if payload.receiver_relation else None,
            delivered_at=now,
            delivered_by_user_id=actor.id,
            note=payload.note.strip() if payload.note else None,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.db.add(delivery)
        self.db.commit()
        self.db.refresh(delivery)
        return delivery

    def _delivery_report(self, payload, actor):
        from app.modules.licensing.service import LicenseService
        laboratory = payload.report_type == 'laboratory'
        LicenseService(self.db).assert_module('M16' if laboratory else 'M18')
        identity = payload.lab_order_id if laboratory else payload.radiology_order_id
        if not identity or (payload.lab_order_id and payload.radiology_order_id):
            raise AppException(409,'report_not_ready','Select a completed report belonging to this patient')
        order = self.db.get(LabOrder if laboratory else RadiologyOrder, identity)
        if (not order or not order.is_active or order.patient_id != payload.patient_id
                or (actor.branch_id and order.branch_id != actor.branch_id)
                or order.status not in {'completed','verified','approved','report_completed'}):
            raise AppException(409,'report_not_ready','Select a completed report belonging to this patient')
        model = LabResult if laboratory else RadiologyReport
        report = self.db.scalar(select(model.id).where(model.order_id==order.id, model.report_number==payload.report_number.strip(),model.is_active.is_(True)))
        if not report:
            raise AppException(409,'report_not_ready','The report reference does not match this completed order')
        return order

    def lookup_delivery(self, query: str, actor: User) -> dict:
        value = query.strip()
        patient = self.db.scalar(
            select(Patient).where(
                (Patient.patient_number.ilike(value)) |
                (Patient.phone == value) |
                (Patient.id.cast(String) == value)
            )
        )
        if not patient:
            code = self.db.scalar(select(ScanCode).where(ScanCode.code_value == value, ScanCode.record_type == "patient", ScanCode.is_active.is_(True)))
            if code and code.record_id:
                patient = self.db.get(Patient, code.record_id)
        if not patient:
            raise AppException(404, "patient_not_found", "No patient matched the barcode, patient ID or mobile number")
        if actor.branch_id and patient.branch_id and actor.branch_id != patient.branch_id:
            raise AppException(403, "forbidden", "Patient belongs to a different branch")
        from app.core.licensing import domain_allowed
        reports = (LaboratoryService(self.db).list_worklist(actor) if domain_allowed(self.db, 'laboratory') else []) + (RadiologyService(self.db).list_worklist(actor) if domain_allowed(self.db, 'radiology') else [])
        patient_reports = [item for item in reports if item.patient_id == patient.id]
        now = datetime.now(UTC)
        for item in patient_reports:
            source_ids = [value for value in (item.order_id, item.lab_order_id, item.radiology_order_id) if value]
            match = self.db.execute(
                select(BillingInvoice, BillingInvoiceItem.priority)
                .join(BillingInvoiceItem, BillingInvoiceItem.invoice_id == BillingInvoice.id)
                .outerjoin(BillingItemLink, BillingItemLink.invoice_item_id == BillingInvoiceItem.id)
                .where(
                    BillingInvoice.patient_id == patient.id,
                    BillingInvoice.status.not_in(["void", "consolidated"]),
                    or_(
                        BillingInvoiceItem.source_entity_id.in_(source_ids),
                        BillingItemLink.source_entity_id.in_(source_ids),
                        BillingInvoiceItem.source_opd_visit_order_id == item.order_id,
                    ),
                )
                .order_by(BillingInvoice.created_at.desc()).limit(1)
            ).first()
            invoice, billed_priority = match if match else (None, None)
            item.invoice_id = invoice.id if invoice else None
            item.invoice_number = invoice.invoice_number if invoice else None
            if item.lab_order_id:
                item.report_number = self.db.scalar(select(LabResult.report_number).where(LabResult.order_id == item.lab_order_id).order_by(LabResult.created_at.desc()))
                item.report_type = "laboratory"
            elif item.radiology_order_id:
                item.report_number = self.db.scalar(select(RadiologyReport.report_number).where(RadiologyReport.order_id == item.radiology_order_id).order_by(RadiologyReport.created_at.desc()))
                item.report_type = "radiology"
            completed = item.status in {"completed", "verified", "approved", "report_completed"}
            if not completed:
                item.report_release_status = "pending"
                item.report_release_allowed = False
                # A missing tariff duration requires confirmation, not a rolling estimate.
                if not billed_priority and not item.tentative_report_at:
                    item.tentative_report_at = now + timedelta(hours=72)
            elif not item.report_release_allowed:
                item.report_release_status = "payment_due"
                item.tentative_report_at = item.completed_at
            else:
                item.report_release_status = "ready"
                item.tentative_report_at = item.completed_at
        return {
            "patient_id": patient.id,
            "patient_number": patient.patient_number,
            "patient_name": f"{patient.first_name} {patient.last_name}".strip(),
            "mobile": patient.phone,
            "reports": patient_reports,
        }

    def report_delivery_stats(self, actor: User) -> dict:
        start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        delivered_stmt = select(ReportDelivery.id).where(ReportDelivery.delivered_at >= start)
        if actor.branch_id:
            delivered_stmt = delivered_stmt.where(ReportDelivery.branch_id == actor.branch_id)
        delivered_today = len(self.db.scalars(delivered_stmt).all())
        from app.core.licensing import domain_allowed
        reports = (LaboratoryService(self.db).list_worklist(actor) if domain_allowed(self.db, 'laboratory') else []) + (RadiologyService(self.db).list_worklist(actor) if domain_allowed(self.db, 'radiology') else [])
        ready = due = pending = 0
        for item in reports:
            if item.status not in {"completed", "verified", "approved", "report_completed"}:
                pending += 1
            elif item.report_release_allowed:
                ready += 1
            else:
                due += 1
        return {"delivered_today": delivered_today, "ready_reports": ready, "payment_due_reports": due, "pending_reports": pending}

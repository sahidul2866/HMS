from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models.billing import BillingInvoice, BillingInvoiceItem
from app.models.encounter import OPDVisitOrder
from app.models.laboratory import LabOrder, LabOrderItem, LabResult, LabResultItem
from app.models.user import User
from app.modules.audit.service import AuditService
from app.modules.laboratory.repository import LaboratoryRepository
from app.modules.opd.repository import OPDRepository
from app.schemas.encounter import ClinicalInvestigationResultUpdate, ClinicalInvestigationWorkItemRead
from app.schemas.laboratory import LaboratorySummaryRead
from app.utils import diagnostic_worklist as worklist
from app.utils.enums import AuditAction


class LaboratoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.legacy_repository = OPDRepository(db)
        self.repository = LaboratoryRepository(db)

    def list_worklist(self, actor: User, *, q: str | None = None, status: str | None = None, patient_id=None, finished_limit: int = worklist.DEFAULT_FINISHED_LIMIT) -> list[ClinicalInvestigationWorkItemRead]:
        test_names = (
            select(func.string_agg(LabOrderItem.test_name, " "))
            .where(LabOrderItem.order_id == LabOrder.id)
            .correlate(LabOrder)
            .scalar_subquery()
        )
        new_orders, legacy_orders = worklist.load_worklist(
            self.db,
            order_model=LabOrder,
            legacy_area="laboratory",
            legacy_link_column=OPDVisitOrder.lab_order_id,
            order_loaders=[selectinload(LabOrder.items), selectinload(LabOrder.results)],
            order_search_columns=[test_names],
            branch_id=actor.branch_id,
            q=q,
            status=status,
            patient_id=patient_id,
            finished_limit=finished_limit,
        )
        from app.core.licensing import domain_allowed
        billing_licensed = domain_allowed(self.db, 'billing')
        dues = worklist.release_map(self.db, [o.id for o in legacy_orders] + [identity for o in new_orders for identity in [o.id, *[s.id for s in o.source_visit_orders]]])
        new_items = [self._serialize_new(order, (not billing_licensed or worklist.release_allowed(dues, [order.id, *[s.id for s in order.source_visit_orders]]))) for order in new_orders]
        legacy_items = [self._serialize_legacy(order, (not billing_licensed or worklist.release_allowed(dues, [order.id]))) for order in legacy_orders]
        return sorted(new_items + legacy_items, key=lambda x: (x.visit_date, x.order_id), reverse=True)

    def get_worklist_item(self, order_id, actor: User) -> ClinicalInvestigationWorkItemRead:
        order = self.repository.get_order(order_id)
        if order:
            if actor.branch_id and order.branch_id and actor.branch_id != order.branch_id:
                raise AppException(403, "forbidden", "Laboratory order belongs to a different branch")
            return self._serialize_new(order)
        legacy = self.db.get(OPDVisitOrder, order_id)
        if not legacy or legacy.order_type != "investigation" or legacy.service_area != "laboratory":
            raise AppException(404, "clinical_order_not_found", "Laboratory order not found")
        if actor.branch_id and legacy.visit and legacy.visit.branch_id != actor.branch_id:
            raise AppException(403, "forbidden", "Laboratory order belongs to a different branch")
        return self._serialize_legacy(legacy)

    def get_summary(self, actor: User) -> LaboratorySummaryRead:
        new_counts = self.repository.get_summary_counts(actor.branch_id)
        legacy_items = self.legacy_repository.list_investigation_orders("laboratory", actor.branch_id)
        # Exclude linked legacy orders
        legacy_items = [o for o in legacy_items if not o.lab_order_id]
        return LaboratorySummaryRead(
            total_orders=new_counts["total_orders"] + len(legacy_items),
            pending_orders=new_counts["pending_orders"] + len([i for i in legacy_items if i.status == "pending"]),
            collected_orders=new_counts["collected_orders"] + len([i for i in legacy_items if i.status == "collected"]),
            in_progress_orders=new_counts["in_progress_orders"] + len([i for i in legacy_items if i.status == "in_progress"]),
            completed_orders=new_counts["completed_orders"] + len([i for i in legacy_items if i.status == "completed"]),
            verified_orders=new_counts["verified_orders"] + len([i for i in legacy_items if i.status == "verified"]),
        )

    def update_result(self, order_id, payload: ClinicalInvestigationResultUpdate, actor: User, context: dict[str, str | None]) -> ClinicalInvestigationWorkItemRead:
        from app.modules.auth.service import AuthService
        permissions = set(AuthService(self.db).get_effective_permissions(actor))
        required = "laboratory.verify_result" if payload.status == "verified" else "laboratory.result.enter"
        if required not in permissions:
            raise AppException(403, "clinical_result_permission", "Your account cannot perform this result action; ask an authorized department reviewer")
        # Try new table first
        self.db.execute(select(LabOrder.id).where(LabOrder.id == order_id).with_for_update())
        lab_order = self.repository.get_order(order_id)
        if lab_order:
            if lab_order.status == "cancelled":
                raise AppException(409, "clinical_order_cancelled", "This order was cancelled and cannot be processed")
            if actor.branch_id and lab_order.branch_id and actor.branch_id != lab_order.branch_id:
                raise AppException(403, "forbidden", "Laboratory order belongs to a different branch")
            if lab_order.status == "verified" and "laboratory.verify_result" not in permissions:
                raise AppException(403, "clinical_verified_result", "A verified result requires an authorized reviewer to change it")
            result = lab_order.results[0] if lab_order.results else None
            result_text = payload.result_text if payload.result_text is not None else (result.overall_interpretation if result else None)
            if payload.status == "verified" and not (result_text or "").strip():
                raise AppException(422, "clinical_result_required", "Enter and review the result before verifying the report")
            if payload.sample_note is not None:
                lab_order.note = payload.sample_note
            if payload.result_text is not None:
                if result is None and payload.result_text.strip():
                    result = LabResult(order_id=lab_order.id, report_number=f"LABR-{uuid4().hex[:24].upper()}", created_by=actor.id)
                    lab_order.results.append(result)
                if result:
                    result.overall_interpretation = payload.result_text
                    result.updated_by = actor.id
            if result:
                result.status = "final" if payload.status == "verified" else "preliminary"
                result.approved_at = datetime.now(UTC) if payload.status == "verified" else None
                result.approved_by_user_id = actor.id if payload.status == "verified" else None
            lab_order.status = payload.status
            if payload.status in {"collected", "in_progress", "completed", "verified"} and not lab_order.collected_at:
                lab_order.collected_at = datetime.now(UTC)
                lab_order.collected_by_user_id = actor.id
            if payload.status in {"completed", "verified"}:
                lab_order.completed_at = lab_order.completed_at or datetime.now(UTC)
                lab_order.completed_by_user_id = actor.id
            else:
                lab_order.completed_at = None
                lab_order.completed_by_user_id = None
            if payload.status == "verified":
                lab_order.verified_at = datetime.now(UTC)
                lab_order.verified_by_user_id = actor.id
            else:
                lab_order.verified_at = None
                lab_order.verified_by_user_id = None
            from app.modules.ipd.diagnostic_sync import sync_diagnostic
            sync_diagnostic(self.db,lab_order,'lab',actor)
            lab_order.updated_by = actor.id
            AuditService(self.db).log(
                user_id=actor.id,
                action=AuditAction.OPD_INVESTIGATION_RESULT_UPDATE,
                module="laboratory",
                entity_type="lab_order",
                entity_id=str(lab_order.id),
                detail={"service_area": "laboratory", "status": payload.status, "order_number": lab_order.order_number},
                context=context,
            )
            self.db.commit()
            self.db.refresh(lab_order)
            return self._serialize_new(lab_order)

        # Fallback to legacy
        order = self.legacy_repository.get_order(order_id)
        if not order or order.order_type != "investigation" or order.service_area != "laboratory":
            raise AppException(404, "laboratory_order_not_found", "Laboratory work item not found")
        if actor.branch_id and order.visit.branch_id and actor.branch_id != order.visit.branch_id:
            raise AppException(403, "forbidden", "Laboratory order belongs to a different branch")

        if order.status == "cancelled":
            raise AppException(409, "clinical_order_cancelled", "This order was cancelled and cannot be processed")
        if order.status == "verified" and "laboratory.verify_result" not in permissions:
            raise AppException(403, "clinical_verified_result", "A verified result requires an authorized reviewer to change it")
        if payload.status == "verified" and not (payload.result_text if payload.result_text is not None else order.result_text or "").strip():
            raise AppException(422, "clinical_result_required", "Enter and review the result before verifying the report")
        order.status = payload.status
        if payload.sample_note is not None: order.sample_note = payload.sample_note
        if payload.result_text is not None: order.result_text = payload.result_text
        if payload.status in {"collected", "in_progress", "completed", "verified"} and not order.sample_collected_at:
            order.sample_collected_at = datetime.now(UTC)
            order.sample_collected_by_user_id = actor.id
        if payload.status in {"completed", "verified"}:
            order.completed_at = order.completed_at or datetime.now(UTC)
            order.completed_by_user_id = actor.id
        else:
            order.completed_at = None
            order.completed_by_user_id = None
        if payload.status == "verified":
            order.verified_at = datetime.now(UTC)
            order.verified_by_user_id = actor.id
        else:
            order.verified_at = None
            order.verified_by_user_id = None
        order.updated_by = actor.id
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.OPD_INVESTIGATION_RESULT_UPDATE,
            module="laboratory",
            entity_type="opd_visit_order",
            entity_id=str(order.id),
            detail={"service_area": "laboratory", "status": payload.status, "visit_number": order.visit.visit_number},
            context=context,
        )
        self.db.commit()
        self.db.refresh(order)
        return self._serialize_legacy(order)

    def _serialize_new(self, order: LabOrder, release_allowed: bool | None = None) -> ClinicalInvestigationWorkItemRead:
        visit = order.visit
        admission = order.admission if order.admission_id else None
        patient = order.patient
        item = min(order.items, key=lambda entry: (entry.created_at, str(entry.id))) if order.items else None
        result = order.results[0] if order.results else None
        if release_allowed is None:
            release_allowed = self._report_release_allowed([source.id for source in order.source_visit_orders])
        return ClinicalInvestigationWorkItemRead(
            order_id=order.id,
            priority=order.priority,
            tentative_report_at=order.report_due_at,
            admission_id=order.admission_id,
            visit_id=visit.id if visit else order.visit_id,
            visit_number=visit.visit_number if visit else (admission.admission_number if admission else ""),
            visit_date=visit.visit_date if visit else (admission.admitted_at.date() if admission else order.created_at.date()),
            patient_id=patient.id if patient else order.patient_id,
            patient_number=patient.patient_number if patient else "",
            patient_name=f"{patient.first_name} {patient.last_name}" if patient else "",
            consulting_doctor_name=visit.consulting_doctor_name if visit else (admission.attending_doctor_name if admission else ""),
            service_area="laboratory",
            item_name=item.test_name if item else "Lab Order",
            room_number=None,
            quantity=item.quantity if item else 1,
            instructions=None,
            chief_complaint=visit.chief_complaint if visit else None,
            diagnosis=(visit.final_diagnosis or visit.provisional_diagnosis) if visit else None,
            status=order.status,
            sample_note=order.note,
            sample_collected_at=order.collected_at,
            result_text=result.overall_interpretation if result else None,
            completed_at=order.completed_at,
            verified_at=order.verified_at,
            lab_order_id=order.id,
            radiology_order_id=None,
            report_release_allowed=release_allowed,
            report_release_status="ready" if release_allowed else "payment_due",
        )

    def _serialize_legacy(self, order, release_allowed: bool | None = None) -> ClinicalInvestigationWorkItemRead:
        if release_allowed is None:
            release_allowed = self._report_release_allowed([order.id])
        return ClinicalInvestigationWorkItemRead(
            order_id=order.id,
            visit_id=order.visit_id,
            visit_number=order.visit.visit_number,
            visit_date=order.visit.visit_date,
            patient_id=order.visit.patient_id,
            patient_number=order.visit.patient.patient_number,
            patient_name=f"{order.visit.patient.first_name} {order.visit.patient.last_name}",
            consulting_doctor_name=order.visit.consulting_doctor_name,
            service_area=order.service_area or "laboratory",
            item_name=order.item_name,
            room_number=order.room_number,
            quantity=order.quantity,
            instructions=order.instructions,
            chief_complaint=order.visit.chief_complaint,
            diagnosis=order.visit.final_diagnosis or order.visit.provisional_diagnosis,
            status=order.status,
            sample_note=order.sample_note,
            sample_collected_at=order.sample_collected_at,
            result_text=order.result_text,
            completed_at=order.completed_at,
            verified_at=order.verified_at,
            lab_order_id=order.lab_order_id,
            radiology_order_id=order.radiology_order_id,
            report_release_allowed=release_allowed,
            report_release_status="ready" if release_allowed else "payment_due",
        )

    def _report_release_allowed(self, order_ids: list) -> bool:
        from app.core.licensing import domain_allowed
        if not domain_allowed(self.db, 'billing'):
            return True
        if not order_ids:
            return False
        invoices = self.db.scalars(
            select(BillingInvoice)
            .join(BillingInvoiceItem, BillingInvoiceItem.invoice_id == BillingInvoice.id)
            .where(BillingInvoiceItem.source_opd_visit_order_id.in_(order_ids), BillingInvoice.status != "void")
            .order_by(BillingInvoice.created_at.desc())
        ).unique().all()
        return bool(invoices) and all(invoice.due_amount <= 0 for invoice in invoices)

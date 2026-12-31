from datetime import UTC, datetime, timedelta
from secrets import randbelow
from uuid import uuid4

from sqlalchemy import String, func, or_, select, text
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models.billing import BillingInvoice, BillingInvoiceItem, BillingItemConfig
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
from app.schemas.diagnostic_workflow import ReportDeliveryCreate, SampleActionCreate, SampleCollectionCreate, SampleLabelRequest
from app.utils.phone import normalize_phone, patient_phone_expr
from app.core.licensing import domain_allowed


def _demographics(patient):
    return {field: getattr(patient, field) for field in
            ("gender", "date_of_birth", "reported_age_value", "reported_age_unit")}


def _identity(patient):
    return {**_demographics(patient), "patient_id": patient.id, "patient_number": patient.patient_number,
            "patient_name": f"{patient.first_name} {patient.last_name}".strip(), "mobile": patient.phone}


def _local_phone(value):
    digits = normalize_phone(value) or ""
    return digits.removeprefix("0088") if digits.startswith("00880") else digits.removeprefix("88") if digits.startswith("880") else digits



class DiagnosticWorkflowService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _has_eligible_diagnostic_payment(self, patient_id, branch_id, source_ids: list, legacy_order_id=None) -> bool:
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

    def list_sample_worklist(self, actor: User, *, patient_id=None) -> list[dict]:
        stmt = (
            select(LabOrder)
            .options(selectinload(LabOrder.items), selectinload(LabOrder.patient))
            .where(LabOrder.status.not_in(["cancelled", "verified"]))
            .order_by(LabOrder.created_at.asc())
        )
        if actor.branch_id:
            stmt = stmt.where(LabOrder.branch_id == actor.branch_id)
        if patient_id:
            stmt = stmt.where(LabOrder.patient_id == patient_id)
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
                    **_demographics(order.patient),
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
        legacy_orders = [order for order in OPDRepository(self.db).list_investigation_orders("laboratory", actor.branch_id, unlinked_only=True, patient_id=patient_id) if not order.lab_order_id]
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
                **_demographics(order.visit.patient),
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

    def suggest_patients(self, query: str, actor: User) -> list[dict]:
        value = query.strip()
        if len(value) < 2 or len(value) > 150:
            return []
        phone = patient_phone_expr(Patient.phone)
        digits = _local_phone(value)
        if digits and all(ch.isdigit() or ch in " +-()" for ch in value):
            match = phone.contains(digits)
            exact = phone == digits
        else:
            name = func.lower(func.concat(Patient.first_name, " ", Patient.last_name))
            match = or_(func.lower(Patient.patient_number).contains(value.lower(), autoescape=True),
                        name.contains(value.lower(), autoescape=True))
            exact = func.lower(Patient.patient_number) == value.lower()
        stmt = select(Patient).where(Patient.is_active.is_(True), match)
        if actor.branch_id:
            stmt = stmt.where(Patient.branch_id == actor.branch_id)
        stmt = stmt.order_by(exact.desc(), Patient.updated_at.desc(), Patient.id).limit(12)
        return [_identity(patient) for patient in self.db.scalars(stmt)]

    def _sample_invoices(self, actor: User):
        stmt = select(BillingInvoice).where(BillingInvoice.is_active.is_(True), BillingInvoice.status == "posted")
        if actor.branch_id:
            stmt = stmt.where(BillingInvoice.branch_id == actor.branch_id)
        return stmt.options(
            selectinload(BillingInvoice.items).selectinload(BillingInvoiceItem.item_links),
            selectinload(BillingInvoice.items).selectinload(BillingInvoiceItem.source_opd_visit_order),
            selectinload(BillingInvoice.refunds),
        )

    def _billed_tests(self, invoice):
        lines = [line for line in invoice.items if line.is_active and line.returnable_quantity > 0
                 and line.source_module in {"lab", "laboratory", "radiology"}]
        lines.sort(key=lambda line: (line.created_at, line.id))
        missing = {line.source_entity_id for line in lines if line.source_entity_id
                   and not (line.financial_snapshot or {}).get("service_code")}
        codes = {}
        if missing:
            config = BillingItemConfig
            codes = {(module, entity): code for module, entity, code in self.db.execute(
                select(config.source_module, config.source_entity_id, config.service_code).where(
                    config.source_entity_id.in_(missing), or_(config.branch_id == invoice.branch_id, config.branch_id.is_(None))
                ).order_by(config.branch_id.is_not(None))
            )}
        return {line.id: {"id": line.id, "name": line.service_name,
                          "code": (line.financial_snapshot or {}).get("service_code") or codes.get((line.source_module, line.source_entity_id)),
                          "department": "radiology" if line.source_module == "radiology" else "laboratory"}
                for line in lines}

    @staticmethod
    def _invoice_rows(invoice, test_ids, rows):
        # Older links sometimes store the order ID in a link named lab_order_item.
        sources = set()
        for line in invoice.items:
            if line.id not in test_ids:
                continue
            sources.update((line.source_entity_id, line.source_opd_visit_order_id))
            sources.update(link.source_entity_id for link in line.item_links if link.is_active)
            if line.source_opd_visit_order:
                sources.add(line.source_opd_visit_order.lab_order_id)
        return [r for r in rows if r["lab_order_id"] in sources or r["lab_order_item_id"] in sources]

    def lookup_samples(self, query: str, actor: User) -> dict:
        value = query.strip()
        if not value:
            raise AppException(400, "sample_lookup_required", "Enter a patient, bill, order or sample number")
        billing = domain_allowed(self.db, "billing")
        code = self.db.scalar(select(ScanCode).where(ScanCode.code_value == value, ScanCode.is_active.is_(True),
                              or_(ScanCode.expires_at.is_(None), ScanCode.expires_at > datetime.now(UTC))))
        if code and actor.branch_id and code.branch_id and code.branch_id != actor.branch_id:
            raise AppException(403, "forbidden", "This code belongs to a different branch")
        label = code if code and code.purpose == "sample_collection_label" and code.record_type == "billing_invoice" else None
        invoice = None
        if billing:
            match = (BillingInvoice.id == code.record_id if code and code.record_type == "billing_invoice"
                     else BillingInvoice.invoice_number == value.upper())
            invoice = self.db.scalar(self._sample_invoices(actor).where(match))
        if label and not invoice:
            raise AppException(409, "sample_label_inactive", "This label no longer belongs to an active invoice")
        patient = invoice.patient if invoice else None
        sample = order = legacy = None
        if code and code.record_type == "diagnostic_sample":
            sample = self.db.get(DiagnosticSample, code.record_id)
            if not sample or not sample.is_active or sample.status == "rejected":
                raise AppException(409, "inactive_sample", "This sample has been rejected or replaced")
            patient = sample.patient
        if not patient and code and code.record_type == "patient":
            patient = self.db.get(Patient, code.record_id)
        if not patient:
            stmt = select(Patient).where(Patient.is_active.is_(True))
            if actor.branch_id:
                stmt = stmt.where(Patient.branch_id == actor.branch_id)
            keys = [func.lower(Patient.patient_number) == value.lower(), Patient.id.cast(String) == value]
            if all(ch.isdigit() or ch in " +-()" for ch in value) and _local_phone(value):
                keys.append(patient_phone_expr(Patient.phone) == _local_phone(value))
            matches = list(self.db.scalars(stmt.where(or_(*keys)).limit(2)))
            if len(matches) > 1:
                raise AppException(409, "sample_patient_ambiguous", "Several patients share this phone. Select a patient from the suggestions.")
            patient = matches[0] if matches else None
        if not patient:
            sample = self.db.scalar(select(DiagnosticSample).where(DiagnosticSample.sample_barcode == value, DiagnosticSample.is_active.is_(True)))
            if sample:
                patient = sample.patient
        if not patient:
            order = self.db.scalar(select(LabOrder).where(LabOrder.order_number == value.upper()))
            if order:
                patient = order.patient
        if not patient:
            legacy = self.db.scalar(select(OPDVisitOrder).where(OPDVisitOrder.id.cast(String) == value))
            if legacy and legacy.visit:
                patient = legacy.visit.patient
        if not patient or not patient.is_active:
            raise AppException(404, "sample_patient_not_found", "No patient, bill or order matched this lookup")
        if actor.branch_id and patient.branch_id and actor.branch_id != patient.branch_id:
            raise AppException(403, "forbidden", "Patient belongs to a different branch")
        if billing and not any((invoice, sample, order, legacy)):
            invoice = self.db.scalar(self._sample_invoices(actor).where(BillingInvoice.patient_id == patient.id)
                                     .order_by(BillingInvoice.created_at.desc(), BillingInvoice.id.desc()).limit(1))
        rows = self.list_sample_worklist(actor, patient_id=patient.id)
        result = _identity(patient)
        if invoice:
            tests = self._billed_tests(invoice)
            if label:
                ids = set((label.meta or {}).get("invoice_item_ids", []))
                tests = {k: v for k, v in tests.items() if str(k) in ids}
                if not ids or len(tests) != len(ids):
                    raise AppException(409, "sample_label_stale", "The billed tests changed. Review the invoice before reprinting.")
                result["scanned_label"] = label.code_value
            rows = self._invoice_rows(invoice, tests, rows)
            result.update(invoice_id=invoice.id, invoice_number=invoice.invoice_number, invoice_date=invoice.created_at,
                          payment_status=invoice.payment_status, tests=list(tests.values()))
        elif sample:
            rows = [row for row in rows if row["id"] == sample.id]
        elif order:
            rows = [row for row in rows if row["lab_order_id"] == order.id]
        elif legacy:
            rows = [row for row in rows if row["lab_order_item_id"] == legacy.id or row["lab_order_id"] == legacy.lab_order_id]
        return {**result, "items": rows}

    def sample_labels(self, payload: SampleLabelRequest, actor: User) -> list[dict]:
        """Issue stable label IDs for a bill without changing collection or payment status."""
        if not domain_allowed(self.db, "billing"):
            raise AppException(403, "billing_unavailable", "Invoice labels require billing access")
        invoice = self.db.scalar(self._sample_invoices(actor).where(
            BillingInvoice.id == payload.invoice_id, BillingInvoice.patient_id == payload.patient_id
        ).with_for_update())
        if not invoice:
            raise AppException(404, "sample_invoice_not_found", "Active invoice not found for this patient")
        tests = self._billed_tests(invoice)
        requested = [item for group in payload.groups for item in group]
        if (not all(payload.groups) or len(set(requested)) != len(requested)
                or not set(requested).issubset(tests)):
            raise AppException(422, "invalid_label_tests", "Select each active test from this invoice only once")
        if any(len({tests[item]["department"] for item in group}) != 1 for group in payload.groups):
            raise AppException(422, "mixed_label_departments", "Group tests from one department at a time")
        existing = self.db.scalars(select(ScanCode).where(
            ScanCode.record_type == "billing_invoice", ScanCode.record_id == invoice.id,
            ScanCode.purpose == "sample_collection_label", ScanCode.is_active.is_(True),
        ))
        by_group = {tuple((row.meta or {}).get("invoice_item_ids", [])): row for row in existing}
        labels = []
        for group in payload.groups:
            ids = tuple(sorted(str(item) for item in group))
            code = by_group.get(ids)
            if not code:
                code = ScanCode(branch_id=invoice.branch_id, code_type="code128", purpose="sample_collection_label",
                                record_type="billing_invoice", record_id=invoice.id, display_value=invoice.invoice_number,
                                code_value=f"V{randbelow(10**14):014d}", meta={"invoice_item_ids": list(ids)},
                                created_by=actor.id, updated_by=actor.id)
                self.db.add(code)
            labels.append({"barcode": code.code_value, "tests": [tests[item] for item in group]})
        self.db.flush()
        AuditService(self.db).log(actor.id, "sample.labels.prepare", "diagnostic_workflow", "billing_invoice",
                                  str(invoice.id), {"groups": [[str(i) for i in g] for g in payload.groups]}, {})
        self.db.commit()
        return labels

    def specimen_label(self, sample_id, actor: User) -> dict:
        """A short, stable alias keeps older 27-character sample IDs readable on 203 dpi rolls."""
        stmt = select(DiagnosticSample).where(DiagnosticSample.id == sample_id, DiagnosticSample.is_active.is_(True),
                                               DiagnosticSample.status != "rejected")
        if actor.branch_id:
            stmt = stmt.where(DiagnosticSample.branch_id == actor.branch_id)
        sample = self.db.scalar(stmt.with_for_update())
        if not sample:
            raise AppException(404, "inactive_sample", "Active sample not found for this branch")
        item = (self.db.get(LabOrderItem, sample.lab_order_item_id) if sample.lab_order_item_id
                else self.db.get(OPDVisitOrder, sample.legacy_order_id))
        if not item or item.status == "cancelled":
            raise AppException(409, "inactive_order", "The sample order is no longer active")
        name = item.test_name if sample.lab_order_item_id else item.item_name
        code = self.db.scalar(select(ScanCode).where(
            ScanCode.record_type == "diagnostic_sample", ScanCode.record_id == sample.id,
            ScanCode.purpose == "sample_reprint", ScanCode.is_active.is_(True)))
        if not code:
            code = ScanCode(branch_id=sample.branch_id, code_type="code128", purpose="sample_reprint",
                            record_type="diagnostic_sample", record_id=sample.id, display_value=sample.sample_barcode,
                            code_value=f"S{randbelow(10**14):014d}", created_by=actor.id, updated_by=actor.id)
            self.db.add(code)
        result = {"barcode": code.code_value, "tests": [
            {"id": item.id, "name": name, "code": None, "department": "laboratory"}]}
        self.db.commit()
        return result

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

from app.modules.billing.idempotency import financial_command
from datetime import UTC, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, NAMESPACE_DNS, uuid4, uuid5

import re

from sqlalchemy import func, literal, or_, select, text
from sqlalchemy.orm import Session

from app.utils.bdt import MOBILE_BANKING_PROVIDERS

from app.core.exceptions import AppException
from app.modules.ipd.billing_rules import billable_order
from app.modules.billing.operations import classification, record_event
from app.modules.billing.prescription_draft import prescription_draft
from app.modules.billing.return_fulfilment import cancellation_plan, cancel_unused
from app.models.billing import BillingInvoice, BillingInvoiceItem, BillingItemConfig, BillingPayment, ReferredDoctor
from app.models.billing import BillingRefund, BillingSetting
from app.models.billing_links import BillingItemLink
from app.models.encounter import IPDAdmission, IPDBed, IPDOrder, OPDVisit, OPDVisitOrder
from app.models.laboratory import LabOrder, LabOrderItem
from app.models.radiology import RadiologyOrder
from app.models.patient import Patient
from app.models.partner_program import PatientPartnerEnrollment, PartnerProgram
from app.models.pharmacy import PharmacyDispense, PharmacyInvestigationSetting, PharmacyMedicine
from app.models.inventory import InventoryItem
from app.models.catering import CateringMealPlan
from app.models.user import User
from app.models.doctor_room import DoctorRoom
from app.modules.audit.service import AuditService
from app.modules.billing.repository import BillingRepository
from app.modules.billing_links.repository import BillingLinksRepository
from app.modules.ipd.repository import IPDRepository
from app.modules.opd.repository import OPDRepository
from app.modules.patients.repository import PatientsRepository
from app.modules.users.repository import UsersRepository
from app.schemas.billing import (
    BillingDraftItemRead,
    BillingDraftRead,
    PrescriptionPatientChoices,
    BillingInvoiceCreate,
    BillingInvoiceFilterParams,
    BillingInvoicePreview,
    BillingInvoicePreviewRequest,
    BillingPaymentCreate,
    BillingRefundCreate,
    BillingReturnCreate,
    BillingInvoiceVoidRequest,
    BillingSettingsRead,
    BillingSettingsUpdate,
    BillingServiceControlsUpdate,
    BillingInvoiceStickerRead,
    BillingReferralSummaryRead,
    BillingSummaryRead,
    ReferredDoctorCreate,
    BillingServiceCreate,
)
from app.utils.enums import AuditAction

TWOPLACES = Decimal("0.01")
BILLING_ITEM_PERMISSION_LABELS = {
    "billing.item.service": "general billing services",
    "billing.item.medicine": "medicine billing items",
    "billing.item.investigation": "investigation billing items",
}


class BillingServiceManager:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = BillingRepository(db)
        self.billing_links_repository = BillingLinksRepository(db)
        self.opd_repository = OPDRepository(db)
        self.ipd_repository = IPDRepository(db)
        self.patients_repository = PatientsRepository(db)
        self.users_repository = UsersRepository(db)

    def list_services(self, actor: User) -> list[dict]:
        self._sync_services_from_modules(actor)
        # Catalog identifiers returned to another HTTP request must be durable.
        self.db.commit()
        configs = self.repository.list_item_configs(actor.branch_id)
        return [
            {
                "id": item.id,
                "branch_id": item.branch_id,
                "service_code": item.service_code,
                "name": item.service_name,
                "description": item.billing_instruction,
                "unit_price": item.unit_price,
                "urgent_price": item.urgent_price,
                "stat_price": item.stat_price,
                "normal_hours": item.normal_hours,
                "urgent_hours": item.urgent_hours,
                "stat_hours": item.stat_hours,
                "doctor_share_percentage": item.doctor_share_percentage,
                "max_discount_percentage": item.max_discount_percentage,
                "max_discount_amount": item.max_discount_amount,
                "discount_allowed": item.discount_allowed,
                "room_number": item.room_number,
                "source_module": item.source_module,
                "source_entity_id": item.source_entity_id,
                "billing_instruction": item.billing_instruction,
                "billing_type_id": item.billing_type_id,
                "is_active": item.is_active,
            }
            for item in configs
        ]

    def create_service(self, payload: BillingServiceCreate, actor: User, context: dict[str, str | None]) -> dict:
        if actor.branch_id and payload.branch_id and payload.branch_id!=actor.branch_id:
            raise AppException(403,"billing_branch_scope","Choose this user’s billing branch")
        existing = next((item for item in self.repository.list_item_configs(actor.branch_id) if item.service_code == payload.service_code), None)
        if existing:
            raise AppException(409, "billing_service_exists", "Billing service code already exists")

        config = BillingItemConfig(
            branch_id=payload.branch_id or actor.branch_id,
            source_module="custom",
            source_entity_id=uuid4(),
            service_code=payload.service_code,
            service_name=payload.name,
            unit_price=self._money(payload.unit_price),
            doctor_share_percentage=self._money(payload.doctor_share_percentage),
            billing_instruction=payload.description,
            billing_type_id=classification(self.db,payload.billing_type_id,actor).id if payload.billing_type_id else None,
            max_discount_percentage=payload.max_discount_percentage,
            max_discount_amount=payload.max_discount_amount,
            discount_allowed=payload.discount_allowed,
            room_number=payload.room_number,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_item_config(config)
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_SERVICE_CREATE,
            module="billing",
            entity_type="billing_service",
            entity_id=str(config.id),
            detail={"service_code": config.service_code, "name": config.service_name},
            context=context,
        )
        self.db.commit()
        self.db.refresh(config)
        return {
            "id": config.id,
            "branch_id": config.branch_id,
            "service_code": config.service_code,
            "name": config.service_name,
            "description": config.billing_instruction,
            "unit_price": config.unit_price,
            "doctor_share_percentage": config.doctor_share_percentage,
            "max_discount_percentage": config.max_discount_percentage,
            "max_discount_amount": config.max_discount_amount,
            "discount_allowed": config.discount_allowed,
            "room_number": config.room_number,
            "source_module": config.source_module,
            "source_entity_id": config.source_entity_id,
            "billing_instruction": config.billing_instruction,
            "billing_type_id": config.billing_type_id,
            "is_active": config.is_active,
        }

    def update_service_controls(self, service_id: UUID, payload: BillingServiceControlsUpdate, actor: User, context: dict[str, str | None]) -> dict:
        config = self.repository.get_item_config(service_id, actor.branch_id)
        if not config:
            raise AppException(404, "billing_service_not_found", "Billing item config not found")
        config.billing_type_id = classification(self.db,payload.billing_type_id,actor).id if payload.billing_type_id else None
        config.max_discount_percentage = self._money(payload.max_discount_percentage) if payload.max_discount_percentage is not None else None
        config.max_discount_amount = self._money(payload.max_discount_amount) if payload.max_discount_amount is not None else None
        if payload.discount_allowed is not None:
            config.discount_allowed = payload.discount_allowed
        config.doctor_share_percentage = self._money(payload.doctor_share_percentage)
        config.room_number = payload.room_number.strip() if payload.room_number else None
        if payload.is_active is not None:
            config.is_active = payload.is_active
        config.updated_by = actor.id
        self.db.flush()
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_SETTINGS_UPDATE,
            module="billing",
            entity_type="billing_service",
            entity_id=str(config.id),
            detail={
                "service_code": config.service_code,
                "max_discount_percentage": str(config.max_discount_percentage) if config.max_discount_percentage is not None else None,
                "max_discount_amount": str(config.max_discount_amount) if config.max_discount_amount is not None else None,
                "discount_allowed": config.discount_allowed,
                "doctor_share_percentage": str(config.doctor_share_percentage),
                "room_number": config.room_number,
            },
            context=context,
        )
        self.db.commit()
        self.db.refresh(config)
        return {
            "id": config.id,
            "branch_id": config.branch_id,
            "service_code": config.service_code,
            "name": config.service_name,
            "description": config.billing_instruction,
            "unit_price": config.unit_price,
            "doctor_share_percentage": config.doctor_share_percentage,
            "max_discount_percentage": config.max_discount_percentage,
            "max_discount_amount": config.max_discount_amount,
            "discount_allowed": config.discount_allowed,
            "room_number": config.room_number,
            "source_module": config.source_module,
            "source_entity_id": config.source_entity_id,
            "billing_instruction": config.billing_instruction,
            "billing_type_id": config.billing_type_id,
            "is_active": config.is_active,
        }

    def list_doctors(self, actor: User, *, q: str | None = None, referrer_id: UUID | None = None) -> list[ReferredDoctor]:
        return self.repository.list_doctors(actor.branch_id, q=q, referrer_id=referrer_id)

    def create_doctor(self, payload: ReferredDoctorCreate, actor: User, context: dict[str, str | None]) -> ReferredDoctor:
        if actor.branch_id and payload.branch_id and payload.branch_id != actor.branch_id:
            raise AppException(403, 'billing_referrer_branch', 'Referrer belongs to another branch')
        if self.repository.find_doctor_by_code(payload.doctor_code, actor.branch_id):
            raise AppException(409, "referred_doctor_exists", "Referred doctor code already exists")

        doctor = ReferredDoctor(
            **payload.model_dump(exclude={"branch_id"}),
            branch_id=payload.branch_id or actor.branch_id,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_doctor(doctor)
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_DOCTOR_CREATE,
            module="billing",
            entity_type="referred_doctor",
            entity_id=str(doctor.id),
            detail={"doctor_code": doctor.doctor_code, "full_name": doctor.full_name},
            context=context,
        )
        self.db.commit()
        self.db.refresh(doctor)
        return doctor

    def list_invoices(self, actor: User, filters: BillingInvoiceFilterParams | None = None) -> list[BillingInvoice]:
        return self.repository.list_invoices(actor.branch_id, filters)

    def get_settings(self, actor: User) -> BillingSettingsRead:
        settings = self._get_or_create_settings(actor)
        return BillingSettingsRead.model_validate(settings, from_attributes=True)

    def update_settings(self, payload: BillingSettingsUpdate, actor: User, context: dict[str, str | None]) -> BillingSettingsRead:
        settings = self._get_or_create_settings(actor)
        settings.max_item_discount_percentage = self._money(payload.max_item_discount_percentage)
        settings.max_item_discount_amount = self._money(payload.max_item_discount_amount) if payload.max_item_discount_amount is not None else None
        settings.max_invoice_discount_percentage = self._money(payload.max_invoice_discount_percentage)
        settings.max_invoice_discount_amount = self._money(payload.max_invoice_discount_amount) if payload.max_invoice_discount_amount is not None else None
        settings.default_referral_percentage = self._money(payload.default_referral_percentage)
        settings.updated_by = actor.id
        self.db.flush()
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_SETTINGS_UPDATE,
            module="billing",
            entity_type="billing_settings",
            entity_id=str(settings.id),
            detail={
                "max_item_discount_percentage": str(settings.max_item_discount_percentage),
                "max_item_discount_amount": str(settings.max_item_discount_amount) if settings.max_item_discount_amount is not None else None,
                "max_invoice_discount_percentage": str(settings.max_invoice_discount_percentage),
                "max_invoice_discount_amount": str(settings.max_invoice_discount_amount) if settings.max_invoice_discount_amount is not None else None,
                "default_referral_percentage": str(settings.default_referral_percentage),
            },
            context=context,
        )
        self.db.commit()
        return BillingSettingsRead.model_validate(settings, from_attributes=True)

    def get_invoice(self, invoice_id: UUID, actor: User) -> BillingInvoice:
        invoice = self.repository.get_invoice(invoice_id)
        if not invoice:
            raise AppException(404, "billing_invoice_not_found", "Billing invoice not found")
        if actor.branch_id and invoice.branch_id and actor.branch_id != invoice.branch_id:
            raise AppException(403, "forbidden", "Billing invoice belongs to a different branch")
        return invoice

    def get_invoice_stickers(self, invoice_id: UUID, actor: User) -> list[BillingInvoiceStickerRead]:
        invoice = self.get_invoice(invoice_id, actor)
        patient_name = f"{invoice.patient.first_name} {invoice.patient.last_name}".strip()
        stickers: list[BillingInvoiceStickerRead] = []
        for index, item in enumerate(invoice.items, start=1):
            module = self._normalize_module(item.source_module)
            source_reference = None
            if item.source_opd_visit_order_id:
                order = self.db.get(OPDVisitOrder, item.source_opd_visit_order_id)
                if order:
                    source_reference = str(order.id)
                    if order.lab_order_id:
                        lab_order = self.db.get(LabOrder, order.lab_order_id)
                        source_reference = lab_order.order_number if lab_order else source_reference
                    elif order.radiology_order_id:
                        radiology_order = self.db.get(RadiologyOrder, order.radiology_order_id)
                        source_reference = radiology_order.order_number if radiology_order else source_reference
            token = (
                str(item.source_opd_visit_order_id).replace("-", "").upper()[:10]
                if item.source_opd_visit_order_id
                else f"{invoice.invoice_number}-{index}"
            )
            barcode_value = "|".join(
                [
                    invoice.invoice_number,
                    invoice.patient.patient_number,
                    module or "billing",
                    token,
                ]
            )
            stickers.append(
                BillingInvoiceStickerRead(
                    invoice_id=invoice.id,
                    invoice_number=invoice.invoice_number,
                    invoice_item_id=item.id,
                    patient_id=invoice.patient_id,
                    patient_number=invoice.patient.patient_number,
                    patient_name=patient_name,
                    item_name=item.service_name,
                    source_module=module or "billing",
                    source_reference=source_reference,
                    quantity=item.quantity,
                    room_number=item.room_number,
                    token=token,
                    barcode_value=barcode_value,
                    created_at=item.created_at,
                )
            )
        return stickers

    def get_summary(self, actor: User, filters: BillingInvoiceFilterParams | None = None) -> BillingSummaryRead:
        posted_invoice_count, void_invoice_count, gross_amount, discount_amount, net_amount, referred_doctor_amount = self.repository.get_summary(actor.branch_id, filters)
        return BillingSummaryRead(
            posted_invoice_count=posted_invoice_count or 0,
            void_invoice_count=void_invoice_count or 0,
            gross_amount=self._money(gross_amount),
            discount_amount=self._money(discount_amount),
            net_amount=self._money(net_amount),
            referred_doctor_amount=self._money(referred_doctor_amount),
        )

    def get_referral_summary(self, actor: User, filters: BillingInvoiceFilterParams | None = None, **options) -> list[BillingReferralSummaryRead]:
        rows = self.repository.get_referral_summary(actor.branch_id, filters, **options)
        return [
            BillingReferralSummaryRead(
                internal_referral_user_id=row[0],
                referred_doctor_name=row[1] or "Unassigned",
                invoice_count=row[2] or 0,
                net_amount=self._money(row[3]),
                referred_doctor_amount=self._money(row[4]),
            )
            for row in rows
        ]

    def preview_invoice(self, payload: BillingInvoicePreviewRequest, actor: User) -> BillingInvoicePreview:
        carried = self._carried_lines(payload.items, actor)
        from types import SimpleNamespace
        from app.modules.billing.policies import FinancialPolicies, enforce_discount, enforce_catalog_discount, allocate
        from app.schemas.billing_policy import FinancialRules
        items = self._apply_policy_defaults(self._resolve_invoice_items(payload.items, actor), actor, payload)
        result = self._build_preview(payload.discount_percentage, items, actor.branch_id, carried, payload.discount_amount)
        configs = {c.id: c for c in self.repository.list_item_configs_by_ids([item.billing_service_id for item in items], actor.branch_id)}
        settings = self._get_settings_by_branch(actor.branch_id)
        kind = classification(self.db, payload.billing_type_id, actor)
        context = SimpleNamespace(branch_id=actor.branch_id, source_opd_visit_id=payload.source_opd_visit_id, internal_referral_user_id=payload.internal_referral_user_id, referred_doctor_id=payload.referred_doctor_id, billing_department=kind.department if kind else None)
        lines = []
        for index, item in enumerate(items):
            config = configs[item.billing_service_id]
            price = carried[index]["prior"].unit_price if index in carried else self._line_price(item, config)
            discount, _ = self._discount_of(price * item.quantity, item.discount_percentage, item.discount_amount)
            lines.append(SimpleNamespace(unit_price=price, quantity=item.quantity, discount_amount=discount,
                line_total=carried[index]['net'] if index in carried else self._money(price * item.quantity - discount),
                max_discount_percentage=config.max_discount_percentage if config.max_discount_percentage is not None else settings.max_item_discount_percentage,
                max_discount_amount=config.max_discount_amount if config.max_discount_amount is not None else settings.max_item_discount_amount))
        shares = allocate(result.invoice_discount_amount, {
            i: line.line_total if configs[items[i].billing_service_id].discount_allowed else Decimal(0)
            for i, line in enumerate(lines)
        })
        approved = 'billing.service.manage' in self._effective_permission_codes(actor)
        for index, (item, line) in enumerate(zip(items, lines)):
            if index in carried:
                continue
            enforce_catalog_discount(line, shares[index])
            policy = FinancialPolicies(self.db).resolve(actor, configs[item.billing_service_id], context)
            if policy:
                enforce_discount(line, shares[index], FinancialRules.model_validate(policy['rules']), actor, approved)
        return result

    def build_opd_visit_draft(self, visit_id: UUID, actor: User) -> BillingDraftRead:
        from app.modules.licensing.service import LicenseService
        LicenseService(self.db).assert_module('M08')
        self.list_services(actor)
        visit = self.opd_repository.get_visit(visit_id)
        if not visit:
            raise AppException(404, "opd_visit_not_found", "OPD visit not found")
        self._ensure_branch_scope(visit, actor)

        items: list[BillingDraftItemRead] = []
        consultation_invoice = self.repository.get_invoice_by_source(source_opd_visit_id=visit.id, billing_stage="opd")
        if not consultation_invoice:
            consultation_service = self._consultation_service_for_visit(visit, actor)
            items.append(
                BillingDraftItemRead(
                    source_label=f"Consultation · {visit.consulting_doctor_name}",
                    source_module="opd_visit",
                    billing_service_id=consultation_service.id if consultation_service else None,
                    billing_service_name=consultation_service.service_name if consultation_service else None,
                    quantity=Decimal("1"),
                    warning=None if consultation_service else "Consultation service could not be matched automatically.",
                )
            )
        for order in visit.orders:
            if not order.is_active or order.order_type not in {"prescription", "investigation", "procedure"}:
                continue
            if self.repository.has_item_for_opd_order(order.id):
                continue
            if order.order_type == "prescription":
                medicine = self._match_medicine(order.item_name, actor)
                items.append(
                    BillingDraftItemRead(
                        source_label=f"Medicine · {order.item_name}",
                        source_module="pharmacy",
                        source_item_type="medicine" if medicine else None,
                        source_item_id=medicine.id if medicine else None,
                        billing_service_id=None,
                        billing_service_name=medicine.name if medicine else None,
                        quantity=order.quantity,
                        source_opd_visit_order_id=order.id,
                        warning=None if medicine else f"No pharmacy medicine matched {order.item_name}.",
                    )
                )
                continue
            service = self._match_billing_service(
                branch_id=actor.branch_id,
                keywords=[order.item_name, order.order_type, order.service_area or "", visit.department_name],
            )
            items.append(
                BillingDraftItemRead(
                    source_label=f"{order.order_type.title()} · {order.item_name}",
                    source_module=order.service_area if order.order_type == "investigation" and order.service_area else f"opd_{order.order_type}",
                    billing_service_id=service.id if service else None,
                    billing_service_name=service.service_name if service else None,
                    quantity=order.quantity,
                    source_opd_visit_order_id=order.id,
                    warning=None if service else f"No billing service matched {order.item_name}.",
                )
            )
        if not items:
            raise AppException(409, "billing_draft_empty", "No unbilled OPD services remain for this visit")
        draft_stage = "opd_orders" if consultation_invoice and any(item.source_opd_visit_order_id for item in items) else "opd"
        message = "Draft prepared from OPD visit, consultation, and billable orders."
        if not any(item.billing_service_id for item in items):
            message = "Draft prepared, but each line still needs a billing service selection."
        return BillingDraftRead(
            patient_id=visit.patient_id,
            patient_name=f"{visit.patient.first_name} {visit.patient.last_name}",
            source_module="opd",
            billing_stage=draft_stage,
            source_opd_visit_id=visit.id,
            internal_referral_user_id=visit.consulting_doctor_user_id,
            note=self._build_opd_note(visit),
            message=message,
            source_reference=visit.visit_number,
            doctor_name=visit.consulting_doctor_name,
            visit_date=visit.visit_date,
            items=items,
        )

    def build_opd_prescription_draft(self, code: str, actor: User) -> BillingDraftRead | PrescriptionPatientChoices:
        from app.modules.licensing.service import LicenseService
        LicenseService(self.db).assert_module('M08')
        return prescription_draft(self.db, code, actor)

    def build_ipd_admission_draft(self, admission_id: UUID, actor: User, *, stage: str) -> BillingDraftRead:
        from app.modules.licensing.service import LicenseService
        LicenseService(self.db).assert_module('M29')
        self.list_services(actor)
        admission = self.ipd_repository.get_admission(admission_id)
        if not admission:
            raise AppException(404, "ipd_admission_not_found", "IPD admission not found")
        self._ensure_branch_scope(admission, actor)
        if stage not in {"interim", "final"}:
            raise AppException(400, "invalid_billing_stage", "IPD billing stage must be interim or final")
        normalized_stage = "ipd_final" if stage == "final" else "ipd_interim"
        existing = self.repository.get_invoice_by_source(source_ipd_admission_id=admission.id, billing_stage=normalized_stage)
        if existing and stage == "final":
            raise AppException(409, "billing_draft_already_posted", f"{normalized_stage.replace('_', ' ').title()} bill already exists for {admission.admission_number}")

        invoices = self.repository.list_invoices_for_ipd_admission(admission.id)
        total_billable_days = self._calculate_ipd_billable_days(admission, final=stage == "final")
        previously_billed_days = sum(
            Decimal(item.quantity or 0)
            for invoice in invoices
            for item in invoice.items
            if item.source_module == "ipd_bed_charge" or (item.source_module == "ipd" and "bed charge" in (item.source_label or "").lower())
        )
        billable_days = max(Decimal(total_billable_days) - previously_billed_days, Decimal("0"))
        service = self._match_billing_service(
            branch_id=actor.branch_id,
            keywords=[admission.ward_name, "ipd", "bed", stage, "admission"],
            exact_amount=Decimal(admission.daily_charge or Decimal("0")),
        )
        warning = None if service else f"No IPD billing service matched {admission.ward_name} / {stage}."
        items: list[BillingDraftItemRead] = []
        if stage == "final":
            for prior_invoice in invoices:
                if prior_invoice.billing_stage != "ipd_interim":
                    continue
                returned_quantities = self._returned_quantities(prior_invoice)
                for prior_item in prior_invoice.items:
                    carried_quantity = Decimal(prior_item.quantity) - returned_quantities.get(str(prior_item.id), Decimal("0"))
                    if carried_quantity <= 0:
                        continue  # returned and credited on the interim bill; it must not be billed again
                    prior_config = self.repository.find_item_config_by_source(
                        self._normalize_module(prior_item.source_module or "billing"),
                        prior_item.source_entity_id,
                        actor.branch_id,
                    ) if prior_item.source_entity_id else None
                    if not prior_config:
                        prior_config = self._match_billing_service(
                            branch_id=actor.branch_id,
                            keywords=[prior_item.service_name, prior_item.source_label or "", prior_item.source_module or ""],
                            exact_amount=Decimal(prior_item.unit_price or 0),
                        )
                    source_link = next((link for link in prior_item.item_links if link.source_entity_type in {"ipd_order", "ipd_bed_charge"}), None)
                    items.append(
                        BillingDraftItemRead(
                            source_label=f"Interim carry-forward · {prior_item.source_label or prior_item.service_name}",
                            source_module=prior_item.source_module or "ipd",
                            billing_service_id=prior_config.id if prior_config else None,
                            billing_service_name=prior_config.service_name if prior_config else prior_item.service_name,
                            quantity=carried_quantity,
                            carry_forward_item_id=prior_item.id,
                            discount_percentage=Decimal("0"),
                            source_record_type=source_link.source_entity_type if source_link else None,
                            source_record_id=source_link.source_entity_id if source_link else None,
                            bed_charge_date=prior_item.bed_charge_date,
                            warning=None if prior_config else f"Select a billing service for prior item {prior_item.service_name}.",
                        )
                    )
        from app.modules.ipd.bed_charges import unbilled_charges,tariff
        pending_days=unbilled_charges(self.db,admission)
        billable_days=Decimal(len(pending_days))
        for day in pending_days:
            config=tariff(self.db,admission,day,actor)
            items.append(BillingDraftItemRead(source_label=f"Bed Charge · {day['date']} · {day['ward_name']} / {day['bed_number']}",source_module='ipd_bed_charge',billing_service_id=config.id,billing_service_name=config.service_name,quantity=1,bed_charge_date=day['date'],source_record_type='ipd_bed_charge',source_record_id=admission.id,warning='Legacy rate estimate: earlier bed rates were not recorded.' if day['estimated'] else None))
        self.db.commit()
        active_orders = [order for order in admission.orders if billable_order(self.db,order)]
        for order in active_orders:
            order_service = self._match_billing_service(
                branch_id=actor.branch_id,
                keywords=[order.item_name, order.order_type, order.service_area or "", "ipd"],
            )
            items.append(
                BillingDraftItemRead(
                    source_label=f"IPD {order.order_type.title()} · {order.item_name}",
                    source_module="ipd_order",
                    billing_service_id=order_service.id if order_service else None,
                    billing_service_name=order_service.service_name if order_service else None,
                    quantity=order.quantity,
                    source_record_type="ipd_order",
                    source_record_id=order.id,
                    warning=None if order_service else f"Select a billing service for {order.item_name}.",
                )
            )
        if not items:
            raise AppException(409, "billing_draft_empty", "No unbilled IPD bed-days or orders remain for this admission")
        return BillingDraftRead(
            patient_id=admission.patient_id,
            patient_name=f"{admission.patient.first_name} {admission.patient.last_name}",
            source_module="ipd",
            billing_stage=normalized_stage,
            source_ipd_admission_id=admission.id,
            internal_referral_user_id=admission.attending_doctor_user_id,
            note=self._build_ipd_note(admission, stage=stage, billable_days=billable_days),
            message=(
                f"Final reconciliation loaded {len(invoices)} interim bill(s), all prior items and payments, plus {billable_days} new bed-day(s). Post once to consolidate the admission ledger."
                if stage == "final"
                else f"Interim billing draft prepared for {billable_days} new bed-day(s); {previously_billed_days} bed-day(s) were already billed."
            ),
            prior_invoice_count=len(invoices) if stage == "final" else 0,
            prior_billed_amount=sum((Decimal(invoice.total_amount or 0) for invoice in invoices), Decimal("0")) if stage == "final" else Decimal("0"),
            prior_paid_amount=sum((Decimal(invoice.paid_amount or 0) for invoice in invoices), Decimal("0")) if stage == "final" else Decimal("0"),
            prior_due_amount=sum((Decimal(invoice.due_amount or 0) for invoice in invoices), Decimal("0")) if stage == "final" else Decimal("0"),
            items=items,
        )

    def create_invoice(self, payload: BillingInvoiceCreate, actor: User, context: dict[str, str | None], *, commit: bool = True) -> BillingInvoice:
        from app.modules.support_posting.service import lock_branch
        lock_branch(self.db,actor)
        from app.modules.billing.split_payments import lock_request, fingerprint
        lock_request(self.db,payload.request_id)
        request_digest=fingerprint(payload)
        payload=payload.model_copy(deep=True)
        if payload.request_id:
            previous=self.db.scalar(select(BillingInvoice).where(BillingInvoice.request_id==payload.request_id))
            if previous:
                self._ensure_branch_scope(previous,actor)
                if previous.request_hash!=request_digest: raise AppException(409,"invoice_retry_changed","This request already posted an invoice with different details")
                return self.get_invoice(previous.id,actor)
        patient = self._get_patient(payload.patient_id, actor)
        referrer = self._directory_referrer(payload.referred_doctor_id, actor) if payload.referred_doctor_id else None
        # Only the first referral participates in the existing financial rules.
        referrals = []
        seen = {payload.referred_doctor_id, payload.internal_referral_user_id}
        for entry in sorted(payload.additional_referrals, key=lambda row: row.position):
            if entry.id in seen or any(row["position"] == entry.position for row in referrals):
                raise AppException(422, "duplicate_referral", "Choose a different doctor for each referral.")
            doctor = (self._directory_referrer(entry.id, actor) if entry.source == "directory"
                      else self._get_internal_referral_user(entry.id, actor))
            referrals.append({**entry.model_dump(mode="json"), "name": doctor.full_name})
            seen.add(entry.id)
        policy_date = datetime.now(UTC).date()
        if payload.source_opd_visit_id and payload.billing_stage == "opd" and not payload.discount_percentage and not payload.discount_amount:
            enrollment, program = self.db.execute(
                select(PatientPartnerEnrollment, PartnerProgram)
                .join(PartnerProgram, PartnerProgram.id == PatientPartnerEnrollment.partner_program_id)
                .where(
                    PatientPartnerEnrollment.patient_id == patient.id,
                    PatientPartnerEnrollment.status == "verified",
                    PartnerProgram.is_active.is_(True),
                    or_(PartnerProgram.valid_from.is_(None), PartnerProgram.valid_from <= policy_date),
                    or_(PartnerProgram.valid_until.is_(None), PartnerProgram.valid_until >= policy_date),
                    PartnerProgram.service_scope.contains(["opd_consultation"]),
                ).order_by(PatientPartnerEnrollment.verified_at.desc().nullslast())
            ).first() or (None, None)
            if program and all(self._service_allows_discount(item.billing_service_id, actor) for item in payload.items):
                payload.discount_percentage = program.discount_value if program.discount_type == "percentage" else Decimal("0")
                payload.discount_amount = program.discount_value if program.discount_type == "fixed" else None
                payload.discount_reason = f"Partner program: {program.title}"
        if (payload.discount_percentage>0 or (payload.discount_amount or 0)>0 or any(item.discount_percentage>0 or (item.discount_amount or 0)>0 for item in payload.items)) and len((payload.discount_reason or '').strip())<3:
            raise AppException(422,"billing_discount_reason_required","Enter the discount reason or approval reference (at least 3 characters)")
        if actor.branch_id and payload.branch_id and payload.branch_id!=actor.branch_id:
            raise AppException(403,"billing_branch_scope","Choose this user’s billing branch")
        for line in payload.items:
            if line.source_record_type in {'lab_order','radiology_order'}:
                from app.core.licensing import domain_allowed
                if not domain_allowed(self.db, 'laboratory' if line.source_record_type == 'lab_order' else 'radiology'):
                    raise AppException(403,'module_not_licensed','The diagnostic department is not licensed')
                model = LabOrder if line.source_record_type == 'lab_order' else RadiologyOrder
                target = self.db.get(model,line.source_record_id)
                if not target or target.patient_id != patient.id or (actor.branch_id and target.branch_id != actor.branch_id):
                    raise AppException(403,'diagnostic_billing_scope','The diagnostic order must belong to this patient and branch')
                existing = self.db.scalar(select(BillingInvoice.id).join(BillingInvoiceItem,BillingInvoiceItem.invoice_id==BillingInvoice.id)
                    .join(BillingItemLink,BillingItemLink.invoice_item_id==BillingInvoiceItem.id)
                    .where(BillingItemLink.source_entity_type==line.source_record_type,BillingItemLink.source_entity_id==target.id,BillingInvoice.status.not_in(['void','consolidated'])))
                if existing: raise AppException(409,'diagnostic_already_billed','This diagnostic order already has an active invoice')
        order_ids=[line.source_opd_visit_order_id for line in payload.items if line.source_opd_visit_order_id]
        if len(order_ids)!=len(set(order_ids)):
            raise AppException(422,"billing_order_duplicate","An order can appear only once on an invoice")
        invoice_type = classification(self.db,payload.billing_type_id,actor)
        if payload.source_opd_visit_id:
            source_visit = self.db.scalar(select(OPDVisit).where(OPDVisit.id == payload.source_opd_visit_id).with_for_update(of=OPDVisit))
            if not source_visit or source_visit.patient_id != patient.id:
                raise AppException(422, "billing_visit_patient_mismatch", "The OPD visit must belong to the billed patient")
            self._ensure_branch_scope(source_visit, actor)
            if source_visit.billing_serial_required and payload.billing_stage == "opd":
                expected = self._consultation_service_for_visit(source_visit, actor)
                if not expected or len(payload.items) != 1 or payload.items[0].billing_service_id != expected.id or payload.items[0].quantity != 1:
                    raise AppException(422, "appointment_consultation_required", "Use the appointment's consultation service once; bill other services separately")

        if payload.source_ipd_admission_id:
            admission = self.db.scalar(select(IPDAdmission).where(IPDAdmission.id==payload.source_ipd_admission_id).with_for_update())
            if not admission or admission.patient_id != patient.id:
                raise AppException(422, "billing_admission_patient_mismatch", "The admission must belong to the billed patient")
            self._ensure_branch_scope(admission,actor)
        for line in payload.items:
            if line.source_opd_visit_order_id:
                order=self.db.get(OPDVisitOrder,line.source_opd_visit_order_id)
                if not order or order.visit.patient_id!=patient.id:
                    raise AppException(422,"billing_order_patient_mismatch","The order must belong to the billed patient")
                if payload.source_opd_visit_id and order.visit_id != payload.source_opd_visit_id:
                    raise AppException(422, "billing_order_visit_mismatch", "The order must belong to the selected visit.")
                if payload.billing_stage == "opd_orders" and (
                    not order.is_active or order.status == "cancelled"
                    or (order.prescription_detail or {}).get("_withdrawn_from_rx")
                    or not order.visit.is_active or order.visit.status == "cancelled"
                    or order.visit.prescription_status in {"amended", "voided"}
                ):
                    raise AppException(409, "billing_order_changed", "The prescription changed. Reload it before billing.")
            if line.source_record_type=="ipd_order" and line.source_record_id:
                order=self.db.get(IPDOrder,line.source_record_id)
                if not order or order.admission_id!=payload.source_ipd_admission_id:
                    raise AppException(422,"billing_order_admission_mismatch","The inpatient order must belong to the billed admission")
        internal_referral_user = self._get_internal_referral_user(payload.internal_referral_user_id, actor) if payload.internal_referral_user_id else None
        duplicate_billed_order = next((item.source_opd_visit_order_id for item in payload.items if item.source_opd_visit_order_id and self.repository.has_item_for_opd_order(item.source_opd_visit_order_id)), None)
        if duplicate_billed_order:
            raise AppException(409, "billing_order_duplicate", "One or more OPD orders have already been billed")
        if payload.source_opd_visit_id and payload.billing_stage != "opd_orders" and self.repository.get_invoice_by_source(source_opd_visit_id=payload.source_opd_visit_id, billing_stage=payload.billing_stage):
            raise AppException(409, "billing_invoice_duplicate_source", "Billing invoice already exists for this OPD visit and stage")
        if payload.source_ipd_admission_id and payload.billing_stage == "ipd_final" and self.repository.get_invoice_by_source(source_ipd_admission_id=payload.source_ipd_admission_id, billing_stage=payload.billing_stage):
            raise AppException(409, "billing_invoice_duplicate_source", "Billing invoice already exists for this IPD admission and stage")
        bed_lines=[line for line in payload.items if line.source_record_type=='ipd_bed_charge' and not line.carry_forward_item_id]
        if bed_lines:
            from app.modules.ipd.bed_charges import unbilled_charges,tariff
            if not payload.source_ipd_admission_id:
                raise AppException(422,'ipd_bed_charge_admission','Select the inpatient admission for bed charges')
            expected={day['date']:day for day in unbilled_charges(self.db,admission)}
            seen=set()
            for line in bed_lines:
                day=expected.get(line.bed_charge_date)
                if not day or line.bed_charge_date in seen or line.quantity!=1 or line.source_record_id!=admission.id:
                    raise AppException(409,'ipd_bed_charge_stale','Bed charges changed or were already billed. Reload the admission draft')
                config=tariff(self.db,admission,day,actor)
                if line.billing_service_id!=config.id:
                    raise AppException(422,'ipd_bed_charge_rate','Use the recorded daily bed rate from the admission draft')
                seen.add(line.bed_charge_date)
        prior_ipd_invoices = self.repository.list_invoices_for_ipd_admission(payload.source_ipd_admission_id) if payload.source_ipd_admission_id and payload.billing_stage == "ipd_final" else []
        carried = self._carried_lines(payload.items, actor, payload.source_ipd_admission_id)
        if payload.billing_stage == "ipd_final":
            self._ensure_complete_carry_forward(prior_ipd_invoices, payload.items, carried)
        resolved_items = self._apply_policy_defaults(self._resolve_invoice_items(payload.items, actor), actor, payload)
        if not payload.discount_percentage and not payload.discount_amount and not any(item.discount_percentage or item.discount_amount for item in resolved_items):
            partner_row = self.db.execute(
                select(PartnerProgram)
                .join(PatientPartnerEnrollment, PatientPartnerEnrollment.partner_program_id == PartnerProgram.id)
                .where(
                    PatientPartnerEnrollment.patient_id == patient.id,
                    PatientPartnerEnrollment.status == "verified",
                    PartnerProgram.is_active.is_(True),
                    or_(PartnerProgram.valid_from.is_(None), PartnerProgram.valid_from <= policy_date),
                    or_(PartnerProgram.valid_until.is_(None), PartnerProgram.valid_until >= policy_date),
                    PartnerProgram.service_policies != [],
                ).order_by(PatientPartnerEnrollment.verified_at.desc().nullslast())
            ).scalars().first()
            if partner_row:
                policies = {str(policy.get("service_id")): policy for policy in (partner_row.service_policies or []) if policy.get("enabled", True)}
                for item in resolved_items:
                    policy = policies.get(str(item.billing_service_id))
                    if not policy:
                        continue
                    if not self._service_allows_discount(item.billing_service_id, actor):
                        continue
                    if policy.get("discount_type") == "fixed":
                        item.discount_amount = Decimal(str(policy.get("discount_value", 0)))
                    else:
                        item.discount_percentage = Decimal(str(policy.get("discount_value", 0)))
                if any(item.discount_percentage or item.discount_amount for item in resolved_items):
                    payload.discount_reason = f"Partner program: {partner_row.title}"
        preview = self._build_preview(payload.discount_percentage, resolved_items, actor.branch_id, carried, payload.discount_amount)
        invoice = BillingInvoice(
            created_at=datetime.now(UTC),
            request_id=payload.request_id, request_hash=request_digest if payload.request_id else None,
            patient_id=patient.id,
            source_opd_visit_id=payload.source_opd_visit_id,
            source_ipd_admission_id=payload.source_ipd_admission_id,
            source_module=payload.source_module,
            billing_stage=payload.billing_stage,
            invoice_number=f"INV-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
            branch_id=payload.branch_id or actor.branch_id or patient.branch_id,
            internal_referral_user_id=internal_referral_user.id if internal_referral_user else None,
            referred_doctor_id=payload.referred_doctor_id,
            additional_referrals=referrals or None,
            referred_doctor_name=referrer.full_name if payload.referred_doctor_id else (internal_referral_user.full_name if internal_referral_user else None),
            sub_total=preview.sub_total,
            item_discount_amount=preview.item_discount_amount,
            discount_percentage=preview.discount_percentage,
            invoice_discount_amount=preview.invoice_discount_amount,
            discount_amount=preview.discount_amount,
            total_amount=preview.total_amount,
            paid_amount=Decimal("0.00"),
            refunded_amount=Decimal("0.00"),
            due_amount=preview.total_amount,
            payment_status="unpaid",
            referred_doctor_amount=preview.referred_doctor_amount,
            status="posted",
            note=payload.note,
            billing_type_id=invoice_type.id if invoice_type else None,
            billing_type_name=invoice_type.name if invoice_type else None,
            billing_department=invoice_type.department if invoice_type else None,
            discount_reason=self._final_discount_reason(payload.discount_reason, carried),
            billed_by_user_id=actor.id,
            created_by=actor.id,
            updated_by=actor.id,
        )

        configs = {
            config.id: config for config in self.repository.list_item_configs_by_ids(
                [item.billing_service_id for item in resolved_items if item.billing_service_id],
                actor.branch_id,
            )
        }
        if len(configs) != len({item.billing_service_id for item in resolved_items if item.billing_service_id}):
            raise AppException(400, "billing_service_not_found", "One or more billing services could not be found")

        settings = self._get_settings_by_branch(actor.branch_id)
        invoice_items: list[BillingInvoiceItem] = []
        for index, item in enumerate(resolved_items):
            config = configs[item.billing_service_id]
            item_type = classification(self.db,config.billing_type_id,actor) or invoice_type
            if index in carried:
                frozen = carried[index]
                prior = frozen["prior"]
                gross = frozen["gross"]
                invoice_items.append(
                    BillingInvoiceItem(
                        bed_charge_date=prior.bed_charge_date,
                        priority=prior.priority,
                        delivery_hours=prior.delivery_hours,
                        report_due_at=prior.report_due_at,
                        source_entity_id=prior.source_entity_id,
                        billing_instruction=prior.billing_instruction,
                        source_opd_visit_order_id=None,
                        source_label=item.source_label or prior.source_label,
                        source_module=prior.source_module,
                        billing_type_name=prior.billing_type_name,
                        billing_department=prior.billing_department,
                        service_name=prior.service_name,
                        quantity=item.quantity,
                        unit_price=prior.unit_price,
                        discount_percentage=self._money((gross - frozen["net"]) * Decimal("100") / gross) if gross else Decimal("0.00"),
                        discount_amount=self._money(gross - frozen["net"]),
                        line_total=frozen["net"],
                        max_discount_percentage=prior.max_discount_percentage,
                        max_discount_amount=prior.max_discount_amount,
                        room_number=prior.room_number,
                        doctor_share_percentage=prior.doctor_share_percentage,
                        doctor_share_amount=self._money(frozen["net"] * prior.doctor_share_percentage / Decimal("100")),
                        created_by=actor.id,
                        updated_by=actor.id,
                    )
                )
                continue
            source_module = item.source_module or config.source_module
            source_label = item.source_label
            if item.unit_price_override is not None:
                source_label = f"{source_label or config.service_name} · Fee override: {item.override_reason}"
            if config.billing_instruction:
                source_label = f"{source_label} · {config.billing_instruction}" if source_label else config.billing_instruction
            line_price = self._line_price(item, config)
            diagnostic = config.source_module in {"laboratory", "radiology"}
            hours = getattr(config, f"{item.priority}_hours") if diagnostic else None
            line_gross = line_price * item.quantity
            line_discount, line_discount_percentage = self._discount_of(line_gross, item.discount_percentage, item.discount_amount)
            invoice_items.append(
                BillingInvoiceItem(
                    bed_charge_date=item.bed_charge_date,
                    priority=item.priority if diagnostic else None,
                    delivery_hours=hours or None,
                    report_due_at=invoice.created_at + timedelta(hours=hours) if hours else None,
                    source_entity_id=config.source_entity_id,
                    billing_instruction=config.billing_instruction,
                    source_opd_visit_order_id=item.source_opd_visit_order_id,
                    source_label=source_label[:180] if source_label else None,
                    source_module=source_module,
                    billing_type_name=item_type.name if item_type else None,
                    billing_department=item_type.department if item_type else None,
                    service_name=config.service_name,
                    quantity=item.quantity,
                    unit_price=line_price,
                    discount_percentage=line_discount_percentage,
                    discount_amount=line_discount,
                    line_total=self._money(line_gross - line_discount),
                    max_discount_percentage=config.max_discount_percentage
                    if config.max_discount_percentage is not None
                    else settings.max_item_discount_percentage,
                    max_discount_amount=config.max_discount_amount
                    if config.max_discount_amount is not None
                    else settings.max_item_discount_amount,
                    room_number=config.room_number,
                    doctor_share_percentage=config.doctor_share_percentage,
                    doctor_share_amount=self._money((line_gross - line_discount) * config.doctor_share_percentage / Decimal("100")),
                    created_by=actor.id,
                    updated_by=actor.id,
                )
            )
        invoice.items = invoice_items
        self.repository.create_invoice(invoice)
        from app.modules.billing.policies import FinancialPolicies
        FinancialPolicies(self.db).freeze(invoice, configs, resolved_items, actor)
        if payload.billing_stage == "ipd_final":
            carried_payment = Decimal("0")
            consolidated_numbers: list[str] = []
            for prior_invoice in prior_ipd_invoices:
                if prior_invoice.billing_stage != "ipd_interim":
                    continue
                consolidated_numbers.append(prior_invoice.invoice_number)
                # Carry the money still held (receipts less cash already paid back), not the gross receipts.
                carried_payment += Decimal(prior_invoice.paid_amount or 0)
                for payment in prior_invoice.payments:
                    payment.invoice_id = invoice.id
                    payment.updated_by = actor.id
                # Every payout follows its receipts. Returned quantities/credits were
                # already removed from carried lines and must not be credited twice.
                for refund in list(prior_invoice.refunds):
                    if refund.refund_type == "return":
                        refund.refund_type = "carried_return"
                        refund.return_items = [{**line, "original_invoice_id": str(prior_invoice.id),
                                                "original_invoice_number": prior_invoice.invoice_number}
                                               for line in refund.return_items or []]
                    refund.invoice_id = invoice.id
                    refund.updated_by = actor.id
                    invoice.refunded_amount = self._money(invoice.refunded_amount + refund.amount)
                prior_invoice.status = "consolidated"
                prior_invoice.is_active = False
                prior_invoice.payment_status = "consolidated"
                prior_invoice.paid_amount = Decimal("0")
                prior_invoice.due_amount = Decimal("0")
                prior_invoice.void_reason = f"Consolidated into final invoice {invoice.invoice_number}"
                prior_invoice.updated_by = actor.id
            if carried_payment:
                # A deposit larger than the final bill stays on the invoice as a refundable surplus.
                invoice.paid_amount = self._money(carried_payment)
                self._recalculate_invoice_balance(invoice)
            if consolidated_numbers:
                consolidation_note = f"Consolidated interim invoices: {', '.join(consolidated_numbers)}"
                invoice.note = f"{invoice.note} · {consolidation_note}" if invoice.note else consolidation_note
        self._sync_invoice_items_to_worklists(invoice, resolved_items, patient, actor)
        self._ensure_module_records_for_invoice_items(invoice, actor)
        self._apply_diagnostic_priorities(invoice, resolved_items)
        # Create billing_item_links for domain records
        for index, item in enumerate(invoice.items):
            if item.source_opd_visit_order_id:
                visit_order = self.db.get(OPDVisitOrder, item.source_opd_visit_order_id)
                if visit_order and visit_order.lab_order_id:
                    link = BillingItemLink(
                        invoice_item_id=item.id,
                        branch_id=invoice.branch_id,
                        source_module="lab",
                        source_entity_type="lab_order_item",
                        source_entity_id=visit_order.lab_order_id,
                        meta={"invoice_number": invoice.invoice_number, "source_label": item.source_label},
                        created_by=actor.id,
                        updated_by=actor.id,
                    )
                    self.billing_links_repository.create_link(link)
                elif visit_order and visit_order.radiology_order_id:
                    link = BillingItemLink(
                        invoice_item_id=item.id,
                        branch_id=invoice.branch_id,
                        source_module="radiology",
                        source_entity_type="radiology_order",
                        source_entity_id=visit_order.radiology_order_id,
                        meta={"invoice_number": invoice.invoice_number, "source_label": item.source_label},
                        created_by=actor.id,
                        updated_by=actor.id,
                    )
                    self.billing_links_repository.create_link(link)
                else:
                    pharmacy_dispense_id = self.db.scalar(
                        select(PharmacyDispense.id).where(
                            PharmacyDispense.source_visit_order_id == visit_order.id if visit_order else False,
                            PharmacyDispense.is_active.is_(True),
                        )
                    )
                    if pharmacy_dispense_id:
                        link = BillingItemLink(
                            invoice_item_id=item.id,
                            branch_id=invoice.branch_id,
                            source_module="pharmacy",
                            source_entity_type="pharmacy_dispense",
                            source_entity_id=pharmacy_dispense_id,
                            meta={"invoice_number": invoice.invoice_number, "source_label": item.source_label},
                            created_by=actor.id,
                            updated_by=actor.id,
                        )
                        self.billing_links_repository.create_link(link)
            resolved_item = resolved_items[index] if index < len(resolved_items) else None
            if resolved_item and resolved_item.source_record_id and resolved_item.source_record_type:
                self.billing_links_repository.create_link(
                    BillingItemLink(
                        invoice_item_id=item.id,
                        branch_id=invoice.branch_id,
                        source_module="ipd" if resolved_item.source_record_type.startswith("ipd_") else (item.source_module or "billing"),
                        source_entity_type=resolved_item.source_record_type,
                        source_entity_id=resolved_item.source_record_id,
                        meta={"invoice_number": invoice.invoice_number, "billing_stage": invoice.billing_stage, "source_label": item.source_label},
                        created_by=actor.id,
                        updated_by=actor.id,
                    )
                )
                if resolved_item.source_record_type == "ipd_order":
                    ipd_order = self.db.get(IPDOrder, resolved_item.source_record_id)
                    if ipd_order:
                        ipd_order.billing_status = "billed"
                        ipd_order.updated_by = actor.id
        if invoice.source_ipd_admission_id:
            admission = self.db.get(IPDAdmission, invoice.source_ipd_admission_id)
            if admission:
                admission.billing_status = "cleared" if invoice.billing_stage == "ipd_final" and invoice.due_amount <= 0 else ("final_billed" if invoice.billing_stage == "ipd_final" else "interim_billed")
                admission.updated_by = actor.id
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_INVOICE_CREATE,
            module="billing",
            entity_type="billing_invoice",
            entity_id=str(invoice.id),
            detail={"invoice_number": invoice.invoice_number, "patient_id": str(invoice.patient_id)},
            context=context,
        )
        self._recalculate_invoice_balance(invoice)
        self._sync_opd_payment(invoice, actor)
        record_event(self.db, invoice, actor, "invoice_created", getattr(payload,"reason",None) or getattr(payload,"discount_reason",None))
        from app.modules.support_posting.service import enroll_invoice
        enroll_invoice(self.db,actor,invoice,carried)
        if commit:
            self.db.commit()
        else:
            self.db.flush()
        return self.get_invoice(invoice.id, actor)

    def _payment_reference(self, payload: BillingPaymentCreate) -> tuple[str | None, str | None]:
        """Non-cash receipts must carry the payer's proof: mobile-banking provider + TrxID, card approval code, bank reference."""
        method = payload.payment_method
        if method in {"cash", "patient_advance"}:
            return None, None
        reference = re.sub(r"\s+", "", payload.reference_number or "").upper()
        provider = (payload.payment_provider or "").strip().lower() or None
        rules = {"mobile_banking": (6, 30, "mobile banking transaction ID (TrxID)"), "card": (4, 30, "card approval code or last digits"), "bank_transfer": (3, 40, "bank transfer reference"), "bangla_qr": (3, 40, "Bangla QR transaction reference"), "cheque": (3, 40, "cheque number")}
        low, high, label = rules[method]
        if not reference:
            raise AppException(422, "billing_payment_reference_required", f"Enter the {label}")
        if not re.fullmatch(r"[A-Z0-9\-/]+", reference) or not low <= len(reference) <= high:
            raise AppException(422, "billing_payment_reference_invalid", f"The {label} must be {low}-{high} letters, digits, - or /")
        if method == "mobile_banking":
            if provider not in MOBILE_BANKING_PROVIDERS:
                raise AppException(422, "billing_payment_provider_required", "Choose the mobile banking provider (bKash, Nagad, Rocket, Upay or Other)")
        else:
            provider = None
        from app.modules.billing.split_payments import lock_request
        lock_request(self.db, f"payment-reference:{method}:{provider or ''}:{reference}")
        duplicate = self.db.scalar(select(BillingPayment.receipt_number).where(
            BillingPayment.payment_method == method,
            func.coalesce(BillingPayment.payment_provider, "") == (provider or ""),
            BillingPayment.reference_number == reference,
        ))
        if duplicate:
            raise AppException(409, "billing_payment_reference_used", f"This reference was already recorded on receipt {duplicate}")
        return provider, reference

    @financial_command
    def create_payment(self, invoice_id: UUID, payload: BillingPaymentCreate, actor: User, context: dict[str, str | None], *, commit: bool = True, batch_hash: str | None = None) -> BillingInvoice:
        from app.modules.support_posting.service import lock_branch
        lock_branch(self.db,actor)
        self.db.execute(select(BillingInvoice.id).where(BillingInvoice.id == invoice_id).with_for_update())
        invoice = self.get_invoice(invoice_id, actor)
        from app.modules.billing.split_payments import fingerprint, lock_request, pending_total, payment_details
        lock_request(self.db,payload.request_id)
        digest=batch_hash or fingerprint(payload)
        if payload.request_id:
            previous=self.db.scalar(select(BillingPayment).where(BillingPayment.request_id==payload.request_id))
            if previous:
                if previous.invoice_id!=invoice.id or previous.request_hash!=digest: raise AppException(409,"payment_retry_changed","This payment request was already used with different details")
                return invoice
        if invoice.status != "posted":
            raise AppException(409, "billing_invoice_void", "Cannot collect payment for a closed invoice")
        allow_advance = payload.advance and any((item.financial_snapshot or {}).get('rules', {}).get('allow_advance_payments', False) for item in invoice.items)
        if payload.advance and not allow_advance:
            raise AppException(403, 'billing_advance_prohibited', 'The frozen invoice policy does not allow advance collections')
        if not allow_advance and (invoice.payment_status == "paid" or invoice.due_amount <= Decimal("0.00")):
            raise AppException(409, "billing_invoice_paid", "Invoice is already fully paid")
        if not allow_advance and payload.amount > invoice.due_amount - pending_total(self.db,invoice.id):
            raise AppException(400, "billing_payment_exceeds_due", "Payment exceeds unreserved outstanding balance; resolve pending payments first")

        if invoice.source_opd_visit_id and invoice.billing_stage == 'opd':
            from app.modules.opd.prescriptions import active_external_amount
            external = active_external_amount(self.db, invoice.source_opd_visit_id)
            if external and (payload.advance or payload.amount > max(Decimal(0), invoice.due_amount - external)):
                raise AppException(409, 'consultation_external_collection', 'Doctor-direct receipt claims cover this consultation balance. Reconcile them before collecting the same fee through the hospital')

        if payload.payment_method == 'patient_advance':
            from app.models.accounting import AdvancePayment
            deposit = self.db.scalar(select(AdvancePayment).where(AdvancePayment.id == payload.advance_payment_id, AdvancePayment.branch_id == actor.branch_id, AdvancePayment.patient_id == invoice.patient_id).with_for_update())
            if not deposit or deposit.status != 'active' or payload.amount > deposit.balance_amount:
                raise AppException(422, 'patient_advance_balance', 'Select an active patient advance with sufficient balance')
            if payload.advance or payload.status != 'settled':
                raise AppException(422, 'patient_advance_excess', 'An existing advance must settle an invoice balance')
            deposit.balance_amount -= payload.amount
            deposit.adjusted_amount += payload.amount
        elif payload.advance_payment_id:
            raise AppException(422, 'patient_advance_method', 'Use the patient advance payment method with an advance deposit')

        provider, reference = self._payment_reference(payload)
        details=payment_details(self.db,payload,invoice)
        payment = BillingPayment(
            advance_payment_id=payload.advance_payment_id,
            request_id=payload.request_id, request_hash=digest, status=payload.status, payment_details=details,
            settled_at=datetime.now(UTC) if payload.status=="settled" else None,
            invoice_id=invoice.id,
            patient_id=invoice.patient_id,
            branch_id=invoice.branch_id,
            receipt_number=f"RCPT-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
            payment_method=payload.payment_method,
            payment_provider=provider,
            reference_number=reference,
            amount=self._money(payload.amount),
            note=payload.note,
            received_at=payload.received_at or datetime.now(UTC),
            collected_by_user_id=actor.id,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_payment(payment)

        if payment.status == "settled":
            self._settle_payment(invoice,payment,actor,context)
        else:
            AuditService(self.db).log(user_id=actor.id,action="billing.payment.pending",module="billing",entity_type="billing_payment",entity_id=str(payment.id),detail={"amount":str(payment.amount),"method":payment.payment_method},context=context)
        if commit: self.db.commit()
        else: self.db.flush()
        return self.get_invoice(invoice_id,actor)

    def _settle_payment(self,invoice,payment,actor,context):
        entity = self.repository.get_invoice_entity(invoice.id)
        if not entity:
            raise AppException(404, "billing_invoice_not_found", "Billing invoice not found")
        self.db.flush()
        settled = sum((row.amount for row in self.db.scalars(select(BillingPayment).where(BillingPayment.invoice_id == invoice.id, BillingPayment.status == "settled"))), Decimal("0"))
        refunded = sum((row.amount for row in self.db.scalars(select(BillingRefund).where(BillingRefund.invoice_id == invoice.id))), Decimal("0"))
        entity.paid_amount = self._money(max(Decimal("0"), settled - refunded))
        self._recalculate_invoice_balance(entity)
        self._sync_opd_payment(entity, actor)
        if entity.source_ipd_admission_id and entity.billing_stage == "ipd_final" and entity.due_amount <= Decimal("0.00"):
            admission = self.db.get(IPDAdmission, entity.source_ipd_admission_id)
            if admission:
                admission.billing_status = "cleared"
                admission.updated_by = actor.id
        entity.updated_by = actor.id
        self.db.flush()
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_PAYMENT_CREATE,
            module="billing",
            entity_type="billing_payment",
            entity_id=str(payment.id),
            detail={
                "invoice_number": entity.invoice_number,
                "receipt_number": payment.receipt_number,
                "amount": str(payment.amount),
                "payment_method": payment.payment_method,
            },
            context=context,
        )
        record_event(self.db, entity, actor, "payment_collected", payment.note)
        from app.modules.support_posting.service import billing_cash_event
        billing_cash_event(self.db,actor,entity,payment,"billing_payment")

    @financial_command
    def create_refund(self, invoice_id: UUID, payload: BillingRefundCreate, actor: User, context: dict[str, str | None]) -> BillingInvoice:
        from app.modules.support_posting.service import lock_branch
        lock_branch(self.db,actor)
        self.db.execute(select(BillingInvoice.id).where(BillingInvoice.id == invoice_id).with_for_update())
        invoice = self.get_invoice(invoice_id, actor)
        if invoice.status == "void":
            raise AppException(409, "billing_invoice_void", "Cannot refund a void invoice")
        if invoice.paid_amount <= Decimal("0.00"):
            raise AppException(409, "billing_invoice_unpaid", "Invoice has no collected amount to refund")
        if payload.amount > invoice.paid_amount:
            raise AppException(400, "billing_refund_exceeds_paid", "Refund amount cannot exceed collected amount")

        payment = None
        if payload.payment_id:
            payment = self.repository.get_payment(payload.payment_id)
            if not payment or payment.invoice_id != invoice.id:
                raise AppException(404, "billing_payment_not_found", "Billing payment not found for this invoice")
            if payment.status != "settled": raise AppException(409,"payment_unsettled","Only settled payments can be refunded")
            already_refunded = sum((refund.amount for refund in payment.refunds), start=Decimal("0.00"))
            refundable_amount = self._money(payment.amount - already_refunded)
            if payload.amount > refundable_amount:
                raise AppException(400, "billing_refund_exceeds_payment", "Refund amount exceeds refundable balance for this receipt")

        refund = BillingRefund(
            invoice_id=invoice.id,
            payment_id=payment.id if payment else None,
            patient_id=invoice.patient_id,
            branch_id=invoice.branch_id,
            refund_number=f"RFND-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
            amount=self._money(payload.amount),
            payment_method=payload.payment_method,
            refund_type="refund",
            return_items=None,
            reason=payload.reason,
            refunded_at=payload.refunded_at or datetime.now(UTC),
            refunded_by_user_id=actor.id,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_refund(refund)

        entity = self.repository.get_invoice_entity(invoice_id)
        if not entity:
            raise AppException(404, "billing_invoice_not_found", "Billing invoice not found")
        entity.refunded_amount = self._money(entity.refunded_amount + refund.amount)
        entity.paid_amount = self._money(entity.paid_amount - refund.amount)
        self._recalculate_invoice_balance(entity)
        self._sync_opd_payment(entity, actor)
        entity.updated_by = actor.id
        self.db.flush()
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_REFUND_CREATE,
            module="billing",
            entity_type="billing_refund",
            entity_id=str(refund.id),
            detail={
                "invoice_number": entity.invoice_number,
                "refund_number": refund.refund_number,
                "amount": str(refund.amount),
                "payment_id": str(refund.payment_id) if refund.payment_id else None,
            },
            context=context,
        )
        record_event(self.db, entity, actor, "refund_created", getattr(payload,"reason",None) or getattr(payload,"discount_reason",None))
        from app.modules.support_posting.service import billing_cash_event
        billing_cash_event(self.db,actor,entity,refund,"billing_refund")
        if not context.get("_defer_commit"):
            self.db.commit()
        return self.get_invoice(invoice_id, actor)

    @financial_command
    def create_return(self, invoice_id: UUID, payload: BillingReturnCreate, actor: User, context: dict[str, str | None]) -> BillingInvoice:
        from app.modules.support_posting.service import lock_branch
        lock_branch(self.db,actor)
        self.db.execute(select(BillingInvoice.id).where(BillingInvoice.id == invoice_id).with_for_update())
        invoice = self.get_invoice(invoice_id, actor)
        if invoice.status == "void":
            raise AppException(409, "billing_invoice_void", "Cannot return items from a void invoice")
        if invoice.status != "posted" or not invoice.is_active:
            raise AppException(409, "billing_invoice_closed", "Only posted invoices can receive return credits")

        items_by_id = {item.id: item for item in invoice.items if item.is_active}
        return_items: list[dict] = []
        fulfilment_changes = []
        return_amount = Decimal("0.00")
        seen: set[UUID] = set()
        returned_before = self._returned_quantities(invoice)
        net_lines = self._net_line_amounts(invoice)
        for requested in payload.items:
            if requested.invoice_item_id in seen:
                raise AppException(400, "billing_return_duplicate_item", "Return item is duplicated")
            seen.add(requested.invoice_item_id)
            invoice_item = items_by_id.get(requested.invoice_item_id)
            if not invoice_item:
                raise AppException(404, "billing_return_item_not_found", "Invoice item was not found for this bill")
            previous_quantity=returned_before.get(str(invoice_item.id),Decimal(0))
            if requested.quantity > invoice_item.quantity-previous_quantity:
                raise AppException(400, "billing_return_quantity_exceeds_billed", f"Return quantity cannot exceed billed quantity for {invoice_item.service_name}")
            fulfilment_changes.extend(cancellation_plan(self.db, invoice_item, requested.quantity, previous_quantity, actor))
            net_line=net_lines[invoice_item.id]
            unit_return_amount = net_line / invoice_item.quantity
            line_return_amount = self._money(unit_return_amount * (previous_quantity+requested.quantity))-self._money(unit_return_amount*previous_quantity)
            return_amount += line_return_amount
            return_items.append(
                {
                    "invoice_item_id": str(invoice_item.id),
                    "service_name": invoice_item.service_name,
                    "quantity": str(requested.quantity),
                    "billed_quantity": str(invoice_item.quantity),
                    "unit_return_amount": str(unit_return_amount),
                    "return_amount": str(line_return_amount),
                }
            )

        return_amount = self._money(return_amount)
        if return_amount <= Decimal("0.00"):
            raise AppException(400, "billing_return_empty", "Return amount must be greater than zero")
        previous_credit = sum((refund.credit_amount for refund in invoice.refunds if refund.refund_type == "return"), Decimal("0"))
        remaining_charge = max(Decimal("0"), invoice.total_amount - previous_credit - return_amount)
        payout = invoice.paid_amount if context.get("_full_cancel") else min(return_amount, max(Decimal("0"), invoice.paid_amount - remaining_charge))

        payment = None
        if payload.payment_id:
            payment = self.repository.get_payment(payload.payment_id)
            if not payment or payment.invoice_id != invoice.id:
                raise AppException(404, "billing_payment_not_found", "Billing payment not found for this invoice")
            if payment.status != "settled": raise AppException(409,"payment_unsettled","Only settled payments can be refunded")
            already_refunded = sum((refund.amount for refund in payment.refunds), start=Decimal("0.00"))
            refundable_amount = self._money(payment.amount - already_refunded)
            if payout > refundable_amount:
                raise AppException(400, "billing_return_exceeds_payment", "Cash payout exceeds refundable balance for this receipt; choose another receipt or any payment")

        cancel_unused(fulfilment_changes, actor)
        refund = BillingRefund(
            invoice_id=invoice.id,
            payment_id=payment.id if payment else None,
            patient_id=invoice.patient_id,
            branch_id=invoice.branch_id,
            refund_number=f"RTRN-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
            amount=self._money(payout),
            payment_method=payload.payment_method,
            refund_type="return",
            return_items=return_items,
            reason=payload.reason,
            refunded_at=payload.refunded_at or datetime.now(UTC),
            refunded_by_user_id=actor.id,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_refund(refund)

        entity = self.repository.get_invoice_entity(invoice_id)
        if not entity:
            raise AppException(404, "billing_invoice_not_found", "Billing invoice not found")
        entity.refunded_amount = self._money(entity.refunded_amount + refund.amount)
        entity.paid_amount = self._money(entity.paid_amount - refund.amount)
        self._recalculate_invoice_balance(entity)
        self._sync_opd_payment(entity, actor)
        entity.updated_by = actor.id
        self.db.flush()
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_REFUND_CREATE,
            module="billing",
            entity_type="billing_return",
            entity_id=str(refund.id),
            detail={
                "invoice_number": entity.invoice_number,
                "return_number": refund.refund_number,
                "credit_amount": str(refund.credit_amount),
                "amount": str(refund.amount),
                "items": return_items,
                "payment_id": str(refund.payment_id) if refund.payment_id else None,
            },
            context=context,
        )
        record_event(self.db, entity, actor, "items_returned", getattr(payload,"reason",None) or getattr(payload,"discount_reason",None))
        from app.modules.support_posting.service import billing_cash_event
        billing_cash_event(self.db,actor,entity,refund,"billing_return")
        if not context.get("_defer_commit"):
            self.db.commit()
        return self.get_invoice(invoice_id, actor)

    @financial_command
    def cancel_invoice(self, invoice_id, payload, actor, context):
        from app.schemas.billing import BillingReturnItemCreate
        invoice = self.get_invoice(invoice_id, actor)
        if invoice.status != 'posted':
            raise AppException(409, 'billing_invoice_closed', 'Only posted invoices can be cancelled')
        remaining = [BillingReturnItemCreate(invoice_item_id=item.id, quantity=item.returnable_quantity)
                     for item in invoice.items if item.is_active and item.returnable_quantity > 0]
        if remaining and invoice.net_payable_amount > 0:
            self.create_return.__wrapped__(self, invoice_id, BillingReturnCreate(items=remaining, reason=payload.reason, payment_method=payload.payment_method), actor, {**context, '_defer_commit': True, '_full_cancel': True})
        elif invoice.paid_amount > 0:
            self.create_refund.__wrapped__(self, invoice_id, BillingRefundCreate(amount=invoice.paid_amount, reason=payload.reason, payment_method=payload.payment_method), actor, {**context, '_defer_commit': True})
        return self.void_invoice(invoice_id, BillingInvoiceVoidRequest(reason=payload.reason), actor, context)

    def void_invoice(self, invoice_id: UUID, payload: BillingInvoiceVoidRequest, actor: User, context: dict[str, str | None]) -> BillingInvoice:
        from app.modules.support_posting.service import lock_branch
        lock_branch(self.db,actor)
        self.db.execute(select(BillingInvoice.id).where(BillingInvoice.id == invoice_id).with_for_update())
        invoice = self.get_invoice(invoice_id, actor)
        if invoice.status == "void":
            raise AppException(409, "billing_invoice_already_void", "Billing invoice is already void")
        if invoice.paid_amount > 0 or any(payment.status == "pending" for payment in invoice.payments):
            raise AppException(409, "billing_invoice_has_payments", "Refund or settle payments before voiding this invoice")

        from app.modules.support_posting.service import void_invoice_posting
        void_invoice_posting(self.db,actor,invoice)
        entity = self.repository.get_invoice_entity(invoice_id)
        if not entity:
            raise AppException(404, "billing_invoice_not_found", "Billing invoice not found")

        changes = []
        for item in invoice.items:
            if item.is_active and item.returnable_quantity > 0:
                changes.extend(cancellation_plan(self.db, item, item.returnable_quantity, item.quantity - item.returnable_quantity, actor))
        cancel_unused(changes, actor)
        entity.status = "void"
        entity.payment_status = "void"
        entity.due_amount = Decimal("0")
        entity.void_reason = payload.reason
        entity.voided_at = datetime.now(UTC)
        entity.voided_by_user_id = actor.id
        self._sync_opd_payment(entity, actor)
        entity.updated_by = actor.id
        self.db.flush()
        AuditService(self.db).log(
            user_id=actor.id,
            action=AuditAction.BILLING_INVOICE_VOID,
            module="billing",
            entity_type="billing_invoice",
            entity_id=str(entity.id),
            detail={"invoice_number": entity.invoice_number, "reason": payload.reason},
            context=context,
        )
        record_event(self.db, entity, actor, "invoice_voided", getattr(payload,"reason",None) or getattr(payload,"discount_reason",None))
        self.db.commit()
        return self.get_invoice(invoice_id, actor)

    def _get_patient(self, patient_id: UUID, actor: User) -> Patient:
        patient = self.patients_repository.get_patient(patient_id)
        if not patient:
            raise AppException(404, "patient_not_found", "Patient not found")
        if actor.branch_id and patient.branch_id and actor.branch_id != patient.branch_id:
            raise AppException(403, "forbidden", "Patient belongs to a different branch")
        return patient

    def _directory_referrer(self, doctor_id: UUID, actor: User) -> ReferredDoctor:
        doctor = self.db.get(ReferredDoctor, doctor_id)
        if not doctor or not doctor.is_active or (actor.branch_id and doctor.branch_id not in {None, actor.branch_id}):
            raise AppException(403, 'billing_referrer_branch', 'Select an active referrer belonging to this branch')
        return doctor

    def _get_internal_referral_user(self, user_id: UUID, actor: User) -> User:
        doctor = self.users_repository.get_user(user_id)
        if not doctor or not doctor.is_active:
            raise AppException(404, "internal_referral_user_not_found", "Referral doctor user not found")
        if actor.branch_id and doctor.branch_id and actor.branch_id != doctor.branch_id:
            raise AppException(403, "forbidden", "Referral doctor belongs to a different branch")
        if not any(role.is_doctor_role and role.is_referral_role for role in doctor.roles):
            raise AppException(400, "invalid_referral_user", "Selected user is not configured as a referral doctor")
        return doctor

    def _ensure_branch_scope(self, entity: OPDVisit | IPDAdmission, actor: User) -> None:
        if actor.branch_id and entity.branch_id and actor.branch_id != entity.branch_id:
            raise AppException(403, "forbidden", "Source record belongs to a different branch")

    def _match_billing_service(self, *, branch_id: UUID | None, keywords: list[str], exact_amount: Decimal | None = None, source_modules: tuple[str, ...] | None = None) -> BillingItemConfig | None:
        services = self.repository.list_item_configs(branch_id)
        ranked: list[tuple[int, BillingItemConfig]] = []
        normalized_keywords = [keyword.strip().lower() for keyword in keywords if keyword and keyword.strip()]
        for service in services:
            if not service.is_active:
                continue
            if source_modules and service.source_module not in source_modules:
                continue
            haystack = f"{service.service_code} {service.service_name} {service.billing_instruction or ''}".lower()
            score = 0
            for keyword in normalized_keywords:
                if keyword == haystack:
                    score += 10
                elif keyword in haystack:
                    score += 4
            if exact_amount is not None and Decimal(service.unit_price or 0) == Decimal(exact_amount):
                score += 6
            if score > 0:
                ranked.append((score, service))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return ranked[0][1] if ranked else None

    def _consultation_service_for_visit(self, visit, actor: User) -> BillingItemConfig | None:
        """The visit's own doctor fee entry; a keyword match over OPD fees is only the fallback for visits without a doctor."""
        if visit.consulting_doctor_user_id:
            kind = "followup" if visit.visit_type == "follow_up" else "consult"
            own = self.repository.find_item_config_by_source("opd", uuid5(NAMESPACE_DNS, f"opd:{visit.consulting_doctor_user_id}:{kind}"), actor.branch_id)
            if own and own.is_active:
                return own
        return self._match_billing_service(
            branch_id=actor.branch_id,
            exact_amount=Decimal(visit.consultation_fee) if visit.consultation_fee else None,
            keywords=[visit.department_name, "consultation", "opd", "outpatient"],
            source_modules=("opd", "custom"),
        )

    def _match_medicine(self, order_text: str, actor: User) -> PharmacyMedicine | None:
        normalized = (order_text or "").strip().lower()
        if not normalized:
            return None
        pattern = f"%{normalized}%"
        stmt = (
            select(PharmacyMedicine)
            .where(
                PharmacyMedicine.is_active.is_(True),
                or_(
                    PharmacyMedicine.name.ilike(pattern),
                    PharmacyMedicine.sku.ilike(pattern),
                    PharmacyMedicine.barcode.ilike(pattern),
                ),
            )
            .order_by(PharmacyMedicine.name.asc())
        )
        if actor.branch_id:
            stmt = stmt.where(PharmacyMedicine.branch_id == actor.branch_id)
        exact_stmt = stmt.where(PharmacyMedicine.name.ilike(normalized))
        found = self.db.scalar(exact_stmt) or self.db.scalar(stmt)
        if found:
            return found
        # Prescriptions record "name strength" (e.g. "Cortan 5 mg"); the catalog keeps them in separate columns.
        base = select(PharmacyMedicine).where(PharmacyMedicine.is_active.is_(True))
        if actor.branch_id:
            base = base.where(PharmacyMedicine.branch_id == actor.branch_id)
        full_name = func.lower(func.concat_ws(" ", PharmacyMedicine.name, PharmacyMedicine.strength))
        return self.db.scalar(base.where(full_name == normalized)) or self.db.scalar(
            base.where(literal(normalized).like(func.concat(func.lower(PharmacyMedicine.name), " %")))
            .order_by(func.length(PharmacyMedicine.name).desc())
        )

    def _calculate_ipd_billable_days(self, admission: IPDAdmission, *, final: bool) -> int:
        from app.modules.ipd.bed_charges import daily_charges
        return len(daily_charges(self.db,admission))

    def _build_opd_note(self, visit: OPDVisit) -> str:
        note_parts = [
            f"Auto-generated from OPD visit {visit.visit_number}",
            f"Doctor: {visit.consulting_doctor_name}",
            visit.chief_complaint or "",
        ]
        return " · ".join(part for part in note_parts if part)

    def _build_ipd_note(self, admission: IPDAdmission, *, stage: str, billable_days: int) -> str:
        note_parts = [
            f"Auto-generated from IPD admission {admission.admission_number}",
            f"Stage: {stage}",
            f"Ward/Bed: {admission.ward_name} / {admission.bed_number}",
            f"Billable days: {billable_days}",
        ]
        return " · ".join(note_parts)

    def _apply_policy_defaults(self, items, actor, payload):
        from types import SimpleNamespace
        from app.modules.billing.policies import FinancialPolicies
        invoice_type = classification(self.db, getattr(payload, 'billing_type_id', None), actor)
        source_visit = self.db.get(OPDVisit, getattr(payload, 'source_opd_visit_id', None)) if getattr(payload, 'source_opd_visit_id', None) else None
        context = SimpleNamespace(billing_department=invoice_type.department if invoice_type else None,
                                  internal_referral_user_id=getattr(payload, 'internal_referral_user_id', None) or (source_visit.consulting_doctor_user_id if source_visit else None),
                                  referred_doctor_id=getattr(payload, 'referred_doctor_id', None))
        for item in items:
            if item.carry_forward_item_id or item.discount_percentage or item.discount_amount is not None:
                continue
            config = self.repository.get_item_config(item.billing_service_id, actor.branch_id)
            if config and not config.discount_allowed:
                continue
            policy = FinancialPolicies(self.db).resolve(actor, config, context)
            if policy:
                item.discount_percentage = Decimal(policy['rules'].get('default_discount_percentage', '0'))
        return items

    @staticmethod
    def _line_price(item, config: BillingItemConfig) -> Decimal:
        if item.priority == "normal":
            return item.unit_price_override if item.unit_price_override is not None else config.unit_price
        if config.source_module not in {"laboratory", "radiology"} or not config.is_active:
            raise AppException(422, "billing_priority_invalid", "Priority requires an active diagnostic test")
        if item.unit_price_override is not None:
            raise AppException(422, "billing_priority_override", "A priority tariff cannot be combined with a fee override")
        price = config.urgent_price if item.priority == "urgent" else config.stat_price
        if price is None or price <= 0:
            raise AppException(422, "billing_priority_unavailable", f"No {item.priority} tariff for {config.service_code}")
        return price

    def _apply_diagnostic_priorities(self, invoice: BillingInvoice, requests) -> None:
        # Newly billed tests, orders from prescriptions, and existing department
        # orders all reach this point. Never downgrade a clinical priority.
        ranks = {"routine": 0, "normal": 0, "urgent": 1, "stat": 2}
        for line, request in zip(invoice.items, requests, strict=True):
            if not line.priority or request.carry_forward_item_id:
                continue
            lab = line.source_module == "laboratory"
            order_id = None
            if line.source_opd_visit_order_id:
                visit_order = self.db.get(OPDVisitOrder, line.source_opd_visit_order_id)
                if visit_order:
                    order_id = visit_order.lab_order_id if lab else visit_order.radiology_order_id
            if request.source_record_type in {"lab_order", "radiology_order"}:
                if request.source_record_type != ("lab_order" if lab else "radiology_order"):
                    raise AppException(422, "diagnostic_order_type", "Choose a test from the same department as the order")
                if order_id and request.source_record_id != order_id:
                    raise AppException(422, "diagnostic_order_mismatch", "The selected diagnostic order has changed")
                order_id = request.source_record_id
            if not order_id:
                continue
            order = self.db.get(LabOrder if lab else RadiologyOrder, order_id)
            if not order or order.patient_id != invoice.patient_id or (order.branch_id and order.branch_id != invoice.branch_id):
                raise AppException(403, "diagnostic_billing_scope", "The diagnostic order must belong to this patient and branch")
            if order.status in {"verified", "completed", "cancelled"}:
                continue
            if ranks[line.priority] > ranks.get(order.priority, 3):
                order.priority = line.priority
            if line.report_due_at and (not order.report_due_at or line.report_due_at < order.report_due_at):
                order.report_due_at = line.report_due_at

    def _resolve_invoice_items(self, items, actor: User):
        self._sync_services_from_modules(actor)
        for item in items:
            self._ensure_item_permission(item, actor)
            original_source_module = item.source_module
            config: BillingItemConfig | None = None
            if item.source_item_id and item.source_module:
                config = self.repository.find_item_config_by_source(self._normalize_module(item.source_module), item.source_item_id, actor.branch_id)
            if not config and item.billing_service_id:
                config = self.repository.get_item_config(item.billing_service_id, actor.branch_id)
            if not config:
                raise AppException(400, "billing_item_source_required", "Select a valid billable item from module catalog")
            if item.unit_price_override is not None:
                if 'billing.service.manage' not in self._effective_permission_codes(actor) or not item.override_reason:
                    raise AppException(403, 'billing_price_override_approval', 'Fee overrides require billing administrator approval and a reason')
            item.billing_service_id = config.id
            item.source_module = "ipd_bed_charge" if original_source_module == "ipd_bed_charge" else config.source_module
            room_suffix = f" · Room {config.room_number}" if config.room_number else ""
            item.source_label = item.source_label or f"{config.service_name}{room_suffix}"
            item.source_item_id = config.source_entity_id
        return items

    def _ensure_item_permission(self, item, actor: User) -> None:
        permission = self._required_item_permission(item)
        effective_permissions = self._effective_permission_codes(actor)
        if permission not in effective_permissions:
            label = BILLING_ITEM_PERMISSION_LABELS.get(permission, "this billing item type")
            raise AppException(403, "billing_item_forbidden", f"You do not have permission to bill {label}")

    def _required_item_permission(self, item) -> str:
        source_type = (item.source_item_type or "").lower()
        source_module = (item.source_module or "").lower()
        if source_type == "medicine" or source_module == "pharmacy":
            return "billing.item.medicine"
        if source_type == "investigation_setting" or source_module in {"laboratory", "lab", "radiology", "opd_investigation"}:
            return "billing.item.investigation"
        if item.source_opd_visit_order_id:
            order = self.opd_repository.get_order(item.source_opd_visit_order_id)
            if order and order.order_type == "investigation":
                return "billing.item.investigation"
            if order and order.order_type == "prescription":
                return "billing.item.medicine"
        return "billing.item.service"

    def _effective_permission_codes(self, actor: User) -> set[str]:
        permissions = {permission.code for permission in actor.direct_permissions if permission.is_active}
        for role in actor.roles:
            if role.is_active:
                permissions.update(permission.code for permission in role.permissions if permission.is_active)
        return permissions


    def _sync_invoice_items_to_worklists(self, invoice: BillingInvoice, items, patient: Patient, actor: User) -> None:
        from app.core.licensing import domain_allowed
        handoff_items = [
            (index, item)
            for index, item in enumerate(items)
            if not item.source_opd_visit_order_id
            and item.source_record_type not in {"ipd_order", "lab_order", "radiology_order"}
            and not (item.source_label or "").startswith("Interim carry-forward")
            and self._normalize_module(item.source_module) in {"laboratory", "radiology", "pharmacy"}
            and domain_allowed(self.db, self._normalize_module(item.source_module))
        ]
        if not handoff_items:
            return
        # Extra or substituted items need their own worklist, outside the signed prescription.
        visit = None if invoice.billing_stage == "opd_orders" else invoice.source_opd_visit
        if not visit:
            visit = OPDVisit(
                branch_id=invoice.branch_id or actor.branch_id or patient.branch_id,
                patient_id=patient.id,
                visit_number=f"BILL-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
                visit_date=datetime.now(UTC).date(),
                department_name="Billing",
                consulting_doctor_user_id=invoice.internal_referral_user_id,
                consulting_doctor_name=invoice.referred_doctor_name or "Billing Desk",
                status="billed",
                consultation_fee=Decimal("0"),
                consultation_discount=Decimal("0"),
                consultation_total=Decimal("0"),
                consultation_payment_status="paid",
                note=f"Auto-created from billing invoice {invoice.invoice_number}",
                registered_by_user_id=actor.id,
                created_by=actor.id,
                updated_by=actor.id,
            )
            self.opd_repository.create_visit(visit)
            if not invoice.source_opd_visit_id:
                invoice.source_opd_visit_id = visit.id
            invoice.source_module = invoice.source_module or "billing"
        for index, item in handoff_items:
            module = self._normalize_module(item.source_module)
            order = OPDVisitOrder(
                visit_id=visit.id,
                order_type="prescription" if module == "pharmacy" else "investigation",
                service_area=None if module == "pharmacy" else module,
                item_name=item.source_label or "Billing item",
                room_number=invoice.items[index].room_number if index < len(invoice.items) else None,
                instructions=self._build_order_instruction(invoice.invoice_number, invoice.items[index].room_number if index < len(invoice.items) else None),
                quantity=item.quantity,
                status="pending",
                created_by=actor.id,
                updated_by=actor.id,
            )
            self.opd_repository.create_order(order)
            # Create domain records for lab/radiology
            if module == "laboratory":
                lab_order = LabOrder(
                    branch_id=visit.branch_id,
                    patient_id=visit.patient_id,
                    visit_id=visit.id,
                    order_number=f"LAB-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
                    status="pending",
                    created_by=actor.id,
                    updated_by=actor.id,
                )
                self.db.add(lab_order)
                self.db.flush()
                lab_item = LabOrderItem(
                    order_id=lab_order.id,
                    test_name=order.item_name,
                    quantity=order.quantity,
                    created_by=actor.id,
                    updated_by=actor.id,
                )
                self.db.add(lab_item)
                order.lab_order_id = lab_order.id
            elif module == "radiology":
                rad_order = RadiologyOrder(
                    branch_id=visit.branch_id,
                    patient_id=visit.patient_id,
                    visit_id=visit.id,
                    order_number=f"RAD-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
                    study_description=order.item_name,
                    status="pending",
                    created_by=actor.id,
                    updated_by=actor.id,
                )
                self.db.add(rad_order)
                self.db.flush()
                order.radiology_order_id = rad_order.id
            item.source_opd_visit_order_id = order.id
            if index < len(invoice.items):
                invoice.items[index].source_opd_visit_order_id = order.id

    def _ensure_module_records_for_invoice_items(self, invoice: BillingInvoice, actor: User) -> None:
        for item in invoice.items:
            if not item.source_opd_visit_order_id:
                continue
            order = self.db.get(OPDVisitOrder, item.source_opd_visit_order_id)
            if not order:
                continue
            module = self._normalize_module(item.source_module or order.service_area)
            from app.core.licensing import domain_allowed
            if not domain_allowed(self.db, module):
                continue
            if module == "laboratory" and not order.lab_order_id:
                lab_order = LabOrder(
                    branch_id=invoice.branch_id,
                    patient_id=invoice.patient_id,
                    visit_id=order.visit_id,
                    order_number=f"LAB-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
                    status="pending",
                    created_by=actor.id,
                    updated_by=actor.id,
                )
                self.db.add(lab_order)
                self.db.flush()
                self.db.add(
                    LabOrderItem(
                        order_id=lab_order.id,
                        test_name=order.item_name or item.service_name,
                        quantity=order.quantity or item.quantity,
                        created_by=actor.id,
                        updated_by=actor.id,
                    )
                )
                order.lab_order_id = lab_order.id
            elif module == "radiology" and not order.radiology_order_id:
                rad_order = RadiologyOrder(
                    branch_id=invoice.branch_id,
                    patient_id=invoice.patient_id,
                    visit_id=order.visit_id,
                    order_number=f"RAD-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8].upper()}",
                    study_description=order.item_name or item.service_name,
                    status="pending",
                    created_by=actor.id,
                    updated_by=actor.id,
                )
                self.db.add(rad_order)
                self.db.flush()
                order.radiology_order_id = rad_order.id
            elif module == "pharmacy":
                existing_dispense = self.db.scalar(
                    select(PharmacyDispense).where(
                        PharmacyDispense.source_visit_order_id == order.id,
                        PharmacyDispense.is_active.is_(True),
                    )
                )
                if existing_dispense:
                    existing_dispense.billing_invoice_id = invoice.id
                    existing_dispense.billing_invoice_item_id = item.id
                    existing_dispense.updated_by = actor.id
                else:
                    dispense = PharmacyDispense(
                        patient_id=invoice.patient_id,
                        branch_id=invoice.branch_id,
                        billing_invoice_id=invoice.id,
                        billing_invoice_item_id=item.id,
                        source_visit_id=order.visit_id,
                        source_visit_order_id=order.id,
                        prescription_ref=invoice.invoice_number,
                        medicine_name=order.item_name or item.service_name,
                        requested_quantity=order.quantity or item.quantity,
                        quantity=item.quantity if invoice.billing_stage == "opd_orders" else (order.quantity or item.quantity),
                        unit_price=item.unit_price,
                        total_price=item.line_total,
                        status="pending",
                        note=f"Auto-created from invoice {invoice.invoice_number}",
                        dispensed_by_user_id=actor.id,
                        created_by=actor.id,
                        updated_by=actor.id,
                    )
                    self.db.add(dispense)

    @staticmethod
    def _normalize_module(value: str | None) -> str:
        normalized = (value or "").strip().lower()
        if normalized == "lab":
            return "laboratory"
        if normalized in {"medicine", "medicines"}:
            return "pharmacy"
        if normalized == "ipd_bed_charge":
            return "ipd"
        return normalized


    def _service_allows_discount(self, service_id: UUID | None, actor: User) -> bool:
        if not service_id:
            return True
        config = self.repository.get_item_config(service_id, actor.branch_id)
        return config is None or config.discount_allowed

    def _invoice_discount(self, eligible: Decimal, percentage: Decimal, amount: Decimal | None) -> tuple[Decimal, Decimal]:
        if eligible <= 0 and (percentage or amount):
            raise AppException(400, "billing_discount_not_allowed", "No balance is eligible for an invoice discount.")
        if amount and amount > eligible:
            raise AppException(400, "billing_discount_exceeds_amount", f"Invoice discount cannot exceed the eligible amount of BDT {eligible:.2f}")
        return self._discount_of(eligible, percentage, amount)

    def _discount_of(self, gross: Decimal, percentage: Decimal, amount: Decimal | None) -> tuple[Decimal, Decimal]:
        """Discount in Taka and its percentage of the gross, from either a percentage or a flat amount (never both)."""
        percentage = Decimal(percentage or 0)
        if amount is not None and Decimal(amount) > 0:
            if percentage > 0:
                raise AppException(422, "billing_discount_ambiguous", "Give the discount as a percentage or as a Taka amount, not both")
            discount = self._money(Decimal(amount))
            if discount > self._money(gross):
                raise AppException(400, "billing_discount_exceeds_amount", "Discount cannot be more than the amount it is taken from")
            return discount, (self._money(discount * Decimal("100") / gross) if gross else Decimal("0.00"))
        return self._money(gross * percentage / Decimal("100")), self._money(percentage)

    def _build_preview(self, discount_percentage: Decimal, items, branch_id: UUID | None, carried: dict | None = None, discount_amount: Decimal | None = None) -> BillingInvoicePreview:
        carried = carried or {}
        settings = self._get_settings_by_branch(branch_id)
        configs = {
            config.id: config
            for config in self.repository.list_item_configs_by_ids([item.billing_service_id for item in items if item.billing_service_id], branch_id)
        }
        if len(configs) != len({item.billing_service_id for item in items}):
            raise AppException(400, "billing_service_not_found", "One or more billing services could not be found")

        sub_total = Decimal("0.00")
        eligible_total = Decimal("0.00")
        item_discount_amount = Decimal("0.00")
        referred_doctor_amount = Decimal("0.00")
        for index, item in enumerate(items):
            config = configs[item.billing_service_id]
            if index in carried:
                # Interim lines keep the price and discount they were billed and approved at.
                frozen = carried[index]
                sub_total += frozen["net"]
                if config.discount_allowed:
                    eligible_total += frozen["net"]
                item_discount_amount += frozen["gross"] - frozen["net"]
                referred_doctor_amount += self._money(frozen["net"] * frozen["prior"].doctor_share_percentage / Decimal("100"))
                continue
            item_discount_cap = config.max_discount_percentage if config.max_discount_percentage is not None else settings.max_item_discount_percentage
            gross_line_total = self._line_price(item, config) * item.quantity
            line_discount_amount, line_discount_percentage = self._discount_of(gross_line_total, item.discount_percentage, item.discount_amount)
            if not config.discount_allowed and line_discount_amount > 0:
                raise AppException(400, "billing_discount_not_allowed", f"{config.service_name} has a fixed price and does not allow discounts")
            if line_discount_percentage > item_discount_cap:
                raise AppException(
                    400,
                    "billing_item_discount_limit_exceeded",
                    f"{config.service_name} discount cannot exceed {item_discount_cap}%",
                )
            item_discount_amount_cap = config.max_discount_amount if config.max_discount_amount is not None else settings.max_item_discount_amount
            if item_discount_amount_cap is not None and line_discount_amount > item_discount_amount_cap:
                raise AppException(
                    400,
                    "billing_item_discount_amount_limit_exceeded",
                    f"{config.service_name} discount amount cannot exceed {item_discount_amount_cap}",
                )
            net_line_total = self._money(gross_line_total - line_discount_amount)
            sub_total += net_line_total
            if config.discount_allowed:
                eligible_total += net_line_total
            item_discount_amount += line_discount_amount
            referred_doctor_amount += self._money(net_line_total * config.doctor_share_percentage / Decimal("100"))

        sub_total = self._money(sub_total)
        item_discount_amount = self._money(item_discount_amount)
        invoice_discount_amount, discount_percentage = self._invoice_discount(eligible_total, discount_percentage, discount_amount)
        if discount_percentage > settings.max_invoice_discount_percentage:
            raise AppException(
                400,
                "billing_invoice_discount_limit_exceeded",
                f"Invoice discount cannot exceed {settings.max_invoice_discount_percentage}%",
            )
        if settings.max_invoice_discount_amount is not None and invoice_discount_amount > settings.max_invoice_discount_amount:
            raise AppException(
                400,
                "billing_invoice_discount_amount_limit_exceeded",
                f"Invoice discount amount cannot exceed {settings.max_invoice_discount_amount}",
            )
        discount_amount = self._money(item_discount_amount + invoice_discount_amount)
        total_amount = self._money(sub_total - invoice_discount_amount)
        referred_doctor_amount = self._money(referred_doctor_amount)
        return BillingInvoicePreview(
            sub_total=sub_total,
            item_discount_amount=item_discount_amount,
            discount_percentage=self._money(discount_percentage),
            invoice_discount_amount=invoice_discount_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            referred_doctor_amount=referred_doctor_amount,
        )

    def _get_or_create_settings(self, actor: User) -> BillingSetting:
        settings = self.repository.get_settings(actor.branch_id)
        if settings:
            return settings
        settings = BillingSetting(
            branch_id=actor.branch_id,
            max_item_discount_percentage=Decimal("100.00"),
            max_item_discount_amount=None,
            max_invoice_discount_percentage=Decimal("100.00"),
            max_invoice_discount_amount=None,
            default_referral_percentage=Decimal("0.00"),
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_settings(settings)
        self.db.flush()
        return settings

    def _get_settings_by_branch(self, branch_id: UUID | None) -> BillingSetting:
        settings = self.repository.get_settings(branch_id)
        if settings:
            return settings
        return BillingSetting(
            branch_id=branch_id,
            max_item_discount_percentage=Decimal("100.00"),
            max_item_discount_amount=None,
            max_invoice_discount_percentage=Decimal("100.00"),
            max_invoice_discount_amount=None,
            default_referral_percentage=Decimal("0.00"),
        )

    def _build_order_instruction(self, invoice_number: str, room_number: str | None) -> str:
        parts = [f"Generated from billing invoice {invoice_number}"]
        if room_number:
            parts.append(f"Room {room_number}")
        return " · ".join(parts)

    def _sync_services_from_modules(self, actor: User) -> None:
        branch_id = actor.branch_id
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": "billing-catalog:" + str(branch_id)})
        default_referral = self._get_settings_by_branch(branch_id).default_referral_percentage

        room_lookup = {(room.branch_id, room.room_number.casefold()): room.room_number
                       for room in self.db.scalars(select(DoctorRoom))}
        doctor_stmt = select(User).where(User.is_active.is_(True))
        if branch_id:
            doctor_stmt = doctor_stmt.where((User.branch_id == branch_id) | (User.branch_id.is_(None)))
        for doctor in self.db.scalars(doctor_stmt).all():
            if not any(role.is_doctor_role and role.is_active for role in doctor.roles):
                continue
            chamber = (doctor.opd_prescription_header_chamber or "").strip().casefold().removeprefix("room ")
            doctor_room = room_lookup.get((doctor.branch_id, chamber))
            consult_source_id = uuid5(NAMESPACE_DNS, f"opd:{doctor.id}:consult")
            followup_source_id = uuid5(NAMESPACE_DNS, f"opd:{doctor.id}:followup")
            # Keep doctor-specific catalog identities even for a free consultation.
            # Use the configured fee verbatim; never substitute a fallback charge.
            consult_fee = Decimal(doctor.opd_consultation_fee or Decimal("0"))
            followup_fee = Decimal(doctor.opd_follow_up_fee or Decimal("0"))
            self._upsert_item_config(
                actor=actor,
                source_module="opd",
                source_entity_id=consult_source_id,
                service_code=f"OPD-CONS-{doctor.username.upper()}",
                service_name=f"OPD Consultation · {doctor.full_name}",
                unit_price=consult_fee,
                room_number=doctor_room,
                instruction="OPD visit consultation fee",
                default_referral=default_referral,
            )
            self._upsert_item_config(
                actor=actor,
                source_module="opd",
                source_entity_id=followup_source_id,
                service_code=f"OPD-FOLLOWUP-{doctor.username.upper()}",
                service_name=f"OPD Follow-up · {doctor.full_name}",
                unit_price=followup_fee,
                room_number=doctor_room,
                instruction="OPD follow-up visit fee",
                default_referral=default_referral,
            )

        med_stmt = select(PharmacyMedicine).where(PharmacyMedicine.is_active.is_(True))
        if branch_id:
            med_stmt = med_stmt.where((PharmacyMedicine.branch_id == branch_id) | (PharmacyMedicine.branch_id.is_(None)))
        for medicine in self.db.scalars(med_stmt).all():
            self._upsert_item_config(
                actor=actor,
                source_module="pharmacy",
                source_entity_id=medicine.id,
                service_code=medicine.sku or medicine.barcode or f"MED-{str(medicine.id)[:8]}",
                service_name=medicine.name,
                unit_price=medicine.sale_price,
                room_number=None,
                instruction=medicine.description or f"Pharmacy medicine · {medicine.generic.name if medicine.generic else ''}",
                default_referral=default_referral,
            )

        inv_stmt = select(PharmacyInvestigationSetting).where(PharmacyInvestigationSetting.is_active.is_(True))
        if branch_id:
            inv_stmt = inv_stmt.where((PharmacyInvestigationSetting.branch_id == branch_id) | (PharmacyInvestigationSetting.branch_id.is_(None)))
        # A diagnostic catalogue can contain thousands of rows. Resolve its links
        # in one branch-scoped query and flush changes together.
        linked = select(BillingItemConfig).where(BillingItemConfig.source_module.in_(("laboratory", "radiology")))
        if branch_id:
            linked = linked.where((BillingItemConfig.branch_id == branch_id) | BillingItemConfig.branch_id.is_(None))
        existing_tests = {(row.source_module, row.source_entity_id): row for row in self.db.scalars(linked)}
        for setting in self.db.scalars(inv_stmt).all():
            module = self._normalize_module(setting.service_area)
            existing = existing_tests.get((module, setting.id))
            instruction = setting.description or f"{setting.service_area.title()} · {setting.category_name}"
            if existing:
                self._update_catalog_item(existing, actor, setting.code, setting.test_name, setting.fee, setting.room_number, instruction)
                continue
            self._upsert_item_config(
                actor=actor,
                source_module=module,
                source_entity_id=setting.id,
                service_code=setting.code,
                service_name=setting.test_name,
                unit_price=setting.fee,
                room_number=setting.room_number,
                instruction=instruction,
                default_referral=default_referral,
            )

        bed_stmt = select(IPDBed).where(IPDBed.is_active.is_(True))
        if branch_id:
            bed_stmt = bed_stmt.where((IPDBed.branch_id == branch_id) | (IPDBed.branch_id.is_(None)))
        for bed in self.db.scalars(bed_stmt).all():
            self._upsert_item_config(
                actor=actor,
                source_module="ipd",
                source_entity_id=bed.id,
                service_code=bed.bed_number,
                service_name=f"IPD Bed {bed.ward_name} {bed.bed_number}",
                unit_price=bed.daily_rate,
                room_number=bed.bed_number,
                instruction=bed.note or f"IPD {bed.bed_type} bed charge",
                default_referral=default_referral,
            )

        item_stmt = select(InventoryItem).where(InventoryItem.is_active.is_(True))
        if branch_id:
            item_stmt = item_stmt.where((InventoryItem.branch_id == branch_id) | (InventoryItem.branch_id.is_(None)))
        for inv in self.db.scalars(item_stmt).all():
            self._upsert_item_config(
                actor=actor,
                source_module="inventory",
                source_entity_id=inv.id,
                service_code=inv.item_code or inv.barcode or f"INV-{str(inv.id)[:8]}",
                service_name=inv.name,
                unit_price=Decimal(inv.stock_value / inv.stock_quantity) if inv.stock_quantity and inv.stock_quantity > 0 else Decimal("0.00"),
                room_number=inv.storage_location,
                instruction=inv.description or f"Inventory {inv.item_type}",
                default_referral=default_referral,
            )

        meal_stmt = select(CateringMealPlan).where(CateringMealPlan.is_active.is_(True))
        if branch_id:
            meal_stmt = meal_stmt.where((CateringMealPlan.branch_id == branch_id) | (CateringMealPlan.branch_id.is_(None)))
        for meal in self.db.scalars(meal_stmt).all():
            self._upsert_item_config(
                actor=actor,
                source_module="catering",
                source_entity_id=meal.id,
                service_code=f"CATERING-{meal.id}",
                service_name=f"Catering · {meal.name}",
                unit_price=meal.billable_amount,
                room_number=None,
                instruction=meal.description or f"Catering meal plan · {meal.meal_type}",
                default_referral=default_referral,
            )

        legacy_opd = self.db.scalars(
            select(BillingItemConfig).where(
                BillingItemConfig.service_code.in_(["OPD-CONS-GEN", "OPD-FOLLOWUP"])
            )
        ).all()
        for item in legacy_opd:
            item.is_active = False
            item.updated_by = actor.id

        self.db.flush()

    def _upsert_item_config(
        self,
        *,
        actor: User,
        source_module: str,
        source_entity_id: UUID,
        service_code: str,
        service_name: str,
        unit_price: Decimal,
        room_number: str | None,
        instruction: str | None,
        default_referral: Decimal,
    ) -> BillingItemConfig:
        config = self.repository.find_item_config_by_source(source_module, source_entity_id, actor.branch_id)
        if not config:
            config = BillingItemConfig(
                branch_id=actor.branch_id,
                source_module=source_module,
                source_entity_id=source_entity_id,
                service_code=service_code,
                service_name=service_name,
                unit_price=self._money(unit_price),
                room_number=room_number,
                doctor_share_percentage=default_referral,
                billing_instruction=instruction,
                created_by=actor.id,
                updated_by=actor.id,
            )
            self.repository.create_item_config(config)
            return config
        self._update_catalog_item(config, actor, service_code, service_name, unit_price, room_number, instruction)
        self.db.flush()
        return config

    def _update_catalog_item(self, config: BillingItemConfig, actor: User, code: str, name: str,
                             price: Decimal, room: str | None, instruction: str | None) -> None:
        values = (code, name, self._money(price), room, config.billing_instruction or instruction)
        if (config.service_code, config.service_name, config.unit_price, config.room_number, config.billing_instruction) != values:
            config.service_code, config.service_name, config.unit_price, config.room_number, config.billing_instruction = values
            config.updated_by = actor.id

    def _money(self, value: Decimal) -> Decimal:
        return Decimal(str(value)).quantize(TWOPLACES, rounding=ROUND_HALF_UP)

    def _carried_lines(self, items, actor: User, admission_id: UUID | None = None) -> dict[int, dict]:
        """Resolve interim lines carried onto a final bill, keyed by position in the request."""
        carried: dict[int, dict] = {}
        seen: set[UUID] = set()
        for index, item in enumerate(items):
            if not item.carry_forward_item_id:
                continue
            if item.carry_forward_item_id in seen:
                raise AppException(422, "billing_carry_duplicate", "An interim line can be carried forward only once")
            seen.add(item.carry_forward_item_id)
            prior = self.db.get(BillingInvoiceItem, item.carry_forward_item_id)
            invoice = prior.invoice if prior else None
            if (not invoice or invoice.billing_stage != "ipd_interim" or invoice.status != "posted" or not invoice.is_active
                    or (admission_id and invoice.source_ipd_admission_id != admission_id)):
                raise AppException(422, "billing_carry_invalid", "The carried-forward line must come from an open interim bill of this admission")
            if actor.branch_id and invoice.branch_id != actor.branch_id:
                raise AppException(403, "billing_branch_scope", "The carried-forward line belongs to another branch")
            remaining = Decimal(prior.quantity) - self._returned_quantities(invoice).get(str(prior.id), Decimal("0"))
            if item.quantity > remaining:
                raise AppException(422, "billing_carry_quantity", f"Only {remaining} of {prior.service_name} remains to carry forward")
            net_line = self._net_line_amounts(invoice)[prior.id]
            carried[index] = {
                "prior": prior,
                "quantity": item.quantity,
                "gross": self._money(prior.unit_price * item.quantity),
                "net": self._money(net_line * item.quantity / prior.quantity),
            }
        return carried

    def _ensure_complete_carry_forward(self, prior_invoices, items, carried: dict[int, dict]) -> None:
        """A final bill replaces its interim bills, so it must carry every outstanding interim line."""
        expected: dict[UUID, Decimal] = {}
        for invoice in prior_invoices:
            if invoice.billing_stage != "ipd_interim":
                continue
            returned = self._returned_quantities(invoice)
            for prior in invoice.items:
                remaining = Decimal(prior.quantity) - returned.get(str(prior.id), Decimal("0"))
                if remaining > 0:
                    expected[prior.id] = remaining
        given = {frozen["prior"].id: frozen["quantity"] for frozen in carried.values()}
        if given != expected:
            raise AppException(422, "billing_carry_incomplete", "Reload the final draft: every interim line must be carried forward in full so billed charges are not dropped")

    @staticmethod
    def _final_discount_reason(reason: str | None, carried: dict[int, dict]) -> str | None:
        reasons = [frozen["prior"].invoice.discount_reason for frozen in carried.values() if frozen["prior"].invoice.discount_reason]
        parts = ([reason] if reason else []) + list(dict.fromkeys(reasons))
        return " · ".join(parts)[:500] or None

    def _net_line_amounts(self, invoice: BillingInvoice) -> dict[UUID, Decimal]:
        from app.utils.billing_amounts import net_line_amounts
        return net_line_amounts(invoice)

    @staticmethod
    def _returned_quantities(invoice: BillingInvoice) -> dict[str, Decimal]:
        quantities: dict[str, Decimal] = {}
        for refund in invoice.refunds:
            if refund.refund_type != "return":
                continue
            for entry in refund.return_items or []:
                key = entry["invoice_item_id"]
                quantities[key] = quantities.get(key, Decimal("0")) + Decimal(entry["quantity"])
        return quantities

    def _sync_opd_payment(self, invoice: BillingInvoice, actor: User) -> None:
        if invoice.source_ipd_admission_id and invoice.billing_stage=='ipd_final':
            admission=self.db.get(IPDAdmission,invoice.source_ipd_admission_id)
            if admission:
                admission.billing_status='cleared' if invoice.status!='void' and invoice.due_amount<=0 else 'final_billed'
                admission.updated_by=actor.id
        if not invoice.source_opd_visit_id or invoice.billing_stage != "opd":
            return
        visit = self.db.get(OPDVisit, invoice.source_opd_visit_id)
        if visit:
            visit.consultation_payment_status = invoice.payment_status if invoice.status != "void" else "unpaid"
            if invoice.paid_amount > 0:
                visit.consultation_payment_source = "hospital"
            visit.consultation_paid_at = datetime.now(UTC) if visit.consultation_payment_status == "paid" else None
            consultation_items = [item for item in invoice.items if item.source_module in {"opd", "opd_visit"} and not item.source_opd_visit_order_id]
            if consultation_items:
                fee = sum((item.unit_price * item.quantity for item in consultation_items), Decimal("0"))
                nets = self._net_line_amounts(invoice)
                visit.consultation_fee = self._money(fee)
                visit.consultation_total = self._money(sum((nets.get(item.id, Decimal(0)) for item in consultation_items), Decimal(0)))
                visit.consultation_discount = self._money(fee - visit.consultation_total)
                returned_quantities = self._returned_quantities(invoice)
                if invoice.status != "void" and all(returned_quantities.get(str(item.id), Decimal("0")) >= item.quantity for item in consultation_items):
                    # The consultation itself was returned, even if other lines on the invoice remain paid.
                    visit.consultation_payment_status = "returned"
                    visit.consultation_paid_at = None
            visit.updated_by = actor.id
            if visit.billing_serial_required:
                from app.modules.appointments.journey import AppointmentJourney
                AppointmentJourney(self.db).sync_serial(visit, actor)
            else:
                from app.modules.opd.service import OPDService
                OPDService(self.db).sync_walk_in_queue(visit, actor, commit=False)

    def _recalculate_invoice_balance(self, invoice: BillingInvoice) -> None:
        returned = sum((refund.credit_amount for refund in self.db.scalars(select(BillingRefund).where(BillingRefund.invoice_id == invoice.id, BillingRefund.refund_type == "return"))), Decimal("0"))
        invoice.due_amount = max(Decimal(0),self._money(invoice.total_amount - returned - invoice.paid_amount))
        if returned > Decimal("0.00") and invoice.total_amount - returned <= Decimal("0.00"):
            # Everything billed was returned: nothing is owed or retained, which is not the same as "paid".
            invoice.payment_status = "returned"
        elif invoice.due_amount <= Decimal("0.00"):
            invoice.payment_status = "paid"
        elif invoice.paid_amount <= Decimal("0.00"):
            invoice.payment_status = "unpaid"
        elif invoice.due_amount <= Decimal("0.00"):
            invoice.payment_status = "paid"
        else:
            invoice.payment_status = "partial"

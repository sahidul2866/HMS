from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModelMixin


class BillingService(Base, BaseModelMixin):
    __tablename__ = "billing_services"

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    service_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    doctor_share_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    max_discount_percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    max_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    room_number: Mapped[str | None] = mapped_column(String(60))

    branch = relationship("Branch")


class BillingItemConfig(Base, BaseModelMixin):
    __tablename__ = "billing_item_configs"
    __table_args__ = (UniqueConstraint("source_module", "source_entity_id", name="uq_billing_item_configs_source"),)

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    source_module: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    source_entity_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, index=True)
    billing_type_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_types.id"))
    service_code: Mapped[str] = mapped_column(String(80), nullable=False)
    service_name: Mapped[str] = mapped_column(String(180), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    urgent_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    stat_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    normal_hours: Mapped[int | None]
    urgent_hours: Mapped[int | None]
    stat_hours: Mapped[int | None]
    room_number: Mapped[str | None] = mapped_column(String(60))
    doctor_share_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    max_discount_percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    max_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    discount_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    billing_instruction: Mapped[str | None] = mapped_column(Text)

    branch = relationship("Branch")


class ReferredDoctor(Base, BaseModelMixin):
    referrer_type: Mapped[str] = mapped_column(String(30), default="external_doctor", server_default="external_doctor", nullable=False)
    __tablename__ = "referred_doctors"

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    doctor_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    specialty: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255))

    branch = relationship("Branch")
    invoices = relationship("BillingInvoice", back_populates="referred_doctor")


class BillingInvoice(Base, BaseModelMixin):
    __tablename__ = "billing_invoices"
    request_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), unique=True)
    request_hash: Mapped[str | None] = mapped_column(String(64))

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    patient_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    source_opd_visit_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("opd_visits.id"))
    source_ipd_admission_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("ipd_admissions.id"))
    source_module: Mapped[str | None] = mapped_column(String(40))
    billing_stage: Mapped[str | None] = mapped_column(String(40))
    billing_type_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_types.id"))
    billing_type_name: Mapped[str | None] = mapped_column(String(120))
    billing_department: Mapped[str | None] = mapped_column(String(120))
    discount_reason: Mapped[str | None] = mapped_column(Text)
    invoice_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    internal_referral_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    referred_doctor_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("referred_doctors.id"))
    referred_doctor_name: Mapped[str | None] = mapped_column(String(150))
    additional_referrals: Mapped[list[dict] | None] = mapped_column(JSON)
    sub_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    item_discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    invoice_discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    refunded_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    due_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    payment_status: Mapped[str] = mapped_column(String(30), nullable=False, default="unpaid")
    referred_doctor_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="posted")
    void_reason: Mapped[str | None] = mapped_column(Text)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    voided_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(Text)
    billed_by_user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    branch = relationship("Branch")
    patient = relationship("Patient")
    source_opd_visit = relationship("OPDVisit", foreign_keys=[source_opd_visit_id])
    source_ipd_admission = relationship("IPDAdmission", foreign_keys=[source_ipd_admission_id])
    internal_referral_user = relationship("User", foreign_keys=[internal_referral_user_id])
    referred_doctor = relationship("ReferredDoctor", back_populates="invoices")
    billed_by = relationship("User", foreign_keys=[billed_by_user_id], back_populates="billed_invoices")
    voided_by = relationship("User", foreign_keys=[voided_by_user_id], back_populates="voided_invoices")
    @property
    def billed_by_name(self) -> str | None:
        return self.billed_by.full_name if self.billed_by else None

    @property
    def total_in_words(self) -> str:
        from app.utils.bdt import amount_in_words
        return amount_in_words(self.total_amount)

    @property
    def due_in_words(self) -> str:
        from app.utils.bdt import amount_in_words
        return amount_in_words(self.due_amount)

    @property
    def credited_amount(self) -> Decimal:
        return sum((refund.credit_amount for refund in self.refunds if refund.refund_type == "return"), Decimal("0"))

    @property
    def net_payable_amount(self) -> Decimal:
        if self.status == "void":
            return Decimal("0")
        return max(Decimal("0"), Decimal(self.total_amount or 0) - self.credited_amount)

    @property
    def overpaid_amount(self) -> Decimal:
        """Collected money beyond what the patient owes after returns; refundable surplus."""
        returned = sum((refund.credit_amount for refund in self.refunds if refund.refund_type == "return"), Decimal("0"))
        return max(Decimal("0"), Decimal(self.paid_amount or 0) - (Decimal(self.total_amount or 0) - returned))

    items = relationship("BillingInvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("BillingPayment", back_populates="invoice", cascade="all, delete-orphan")
    refunds = relationship("BillingRefund", back_populates="invoice", cascade="all, delete-orphan")


class BillingInvoiceItem(Base, BaseModelMixin):
    financial_snapshot: Mapped[dict | None] = mapped_column(JSON)
    __tablename__ = "billing_invoice_items"
    priority: Mapped[str | None] = mapped_column(String(12))
    delivery_hours: Mapped[int | None]
    report_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    invoice_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_invoices.id"), nullable=False)
    bed_charge_date: Mapped[date | None] = mapped_column(Date())
    source_entity_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    billing_instruction: Mapped[str | None] = mapped_column(Text)
    source_opd_visit_order_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("opd_visit_orders.id"))
    source_label: Mapped[str | None] = mapped_column(String(180))
    source_module: Mapped[str | None] = mapped_column(String(40))
    billing_type_name: Mapped[str | None] = mapped_column(String(120))
    billing_department: Mapped[str | None] = mapped_column(String(120))
    service_name: Mapped[str] = mapped_column(String(150), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    max_discount_percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    max_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    room_number: Mapped[str | None] = mapped_column(String(60))
    doctor_share_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    doctor_share_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)

    @property
    def net_amount(self) -> Decimal:
        from app.utils.billing_amounts import net_line_amounts
        return net_line_amounts(self.invoice).get(self.id, Decimal("0"))

    @property
    def returnable_quantity(self) -> Decimal:
        returned = sum((Decimal(line["quantity"]) for refund in self.invoice.refunds
                        if refund.refund_type == "return" for line in refund.return_items or []
                        if line["invoice_item_id"] == str(self.id)), Decimal("0"))
        return max(Decimal("0"), self.quantity - returned)

    invoice = relationship("BillingInvoice", back_populates="items")
    source_opd_visit_order = relationship("OPDVisitOrder", foreign_keys=[source_opd_visit_order_id])
    item_links = relationship("BillingItemLink", back_populates="invoice_item", cascade="all, delete-orphan")


class BillingPayment(Base, BaseModelMixin):
    advance_payment_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("advance_payments.id"))
    __tablename__ = "billing_payments"
    request_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), unique=True)
    request_hash: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="settled", server_default="settled", nullable=False)
    payment_details: Mapped[dict | None] = mapped_column(JSON)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    invoice_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_invoices.id"), nullable=False)
    patient_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    receipt_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False, default="cash")
    # Mobile banking provider (bKash, Nagad, Rocket...) and the TrxID / card approval / bank reference given by the payer.
    payment_provider: Mapped[str | None] = mapped_column(String(30))
    reference_number: Mapped[str | None] = mapped_column(String(80))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    collected_by_user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    @property
    def amount_in_words(self) -> str:
        from app.utils.bdt import amount_in_words
        return amount_in_words(self.amount)

    invoice = relationship("BillingInvoice", back_populates="payments")
    patient = relationship("Patient")
    branch = relationship("Branch")
    collected_by = relationship("User", foreign_keys=[collected_by_user_id])
    refunds = relationship("BillingRefund", back_populates="payment")


class BillingRefund(Base, BaseModelMixin):
    __tablename__ = "billing_refunds"

    invoice_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_invoices.id"), nullable=False)
    payment_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_payments.id"))
    patient_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    refund_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False, default="cash", server_default="cash")
    refund_type: Mapped[str] = mapped_column(String(30), nullable=False, default="refund")
    return_items: Mapped[list[dict] | None] = mapped_column(JSON)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    refunded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    refunded_by_user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    invoice = relationship("BillingInvoice", back_populates="refunds")
    payment = relationship("BillingPayment", back_populates="refunds")
    patient = relationship("Patient")
    branch = relationship("Branch")
    refunded_by = relationship("User", foreign_keys=[refunded_by_user_id])

    @property
    def credit_amount(self) -> Decimal:
        """Charge cancelled, distinct from actual money paid out in amount.

        Existing return snapshots already contain the per-line credit. Older records
        without those snapshots retain their historical amount as the credit.
        """
        if self.refund_type not in {"return", "carried_return"}:
            return Decimal("0.00")
        if self.return_items and all("return_amount" in item for item in self.return_items):
            return sum((Decimal(item["return_amount"]) for item in self.return_items), Decimal("0.00"))
        return Decimal(self.amount or 0)

    @property
    def refunded_by_name(self) -> str | None:
        return self.refunded_by.full_name if self.refunded_by else None


class BillingSetting(Base, BaseModelMixin):
    __tablename__ = "billing_settings"
    __table_args__ = (UniqueConstraint("branch_id", name="uq_billing_settings_branch_id"),)

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    max_item_discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=100)
    max_item_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    max_invoice_discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=100)
    max_invoice_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    default_referral_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)

    branch = relationship("Branch")


class BillingType(Base, BaseModelMixin):
    __tablename__ = "billing_types"
    __table_args__ = (UniqueConstraint("branch_id", "code", name="uq_billing_types_branch_code"),)
    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)


class BillingEvent(Base, BaseModelMixin):
    """Append-only financial snapshots; historical values survive later corrections."""
    __tablename__ = "billing_events"
    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    invoice_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_invoices.id"), index=True)
    actor_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)


class BillingCashHandover(Base, BaseModelMixin):
    __tablename__ = "billing_cash_handovers"
    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    number: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    collector_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    receiver_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    declared_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    variance: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="submitted")
    note: Mapped[str] = mapped_column(Text, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acceptance_note: Mapped[str | None] = mapped_column(Text)


class BillingCashHandoverEntry(Base, BaseModelMixin):
    __tablename__ = "billing_cash_handover_entries"
    handover_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_cash_handovers.id"), nullable=False)
    payment_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_payments.id"), unique=True)
    refund_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_refunds.id"), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class BillingReportSnapshot(Base, BaseModelMixin):
    __tablename__ = "billing_report_snapshots"
    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    actor_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    filters: Mapped[dict] = mapped_column(JSON, nullable=False)
    statistics: Mapped[dict] = mapped_column(JSON, nullable=False)

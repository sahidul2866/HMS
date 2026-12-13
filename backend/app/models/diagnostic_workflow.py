from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModelMixin


class DiagnosticSample(Base, BaseModelMixin):
    __tablename__ = "diagnostic_samples"
    __table_args__ = (UniqueConstraint("sample_barcode", name="uq_diagnostic_samples_sample_barcode"),)

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    patient_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    visit_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("opd_visits.id"))
    lab_order_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("lab_orders.id"), nullable=True)
    lab_order_item_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("lab_order_items.id"), nullable=True)
    legacy_order_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("opd_visit_orders.id"), nullable=True, index=True)
    specimen_type: Mapped[str] = mapped_column(String(60), nullable=False)
    sample_barcode: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    destination: Mapped[str | None] = mapped_column(String(120))
    container_type: Mapped[str | None] = mapped_column(String(80))
    collection_site: Mapped[str | None] = mapped_column(String(120))
    fasting_status: Mapped[str | None] = mapped_column(String(30))
    patient_origin: Mapped[str | None] = mapped_column(String(30))
    ward_cabin: Mapped[str | None] = mapped_column(String(120))
    collection_phase: Mapped[str | None] = mapped_column(String(40))
    phase_interval_minutes: Mapped[int | None] = mapped_column(Integer)
    scheduled_collection_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    repeat_reason: Mapped[str | None] = mapped_column(String(80))
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejected_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="collected")
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    collected_by_user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    handed_over_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    handed_over_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(Text)

    branch = relationship("Branch")
    patient = relationship("Patient")
    visit = relationship("OPDVisit")
    lab_order = relationship("LabOrder")
    lab_order_item = relationship("LabOrderItem")
    collected_by = relationship("User", foreign_keys=[collected_by_user_id])
    handed_over_by = relationship("User", foreign_keys=[handed_over_by_user_id])
    rejected_by = relationship("User", foreign_keys=[rejected_by_user_id])
    received_by = relationship("User", foreign_keys=[received_by_user_id])


class ReportDelivery(Base, BaseModelMixin):
    __tablename__ = "report_deliveries"

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    patient_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    invoice_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("billing_invoices.id"), nullable=True)
    lab_order_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("lab_orders.id"))
    radiology_order_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("radiology_orders.id"))
    report_number: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    report_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ready")
    delivered_to: Mapped[str | None] = mapped_column(String(180))
    receiver_relation: Mapped[str | None] = mapped_column(String(80))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    envelope_label_printed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)

    branch = relationship("Branch")
    patient = relationship("Patient")
    invoice = relationship("BillingInvoice")
    lab_order = relationship("LabOrder")
    radiology_order = relationship("RadiologyOrder")
    delivered_by = relationship("User", foreign_keys=[delivered_by_user_id])

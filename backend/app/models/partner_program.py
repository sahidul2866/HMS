from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModelMixin


class PartnerProgram(Base, BaseModelMixin):
    __tablename__ = "partner_programs"
    __table_args__ = (UniqueConstraint("branch_id", "code", name="uq_partner_programs_branch_code"),)

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    code: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    partner_type: Mapped[str] = mapped_column(String(40), nullable=False)
    organization_name: Mapped[str | None] = mapped_column(String(180))
    staff_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    description: Mapped[str | None] = mapped_column(Text)
    contract_attachment_reference: Mapped[str | None] = mapped_column(String(500))
    discount_type: Mapped[str] = mapped_column(String(20), nullable=False, default="percentage")
    discount_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    service_scope: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    service_policies: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    evidence_types: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    approval_required: Mapped[bool] = mapped_column(default=True, nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_until: Mapped[date | None] = mapped_column(Date)

    enrollments = relationship("PatientPartnerEnrollment", back_populates="partner_program")


class PatientPartnerEnrollment(Base, BaseModelMixin):
    __tablename__ = "patient_partner_enrollments"
    __table_args__ = (UniqueConstraint("patient_id", "partner_program_id", name="uq_patient_partner_enrollment"),)

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    patient_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False, index=True)
    partner_program_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("partner_programs.id"), nullable=False, index=True)
    member_identifier: Mapped[str | None] = mapped_column(String(80))
    relationship_type: Mapped[str | None] = mapped_column(String(40))
    evidence_type: Mapped[str | None] = mapped_column(String(40))
    evidence_reference: Mapped[str | None] = mapped_column(String(120))
    issuer_or_committee: Mapped[str | None] = mapped_column(String(180))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    verified_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)

    patient = relationship("Patient")
    partner_program = relationship("PartnerProgram", back_populates="enrollments")

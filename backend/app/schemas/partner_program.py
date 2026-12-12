from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class PartnerProgramCreate(BaseModel):
    code: str | None = Field(default=None, min_length=2, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    title: str = Field(min_length=2, max_length=180)
    partner_type: str = Field(min_length=2, max_length=40)
    organization_name: str | None = Field(default=None, max_length=180)
    staff_user_id: UUID | None = None
    description: str | None = None
    contract_attachment_reference: str | None = Field(default=None, max_length=500)
    discount_type: str = Field(default="percentage", pattern=r"^(percentage|fixed)$")
    discount_value: Decimal = Field(ge=0)
    service_scope: list[str] = Field(default_factory=lambda: ["opd_consultation"])
    service_policies: list[dict] = Field(default_factory=list)
    evidence_types: list[str] = Field(default_factory=lambda: ["member_id"])
    approval_required: bool = True
    valid_from: date | None = None
    valid_until: date | None = None

    @model_validator(mode="after")
    def validate_discount(self):
        if self.discount_type == "percentage" and self.discount_value > 100:
            raise ValueError("Percentage discount cannot exceed 100")
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("Valid until must be on or after valid from")
        return self


class PartnerProgramUpdate(PartnerProgramCreate):
    is_active: bool = True


class PartnerProgramRead(PartnerProgramCreate):
    id: UUID
    branch_id: UUID | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class PartnerEnrollmentCreate(BaseModel):
    partner_program_id: UUID
    member_identifier: str | None = Field(default=None, max_length=80)
    relationship_type: str | None = Field(default=None, max_length=40)
    evidence_type: str | None = Field(default=None, max_length=40)
    evidence_reference: str | None = Field(default=None, max_length=120)
    issuer_or_committee: str | None = Field(default=None, max_length=180)


class PartnerEnrollmentRead(BaseModel):
    id: UUID
    patient_id: UUID
    partner_program_id: UUID
    partner_title: str
    member_identifier: str | None = None
    relationship_type: str | None = None
    evidence_type: str | None = None
    evidence_reference: str | None = None
    issuer_or_committee: str | None = None
    status: str
    rejection_reason: str | None = None
    verified_at: datetime | None = None


class PartnerEnrollmentDecision(BaseModel):
    status: str = Field(pattern=r"^(verified|rejected)$")
    rejection_reason: str | None = Field(default=None, max_length=500)

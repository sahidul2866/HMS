from datetime import date, datetime
from uuid import UUID

from typing import Literal

from pydantic import BaseModel, Field
from app.schemas.encounter import ClinicalInvestigationWorkItemRead


class LabelDemographics(BaseModel):
    gender: str | None = None
    date_of_birth: date | None = None
    reported_age_value: int | None = None
    reported_age_unit: str | None = None


class SampleCollectionItemRead(LabelDemographics):
    id: UUID
    lab_order_id: UUID
    lab_order_item_id: UUID
    patient_id: UUID
    patient_number: str
    patient_name: str
    order_number: str
    test_name: str
    specimen_type: str
    sample_barcode: str | None = None
    destination: str | None = None
    status: str
    collected_at: datetime | None = None
    handed_over_at: datetime | None = None
    received_at: datetime | None = None
    container_type: str | None = None
    collection_site: str | None = None
    fasting_status: str | None = None
    patient_origin: str | None = None
    ward_cabin: str | None = None
    collection_phase: str | None = None
    phase_interval_minutes: int | None = None
    scheduled_collection_at: datetime | None = None
    repeat_reason: str | None = None
    can_collect: bool = False
    can_handover: bool = False
    can_reprint: bool = False
    source_type: str = "laboratory"

    model_config = {"from_attributes": True}


class SampleCollectionCreate(BaseModel):
    lab_order_item_id: UUID
    specimen_type: str = Field(min_length=2, max_length=60)
    destination: str | None = Field(default=None, max_length=120)
    container_type: str | None = Field(default=None, max_length=80)
    collection_site: str | None = Field(default=None, max_length=120)
    fasting_status: Literal["before_fasting", "after_fasting", "random", "unknown"] = "unknown"
    patient_origin: Literal["ipd", "opd", "ward", "cabin", "external_walk_in"] = "opd"
    ward_cabin: str | None = Field(default=None, max_length=120)
    collection_phase: str | None = Field(default=None, max_length=40)
    phase_interval_minutes: int | None = Field(default=None, ge=0, le=10080)
    scheduled_collection_at: datetime | None = None
    repeat_reason: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=2000)


class SampleActionCreate(BaseModel):
    action: Literal["handover", "receive", "reject"]
    reason: str | None = Field(default=None, max_length=2000)


class SamplePatientRead(LabelDemographics):
    patient_id: UUID
    patient_number: str
    patient_name: str
    mobile: str | None = None


class BilledTestRead(BaseModel):
    id: UUID
    name: str
    code: str | None
    department: str


class SampleCollectionLookupRead(SamplePatientRead):
    invoice_id: UUID | None = None
    invoice_number: str | None = None
    invoice_date: datetime | None = None
    payment_status: str | None = None
    tests: list[BilledTestRead] = Field(default_factory=list)
    scanned_label: str | None = None
    items: list[SampleCollectionItemRead]


class SampleLabelRequest(BaseModel):
    patient_id: UUID
    invoice_id: UUID
    groups: list[list[UUID]] = Field(min_length=1, max_length=250)


class SampleLabelRead(BaseModel):
    barcode: str
    tests: list[BilledTestRead]


class SampleCollectionStatsRead(BaseModel):
    total_daily_collections: int = 0
    pending_orders: int = 0
    collected: int = 0
    handed_over: int = 0
    received: int = 0


class ReportDeliveryCreate(BaseModel):
    invoice_id: UUID | None = None
    patient_id: UUID
    report_number: str = Field(min_length=2, max_length=80)
    report_type: str = Field(pattern="^(laboratory|radiology)$")
    lab_order_id: UUID | None = None
    radiology_order_id: UUID | None = None
    delivered_to: str = Field(min_length=2, max_length=180)
    receiver_relation: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=2000)


class ReportDeliveryRead(BaseModel):
    id: UUID
    invoice_id: UUID | None = None
    patient_id: UUID
    report_number: str
    report_type: str
    status: str
    delivered_to: str | None = None
    receiver_relation: str | None = None
    delivered_at: datetime | None = None
    delivered_by_user_id: UUID | None = None
    envelope_label_printed_at: datetime | None = None
    note: str | None = None

    model_config = {"from_attributes": True}


class DeliveryLookupRead(BaseModel):
    patient_id: UUID
    patient_number: str
    patient_name: str
    mobile: str | None = None
    reports: list[ClinicalInvestigationWorkItemRead]


class ReportDeliveryStatsRead(BaseModel):
    delivered_today: int = 0
    ready_reports: int = 0
    payment_due_reports: int = 0
    pending_reports: int = 0

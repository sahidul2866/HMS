from datetime import date, datetime
import re
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class AppointmentCreate(BaseModel):
    patient_id: UUID
    doctor_user_id: UUID
    appointment_at: datetime | None = None
    slot_start_at: datetime | None = None
    visit_type: Literal["new", "follow_up", "report_review"] = "new"
    reason: str | None = None
    note: str | None = None


class AppointmentRead(BaseModel):
    id: UUID
    appointment_number: str
    patient_id: UUID
    patient_name: str
    doctor_user_id: UUID
    doctor_name: str
    appointment_at: datetime
    slot_start_at: datetime | None = None
    status: str
    visit_type: str
    reason: str | None = None
    note: str | None = None


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(scheduled|confirmed|checked_in|completed|cancelled)$")


class AppointmentUpdate(BaseModel):
    doctor_user_id: UUID
    slot_start_at: datetime
    visit_type: Literal["new", "follow_up", "report_review"] = "new"
    reason: str | None = None
    note: str | None = None


class AppointmentCheckInRequest(BaseModel):
    department_name: str = Field(min_length=2, max_length=120)
    consultation_fee: float = Field(default=0, ge=0)
    chief_complaint: str | None = None
    note: str | None = None


class VitalReportRequest(BaseModel):
    """Structured M07 OPD vitals payload; legacy text remains supported by the route."""

    bp: str | None = Field(default=None, max_length=15)
    pulse: int | None = Field(default=None, ge=20, le=250)
    spo2: int | None = Field(default=None, ge=50, le=100)
    triage_level: Literal["routine", "urgent", "emergency"] | None = None
    temperature: float | None = Field(default=None, ge=20, le=120)
    temperature_unit: Literal["C", "F"] = "C"
    respiratory_rate: int | None = Field(default=None, ge=5, le=80)
    weight: float | None = Field(default=None, gt=0, le=500)
    height: float | None = Field(default=None, gt=0, le=250)
    pain_score: int | None = Field(default=None, ge=0, le=10)

    @field_validator("bp")
    @classmethod
    def validate_bp(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        match = re.fullmatch(r"\s*(\d{1,3})\s*/\s*(\d{1,3})\s*", value)
        if not match:
            raise ValueError("BP must be entered as systolic/diastolic, for example 120/80")
        systolic, diastolic = (int(part) for part in match.groups())
        if not 30 <= systolic <= 300 or not 20 <= diastolic <= 200:
            raise ValueError("BP is outside the supported range")
        return f"{systolic}/{diastolic}"

    @model_validator(mode="after")
    def validate_temperature(self):
        if self.temperature is not None:
            lower, upper = (25, 45) if self.temperature_unit == "C" else (77, 113)
            if not lower <= self.temperature <= upper:
                raise ValueError(f"Temperature must be between {lower} and {upper}°{self.temperature_unit}")
        return self

    def abnormal_flag(self) -> bool:
        systolic = diastolic = None
        if self.bp:
            systolic, diastolic = (int(part) for part in self.bp.split("/"))
        temperature_abnormal = False
        if self.temperature is not None:
            celsius = self.temperature if self.temperature_unit == "C" else (self.temperature - 32) * 5 / 9
            temperature_abnormal = celsius < 35 or celsius > 38.5
        return any((
            self.triage_level in {"urgent", "emergency"},
            self.pulse is not None and (self.pulse < 50 or self.pulse > 120),
            systolic is not None and (systolic < 90 or systolic > 180),
            diastolic is not None and (diastolic < 60 or diastolic > 120),
            self.spo2 is not None and self.spo2 < 92,
            temperature_abnormal,
            self.pain_score is not None and self.pain_score >= 7,
        ))

    def as_text(self) -> str:
        values = []
        if self.bp:
            values.append(f"BP: {self.bp} mmHg")
        if self.pulse is not None:
            values.append(f"Pulse: {self.pulse} bpm")
        if self.spo2 is not None:
            values.append(f"SpO2: {self.spo2}%")
        if self.temperature is not None:
            values.append(f"Temperature: {self.temperature:g}°{self.temperature_unit}")
        if self.respiratory_rate is not None:
            values.append(f"Respiratory rate: {self.respiratory_rate}/min")
        if self.weight is not None:
            values.append(f"Weight: {self.weight:g} kg")
        if self.height is not None:
            values.append(f"Height: {self.height:g} cm")
        if self.pain_score is not None:
            values.append(f"Pain score: {self.pain_score}/10")
        if self.triage_level:
            values.append(f"Triage: {self.triage_level.title()}")
        if not values:
            return "No vital values recorded | Abnormal flag: No"
        values.append(f"Abnormal flag: {'Yes' if self.abnormal_flag() else 'No'}")
        return " | ".join(values)


class DoctorOPDScheduleUpsert(BaseModel):
    doctor_user_id: UUID
    weekday: int = Field(ge=0, le=6)
    start_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    slot_duration_minutes: int = Field(default=15, ge=5, le=180)
    buffer_minutes: int = Field(default=0, ge=0, le=60)


class DoctorOPDScheduleRead(DoctorOPDScheduleUpsert):
    id: UUID

    model_config = {"from_attributes": True}


class DoctorSlotAvailability(BaseModel):
    slot_start_at: datetime
    slot_end_at: datetime
    status: str  # available|booked
    source_type: str | None = None


class DoctorSlotsResponse(BaseModel):
    doctor_user_id: UUID
    date: date
    slot_duration_minutes: int
    buffer_minutes: int
    slots: list[DoctorSlotAvailability]

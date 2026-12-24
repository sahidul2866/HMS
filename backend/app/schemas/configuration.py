from __future__ import annotations

from decimal import Decimal
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class VisitingPhysician(BaseModel):
    name: str = Field(min_length=1)
    name_bn: str | None = None
    specialty: str = Field(min_length=1)
    room: str | None = None
    hours: str | None = None
    fees: str | None = None
    consultation_fee: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    qualifications: str | None = None
    workplace: str | None = None
    phone: str | None = None


class HospitalDirectory(BaseModel):
    services: list[str]
    doctors: list[VisitingPhysician]
    notices: list[str] = Field(default_factory=list)
    unresolved_doctors: list[dict[str, Any]] = Field(default_factory=list)
    source_photos: list[dict[str, Any]] = Field(default_factory=list)


class ConfigurationProfileBase(BaseModel):
    profile_type: str = Field(min_length=2, max_length=80)
    code: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=2, max_length=180)
    description: str | None = None
    scope: str = Field(default="hospital", max_length=60)
    target_type: str | None = Field(default=None, max_length=80)
    target_id: UUID | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False
    is_active: bool = True


class ConfigurationProfileCreate(ConfigurationProfileBase):
    pass


class ConfigurationProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str | None = None
    scope: str = Field(default="hospital", max_length=60)
    target_type: str | None = Field(default=None, max_length=80)
    target_id: UUID | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False
    is_active: bool = True


class ConfigurationProfileRead(ConfigurationProfileBase):
    version: int = 1
    id: UUID
    branch_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConfigurationWorkspaceRead(BaseModel):
    profiles: list[ConfigurationProfileRead]
    counts: dict[str, int]
    demo_points: list[str]

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ModuleActivationRequest(BaseModel):
    enabled: bool
    reason: str = Field(min_length=5, max_length=2000)


class ModuleRegistryRead(BaseModel):
    id: UUID | None = None
    branch_id: UUID | None = None
    module_code: str
    module_name: str
    version: str
    enabled: bool
    activation_status: str
    requested_enabled: bool | None = None
    phase: str
    dependencies: list[str] = []
    tenant_scope: str
    branch_scope: str
    route_manifest: dict = {}
    event_manifest: dict = {}
    permission_manifest: dict = {}
    report_manifest: dict = {}
    config_schema: dict = {}
    ai_capabilities: dict = {}
    data_classification: str
    migration_version: str | None = None
    compatibility_range: str
    owner: str
    request_reason: str | None = None
    activation_requested_by: UUID | None = None
    activation_requested_at: datetime | None = None
    approved_by: UUID | None = None
    approved_at: datetime | None = None

    model_config = {"from_attributes": True}


class ModuleAvailabilityRead(BaseModel):
    module_code: str
    module_name: str
    phase: str
    enabled: bool

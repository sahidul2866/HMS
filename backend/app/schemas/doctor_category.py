from uuid import UUID

from pydantic import BaseModel, Field


class DoctorCategoryCreate(BaseModel):
    branch_id: UUID | None = None
    code: str | None = Field(default=None, min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=255)


class DoctorCategoryRead(DoctorCategoryCreate):
    id: UUID
    is_active: bool

    model_config = {"from_attributes": True}

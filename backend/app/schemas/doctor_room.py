from uuid import UUID

from pydantic import BaseModel, Field


class DoctorRoomCreate(BaseModel):
    branch_id: UUID | None = None
    room_number: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=255)


class DoctorRoomRead(DoctorRoomCreate):
    id: UUID
    code: str
    is_active: bool

    model_config = {"from_attributes": True}

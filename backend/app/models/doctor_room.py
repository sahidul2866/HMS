from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, BaseModelMixin


class DoctorRoom(Base, BaseModelMixin):
    __tablename__ = "doctor_rooms"
    __table_args__ = (
        UniqueConstraint("branch_id", "code", name="uq_doctor_rooms_branch_code"),
        UniqueConstraint("branch_id", "room_number", name="uq_doctor_rooms_branch_room_number"),
    )

    branch_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    room_number: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class HospitalLicense(Base):
    """One signed subscription per isolated hospital installation."""
    __tablename__ = 'hospital_license'
    __table_args__ = (CheckConstraint('id = 1', name='singleton'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    token: Mapped[str] = mapped_column(Text, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    activated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    activated_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)

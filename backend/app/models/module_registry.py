from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModelMixin


class ModuleRegistryEntry(Base, BaseModelMixin):
    __tablename__ = "module_registry_entries"
    __table_args__ = (UniqueConstraint("branch_id", "module_code", name="uq_module_registry_branch_code"),)

    branch_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("branches.id"))
    module_code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    module_name: Mapped[str] = mapped_column(String(180), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    activation_status: Mapped[str] = mapped_column(String(30), nullable=False, default="disabled")
    requested_enabled: Mapped[bool | None] = mapped_column(Boolean)
    phase: Mapped[str] = mapped_column(String(80), nullable=False)
    tenant_scope: Mapped[str] = mapped_column(String(80), nullable=False, default="branch")
    branch_scope: Mapped[str] = mapped_column(String(80), nullable=False, default="assigned")
    route_manifest: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    event_manifest: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    permission_manifest: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    report_manifest: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    config_schema: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ai_capabilities: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    data_classification: Mapped[str] = mapped_column(String(80), nullable=False, default="operational")
    migration_version: Mapped[str | None] = mapped_column(String(40))
    compatibility_range: Mapped[str] = mapped_column(String(80), nullable=False, default=">=1.0.0")
    owner: Mapped[str] = mapped_column(String(160), nullable=False, default="DDT IHMS")
    request_reason: Mapped[str | None] = mapped_column(Text)
    activation_requested_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    activation_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    branch = relationship("Branch")


from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.module_registry import MODULE_CATALOG, ModuleDefinition, get_module_definition
from app.models.module_registry import ModuleRegistryEntry
from app.models.user import User
from app.modules.audit.service import AuditService
from app.schemas.module_registry import ModuleAvailabilityRead, ModuleRegistryRead


class ModuleRegistryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_modules(self, actor: User) -> list[ModuleRegistryRead]:
        rows = list(
            self.db.scalars(
                select(ModuleRegistryEntry).where(
                    or_(ModuleRegistryEntry.branch_id == actor.branch_id, ModuleRegistryEntry.branch_id.is_(None))
                )
            )
        )
        by_code: dict[str, ModuleRegistryEntry] = {}
        for row in rows:
            if row.branch_id == actor.branch_id or row.module_code not in by_code:
                by_code[row.module_code] = row
        from app.modules.licensing.service import LicenseService
        license_service = LicenseService(self.db)
        allowed = license_service.entitlement() if license_service.enforced else None
        result = []
        for definition in MODULE_CATALOG:
            row = by_code.get(definition.code)
            item = self._read(definition, row)
            if allowed is not None:
                from app.core.licensing import MODULE_INCLUSIONS
                item.dependencies = sorted(MODULE_INCLUSIONS.get(definition.code, set()))
                item.enabled = definition.code in allowed and (row.enabled if row else True)
                if definition.code not in allowed:
                    item.activation_status = 'unlicensed'
            result.append(item)
        return result

    def availability(self, actor: User) -> list[ModuleAvailabilityRead]:
        return [
            ModuleAvailabilityRead(module_code=item.module_code, module_name=item.module_name, phase=item.phase, enabled=item.enabled)
            for item in self.list_modules(actor)
        ]

    def request(self, module_code: str, enabled: bool, reason: str, actor: User, context: dict[str, str | None]) -> ModuleRegistryRead:
        definition = self._definition(module_code)
        from app.modules.licensing.service import LicenseService
        if enabled:
            LicenseService(self.db).assert_module(definition.code)
        row = self._row(actor.branch_id, definition.code)
        if row is None:
            row = self._new_row(definition, actor.branch_id)
            self.db.add(row)
        if row.enabled == enabled and row.activation_status == ("active" if enabled else "disabled"):
            raise AppException(409, "module_already_in_requested_state", "Module is already in the requested state")
        row.requested_enabled = enabled
        row.activation_status = "pending"
        row.request_reason = reason
        row.activation_requested_by = actor.id
        row.activation_requested_at = datetime.now(UTC)
        row.approved_by = None
        row.approved_at = None
        self.db.flush()
        AuditService(self.db).log(actor.id, "module.activation.request", "module_registry", "module_registry_entry", str(row.id), {"module_code": definition.code, "enabled": enabled, "reason": reason}, context)
        self.db.commit()
        self.db.refresh(row)
        return self._read(definition, row)

    def approve(self, module_code: str, actor: User, context: dict[str, str | None]) -> ModuleRegistryRead:
        definition = self._definition(module_code)
        row = self._row(actor.branch_id, definition.code)
        if not row or row.activation_status != "pending" or row.requested_enabled is None:
            raise AppException(409, "module_activation_not_pending", "No pending module activation request exists")
        if row.activation_requested_by == actor.id:
            raise AppException(409, "module_two_person_rule", "A different authorized reviewer must approve this module change")
        from app.modules.licensing.service import LicenseService
        licensing = LicenseService(self.db)
        if row.requested_enabled:
            licensing.assert_module(definition.code)
        # Commercial bundle resolution already includes required infrastructure.
        # Legacy cross-department dependencies must not prevent independent
        # licensed combinations or create OPD/prescription activation cycles.
        if not licensing.enforced:
            if row.requested_enabled:
                missing = [dependency for dependency in definition.dependencies if not self.is_enabled(dependency, actor)]
                if missing:
                    raise AppException(409, "module_dependency_disabled", f"Enable dependencies first: {', '.join(missing)}")
            else:
                active_dependents = [item.code for item in MODULE_CATALOG if definition.code in item.dependencies and self.is_enabled(item.code, actor)]
                if active_dependents:
                    raise AppException(409, "module_has_active_dependents", f"Disable dependent modules first: {', '.join(active_dependents)}")
        row.enabled = bool(row.requested_enabled)
        row.activation_status = "active" if row.enabled else "disabled"
        row.approved_by = actor.id
        row.approved_at = datetime.now(UTC)
        row.updated_by = actor.id
        AuditService(self.db).log(actor.id, "module.activation.approve", "module_registry", "module_registry_entry", str(row.id), {"module_code": definition.code, "enabled": row.enabled, "reason": row.request_reason}, context)
        self.db.commit()
        self.db.refresh(row)
        return self._read(definition, row)

    def is_enabled(self, module_code: str, actor: User) -> bool:
        definition = self._definition(module_code)
        row = self._row(actor.branch_id, definition.code)
        from app.modules.licensing.service import LicenseService
        licensing = LicenseService(self.db)
        if licensing.enforced:
            return definition.code in licensing.entitlement() and (row.enabled if row else True)
        return row.enabled if row is not None else definition.default_enabled

    def _row(self, branch_id: UUID | None, module_code: str) -> ModuleRegistryEntry | None:
        stmt = select(ModuleRegistryEntry).where(ModuleRegistryEntry.module_code == module_code)
        if branch_id:
            stmt = stmt.where(or_(ModuleRegistryEntry.branch_id == branch_id, ModuleRegistryEntry.branch_id.is_(None))).order_by(ModuleRegistryEntry.branch_id.is_(None))
        else:
            stmt = stmt.where(ModuleRegistryEntry.branch_id.is_(None))
        return self.db.scalars(stmt).first()

    @staticmethod
    def _new_row(definition: ModuleDefinition, branch_id: UUID | None) -> ModuleRegistryEntry:
        return ModuleRegistryEntry(
            branch_id=branch_id,
            module_code=definition.code,
            module_name=definition.name,
            phase=definition.phase,
            # Catalog entries can be read before an INSERT applies column defaults.
            version="1.0.0",
            tenant_scope="branch",
            branch_scope="assigned",
            data_classification="operational",
            compatibility_range=">=1.0.0",
            owner="DDT IHMS",
            enabled=False,
            activation_status="disabled",
            route_manifest={"prefix": f"/{definition.code.lower()}"},
            event_manifest={"created": f"{definition.code}.created", "status_changed": f"{definition.code}.status_changed"},
            permission_manifest={"actions": ["view", "create", "update", "approve", "export"]},
            report_manifest={"worklist": True, "throughput": True, "exceptions": True},
            config_schema={"branch_scoped": True},
            ai_capabilities={"enabled": False, "assistive_only": True},
            migration_version=None,
        )

    @staticmethod
    def _read(definition: ModuleDefinition, row: ModuleRegistryEntry | None) -> ModuleRegistryRead:
        if row is None:
            row = ModuleRegistryService._new_row(definition, None)
            row.enabled = definition.default_enabled
            row.activation_status = "active" if row.enabled else "disabled"
        return ModuleRegistryRead(
            **{key: getattr(row, key) for key in ModuleRegistryRead.model_fields if key in {column.name for column in ModuleRegistryEntry.__table__.columns}},
            dependencies=list(definition.dependencies),
        )

    @staticmethod
    def _definition(module_code: str) -> ModuleDefinition:
        definition = get_module_definition(module_code)
        if not definition:
            raise AppException(404, "module_not_found", "Module is not registered in the IHMS catalog")
        return definition

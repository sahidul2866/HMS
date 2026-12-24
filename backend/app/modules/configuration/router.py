from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, get_request_context
from app.dependencies.permissions import require_any_permissions
from app.modules.configuration.service import ConfigurationService
from app.schemas.configuration import ConfigurationProfileCreate, ConfigurationProfileRead, ConfigurationProfileUpdate, ConfigurationWorkspaceRead, HospitalDirectory
from app.modules.configuration.module_service import ModuleRegistryService
from app.schemas.module_registry import ModuleActivationRequest, ModuleAvailabilityRead, ModuleRegistryRead

router = APIRouter(prefix="/configuration", tags=["configuration"])


@router.get(
    "/hospital-directory",
    response_model=HospitalDirectory | None,
    dependencies=[Depends(require_any_permissions("information.view", "billing.view"))],
)
def hospital_directory(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return ConfigurationService(db).hospital_directory(user)


@router.get("/workspace", response_model=ConfigurationWorkspaceRead, dependencies=[Depends(require_any_permissions("settings.configuration.manage", "opd.settings.manage"))])
def get_workspace(user=Depends(get_current_user), db: Session = Depends(get_db)) -> ConfigurationWorkspaceRead:
    return ConfigurationService(db).workspace(user)


@router.get("/profiles", response_model=list[ConfigurationProfileRead], dependencies=[Depends(require_any_permissions("settings.configuration.manage", "opd.settings.manage"))])
def list_profiles(
    profile_type: str | None = Query(default=None),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConfigurationProfileRead]:
    return ConfigurationService(db).list_profiles(user, profile_type=profile_type)


@router.post("/profiles", response_model=ConfigurationProfileRead, dependencies=[Depends(require_any_permissions("settings.configuration.manage", "opd.settings.manage"))])
def create_profile(payload: ConfigurationProfileCreate, user=Depends(get_current_user), db: Session = Depends(get_db)) -> ConfigurationProfileRead:
    return ConfigurationService(db).create_profile(payload, user)


@router.put("/profiles/{profile_id}", response_model=ConfigurationProfileRead, dependencies=[Depends(require_any_permissions("settings.configuration.manage", "opd.settings.manage"))])
def update_profile(profile_id: str, payload: ConfigurationProfileUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)) -> ConfigurationProfileRead:
    return ConfigurationService(db).update_profile(profile_id, payload, user)


@router.delete("/profiles/{profile_id}", dependencies=[Depends(require_any_permissions("settings.configuration.manage", "opd.settings.manage"))])
def delete_profile(profile_id: str, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, bool]:
    ConfigurationService(db).delete_profile(profile_id, user)
    return {"success": True}


@router.get("/modules/availability", response_model=list[ModuleAvailabilityRead])
def module_availability(response: Response, user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[ModuleAvailabilityRead]:
    response.headers['Cache-Control'] = 'no-store'
    return ModuleRegistryService(db).availability(user)


@router.get("/modules", response_model=list[ModuleRegistryRead], dependencies=[Depends(require_any_permissions("settings.configuration.manage"))])
def list_modules(user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[ModuleRegistryRead]:
    return ModuleRegistryService(db).list_modules(user)


@router.post("/modules/{module_code}/request", response_model=ModuleRegistryRead, dependencies=[Depends(require_any_permissions("settings.configuration.manage"))])
def request_module(module_code: str, payload: ModuleActivationRequest, context=Depends(get_request_context), user=Depends(get_current_user), db: Session = Depends(get_db)) -> ModuleRegistryRead:
    return ModuleRegistryService(db).request(module_code, payload.enabled, payload.reason, user, context)


@router.post("/modules/{module_code}/approve", response_model=ModuleRegistryRead, dependencies=[Depends(require_any_permissions("settings.configuration.manage"))])
def approve_module(module_code: str, context=Depends(get_request_context), user=Depends(get_current_user), db: Session = Depends(get_db)) -> ModuleRegistryRead:
    return ModuleRegistryService(db).approve(module_code, user, context)

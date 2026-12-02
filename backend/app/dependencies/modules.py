from collections.abc import Callable

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppException
from app.dependencies.auth import get_current_user
from app.modules.configuration.module_service import ModuleRegistryService


def require_module(module_code: str) -> Callable:
    def dependency(user=Depends(get_current_user), db: Session = Depends(get_db)):
        if not ModuleRegistryService(db).is_enabled(module_code, user):
            raise AppException(403, "module_disabled", f"{module_code} is not active for this branch")
        return user

    return dependency

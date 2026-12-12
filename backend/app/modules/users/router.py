from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, get_request_context
from app.dependencies.permissions import require_any_permissions, require_permissions
from app.modules.users.service import UsersService
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me/profile", response_model=UserRead)
def current_profile(user=Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(user, from_attributes=True)


@router.post("", response_model=UserRead, dependencies=[Depends(require_permissions("settings.user.manage"))])
def create_user(payload: UserCreate, context=Depends(get_request_context), user=Depends(get_current_user), db: Session = Depends(get_db)) -> UserRead:
    created = UsersService(db).create_user(payload, user.id, context)
    return UserRead.model_validate(created, from_attributes=True)


@router.get(
    "/doctors",
    response_model=list[UserRead],
    dependencies=[Depends(require_any_permissions("billing.view", "opd.view", "ipd.view", "information.view", "settings.user.manage"))],
)
def list_doctors(referral_only: bool = False, user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[UserRead]:
    users = UsersService(db).list_doctors(referral_only=referral_only)
    from app.modules.auth.service import AuthService
    permissions=AuthService(db).get_effective_permissions(user)
    privileged=bool({'opd.settings.manage','settings.user.manage'}.intersection(permissions))
    result=[]
    for item in users:
        row=UserRead.model_validate(item,from_attributes=True)
        if not privileged and item.id!=user.id:row.opd_signature_image=None
        result.append(row)
    return result

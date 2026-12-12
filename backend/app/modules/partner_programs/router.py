from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import require_any_permissions, require_permissions
from app.modules.partner_programs.service import PartnerProgramService
from app.schemas.partner_program import (
    PartnerEnrollmentDecision,
    PartnerEnrollmentRead,
    PartnerProgramCreate,
    PartnerProgramRead,
    PartnerProgramUpdate,
)

router = APIRouter(prefix="/partner-programs", tags=["partner-programs"])


@router.get("/active", response_model=list[PartnerProgramRead], dependencies=[Depends(require_permissions("patient.create"))])
def list_active_programs(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return PartnerProgramService(db).list_programs(user, active_only=True)


@router.get("", response_model=list[PartnerProgramRead], dependencies=[Depends(require_permissions("settings.configuration.manage"))])
def list_programs(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return PartnerProgramService(db).list_programs(user)


@router.post("", response_model=PartnerProgramRead, dependencies=[Depends(require_permissions("settings.configuration.manage"))])
def create_program(payload: PartnerProgramCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return PartnerProgramService(db).create_program(payload, user)


@router.put("/{program_id}", response_model=PartnerProgramRead, dependencies=[Depends(require_permissions("settings.configuration.manage"))])
def update_program(program_id: UUID, payload: PartnerProgramUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return PartnerProgramService(db).update_program(program_id, payload, user)


@router.get("/enrollments", response_model=list[PartnerEnrollmentRead], dependencies=[Depends(require_permissions("settings.configuration.manage"))])
def list_enrollments(status: str | None = Query(default=None), user=Depends(get_current_user), db: Session = Depends(get_db)):
    return PartnerProgramService(db).list_enrollments(user, status=status)


@router.post("/enrollments/{enrollment_id}/decision", response_model=PartnerEnrollmentRead, dependencies=[Depends(require_permissions("settings.configuration.manage"))])
def decide_enrollment(enrollment_id: UUID, payload: PartnerEnrollmentDecision, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return PartnerProgramService(db).decide_enrollment(enrollment_id, payload, user)

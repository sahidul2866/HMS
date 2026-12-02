from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import require_any_permissions, require_permissions
from app.modules.departments.service import DepartmentsService
from app.schemas.department import DepartmentCreate, DepartmentRead
from app.schemas.doctor_category import DoctorCategoryCreate, DoctorCategoryRead
from app.schemas.doctor_room import DoctorRoomCreate, DoctorRoomRead

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("", response_model=list[DepartmentRead], dependencies=[Depends(require_any_permissions("settings.department.manage", "opd.settings.manage"))])
def list_departments(db: Session = Depends(get_db)) -> list[DepartmentRead]:
    return [DepartmentRead.model_validate(item, from_attributes=True) for item in DepartmentsService(db).list_departments()]


@router.post("", response_model=DepartmentRead, dependencies=[Depends(require_permissions("settings.department.manage"))])
def create_department(payload: DepartmentCreate, user=Depends(get_current_user), db: Session = Depends(get_db)) -> DepartmentRead:
    department = DepartmentsService(db).create_department(payload, user)
    return DepartmentRead.model_validate(department, from_attributes=True)


@router.get("/doctor-categories", response_model=list[DoctorCategoryRead], dependencies=[Depends(require_any_permissions("settings.department.manage", "opd.settings.manage"))])
def list_doctor_categories(db: Session = Depends(get_db)) -> list[DoctorCategoryRead]:
    return [DoctorCategoryRead.model_validate(item, from_attributes=True) for item in DepartmentsService(db).list_doctor_categories()]


@router.post("/doctor-categories", response_model=DoctorCategoryRead, dependencies=[Depends(require_permissions("settings.department.manage"))])
def create_doctor_category(payload: DoctorCategoryCreate, user=Depends(get_current_user), db: Session = Depends(get_db)) -> DoctorCategoryRead:
    category = DepartmentsService(db).create_doctor_category(payload, user)
    return DoctorCategoryRead.model_validate(category, from_attributes=True)


@router.get("/doctor-rooms", response_model=list[DoctorRoomRead], dependencies=[Depends(require_any_permissions("settings.department.manage", "opd.settings.manage"))])
def list_doctor_rooms(db: Session = Depends(get_db)) -> list[DoctorRoomRead]:
    return [DoctorRoomRead.model_validate(item, from_attributes=True) for item in DepartmentsService(db).list_doctor_rooms()]


@router.post("/doctor-rooms", response_model=DoctorRoomRead, dependencies=[Depends(require_permissions("settings.department.manage"))])
def create_doctor_room(payload: DoctorRoomCreate, user=Depends(get_current_user), db: Session = Depends(get_db)) -> DoctorRoomRead:
    room = DepartmentsService(db).create_doctor_room(payload, user)
    return DoctorRoomRead.model_validate(room, from_attributes=True)


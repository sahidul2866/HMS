import re

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.department import Department
from app.models.doctor_category import DoctorCategory
from app.models.doctor_room import DoctorRoom
from app.models.user import User
from app.modules.departments.repository import DepartmentsRepository
from app.schemas.department import DepartmentCreate
from app.schemas.doctor_category import DoctorCategoryCreate
from app.schemas.doctor_room import DoctorRoomCreate


class DepartmentsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = DepartmentsRepository(db)

    def list_departments(self) -> list[Department]:
        return self.repository.list_departments()

    def create_department(self, payload: DepartmentCreate, actor: User) -> Department:
        branch_id = payload.branch_id or actor.branch_id
        if not branch_id:
            raise AppException(400, "branch_required", "A branch is required before creating a department")
        existing_codes = {item.code for item in self.repository.list_departments()}
        base_code = re.sub(r"[^A-Za-z0-9]+", "_", payload.name.strip()).strip("_").upper()[:42] or "DEPARTMENT"
        code = base_code
        suffix = 2
        while code in existing_codes:
            code = f"{base_code[:46]}_{suffix}"
            suffix += 1
        department = Department(code=code, name=payload.name.strip(), description=payload.description, branch_id=branch_id, created_by=actor.id, updated_by=actor.id)
        self.repository.create_department(department)
        self.db.commit()
        self.db.refresh(department)
        return department

    def list_doctor_categories(self) -> list[DoctorCategory]:
        return self.repository.list_doctor_categories()

    def create_doctor_category(self, payload: DoctorCategoryCreate, actor: User) -> DoctorCategory:
        branch_id = payload.branch_id or actor.branch_id
        if not branch_id:
            raise AppException(400, "branch_required", "A branch is required before creating a doctor category")
        existing_codes = {item.code for item in self.repository.list_doctor_categories()}
        base_code = re.sub(r"[^A-Za-z0-9]+", "_", payload.name.strip()).strip("_").upper()[:42] or "CATEGORY"
        code = base_code
        suffix = 2
        while code in existing_codes:
            code = f"{base_code[:46]}_{suffix}"
            suffix += 1
        category = DoctorCategory(code=code, name=payload.name.strip(), description=payload.description, branch_id=branch_id, created_by=actor.id, updated_by=actor.id)
        self.repository.create_doctor_category(category)
        self.db.commit()
        self.db.refresh(category)
        return category

    def list_doctor_rooms(self) -> list[DoctorRoom]:
        return self.repository.list_doctor_rooms()

    def create_doctor_room(self, payload: DoctorRoomCreate, actor: User) -> DoctorRoom:
        branch_id = payload.branch_id or actor.branch_id
        if not branch_id:
            raise AppException(400, "branch_required", "A branch is required before creating a room number")
        room_number = payload.room_number.strip()
        existing_rooms = self.repository.list_doctor_rooms()
        if any(item.branch_id == branch_id and item.room_number.casefold() == room_number.casefold() for item in existing_rooms):
            raise AppException(409, "room_number_exists", "This room or door number already exists for the branch")
        existing_codes = {item.code for item in existing_rooms}
        base_code = re.sub(r"[^A-Za-z0-9]+", "_", room_number).strip("_").upper()[:42] or "ROOM"
        code = base_code
        suffix = 2
        while code in existing_codes:
            code = f"{base_code[:46]}_{suffix}"
            suffix += 1
        room = DoctorRoom(
            code=code,
            room_number=room_number,
            description=payload.description,
            branch_id=branch_id,
            created_by=actor.id,
            updated_by=actor.id,
        )
        self.repository.create_doctor_room(room)
        self.db.commit()
        self.db.refresh(room)
        return room


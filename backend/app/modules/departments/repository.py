from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.department import Department
from app.models.doctor_category import DoctorCategory
from app.models.doctor_room import DoctorRoom


class DepartmentsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_departments(self) -> list[Department]:
        return list(self.db.scalars(select(Department).order_by(Department.name.asc())))

    def create_department(self, department: Department) -> Department:
        self.db.add(department)
        self.db.flush()
        return department

    def list_doctor_categories(self) -> list[DoctorCategory]:
        return list(self.db.scalars(select(DoctorCategory).order_by(DoctorCategory.name.asc())))

    def create_doctor_category(self, category: DoctorCategory) -> DoctorCategory:
        self.db.add(category)
        self.db.flush()
        return category

    def list_doctor_rooms(self) -> list[DoctorRoom]:
        return list(self.db.scalars(select(DoctorRoom).order_by(DoctorRoom.room_number.asc())))

    def create_doctor_room(self, room: DoctorRoom) -> DoctorRoom:
        self.db.add(room)
        self.db.flush()
        return room


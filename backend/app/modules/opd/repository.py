from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.encounter import OPDVisit, OPDVisitOrder
from app.models.patient import Patient


class OPDRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_visits(self, branch_id=None, doctor_user_id=None, *, visit_date_from: date | None = None, visit_date_to: date | None = None) -> list[OPDVisit]:
        # selectinload: one extra query per relation instead of a patient x orders row explosion
        stmt = (
            select(OPDVisit)
            .options(selectinload(OPDVisit.patient), selectinload(OPDVisit.orders))
            .order_by(OPDVisit.visit_date.desc(), OPDVisit.created_at.desc())
        )
        if branch_id:
            stmt = stmt.where(OPDVisit.branch_id == branch_id)
        if doctor_user_id:
            stmt = stmt.where(OPDVisit.consulting_doctor_user_id == doctor_user_id)
        if visit_date_from:
            stmt = stmt.where(OPDVisit.visit_date >= visit_date_from)
        if visit_date_to:
            stmt = stmt.where(OPDVisit.visit_date <= visit_date_to)
        return list(self.db.scalars(stmt))

    PAGE_SORTS = {
        "visit_number": OPDVisit.visit_number,
        "patient": func.concat(Patient.first_name, " ", Patient.last_name),
        "department": OPDVisit.department_name,
        "doctor": OPDVisit.consulting_doctor_name,
        "fee": OPDVisit.consultation_fee,
        "payment": OPDVisit.consultation_total,
        "status": OPDVisit.status,
    }

    def page_visits(
        self,
        branch_id=None,
        doctor_user_id=None,
        *,
        search: str | None = None,
        status: str | None = None,
        payment_status: str | None = None,
        visit_date: date | None = None,
        sort: str = "visit_number",
        direction: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[OPDVisit], int]:
        """Filter, sort and slice in SQL so only one page of visits leaves the database."""
        stmt = select(OPDVisit).join(Patient, Patient.id == OPDVisit.patient_id)
        if branch_id:
            stmt = stmt.where(OPDVisit.branch_id == branch_id)
        if doctor_user_id:
            stmt = stmt.where(OPDVisit.consulting_doctor_user_id == doctor_user_id)
        if status:
            stmt = stmt.where(OPDVisit.status == status)
        if payment_status:
            stmt = stmt.where(func.lower(OPDVisit.consultation_payment_status) == payment_status.lower())
        if visit_date:
            stmt = stmt.where(OPDVisit.visit_date == visit_date)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    OPDVisit.visit_number.ilike(term),
                    func.concat(Patient.first_name, " ", Patient.last_name).ilike(term),
                    Patient.patient_number.ilike(term),
                    OPDVisit.consulting_doctor_name.ilike(term),
                    OPDVisit.department_name.ilike(term),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
        column = self.PAGE_SORTS.get(sort, OPDVisit.visit_number)
        order = column.asc() if direction == "asc" else column.desc()
        stmt = stmt.options(selectinload(OPDVisit.patient), selectinload(OPDVisit.orders)).order_by(order, OPDVisit.id)
        if page_size > 0:
            stmt = stmt.offset((max(page, 1) - 1) * page_size).limit(page_size)
        return list(self.db.scalars(stmt)), total

    def get_visit(self, visit_id) -> OPDVisit | None:
        stmt = (
            select(OPDVisit)
            .options(joinedload(OPDVisit.patient), joinedload(OPDVisit.orders))
            .where(OPDVisit.id == visit_id)
            .execution_options(populate_existing=True)
        )
        return self.db.scalars(stmt).unique().one_or_none()

    def create_visit(self, visit: OPDVisit) -> OPDVisit:
        self.db.add(visit)
        self.db.flush()
        return visit

    def create_order(self, order: OPDVisitOrder) -> OPDVisitOrder:
        self.db.add(order)
        self.db.flush()
        return order

    def get_order(self, order_id) -> OPDVisitOrder | None:
        stmt = (
            select(OPDVisitOrder)
            .options(joinedload(OPDVisitOrder.visit).joinedload(OPDVisit.patient))
            .where(OPDVisitOrder.id == order_id)
        )
        return self.db.scalar(stmt)

    def list_pending_prescription_orders(self, branch_id=None) -> list[OPDVisitOrder]:
        stmt = (
            select(OPDVisitOrder)
            .join(OPDVisitOrder.visit)
            .options(joinedload(OPDVisitOrder.visit).joinedload(OPDVisit.patient))
            .where(OPDVisitOrder.order_type == "prescription", OPDVisitOrder.status.in_(["pending", "in_progress"]))
            .order_by(OPDVisit.created_at.desc(), OPDVisitOrder.created_at.desc())
        )
        if branch_id:
            stmt = stmt.where(OPDVisit.branch_id == branch_id)
        return list(self.db.scalars(stmt).unique())

    def list_investigation_orders(self, service_area: str, branch_id=None, *, unlinked_only: bool = False, patient_id=None) -> list[OPDVisitOrder]:
        stmt = (
            select(OPDVisitOrder)
            .join(OPDVisitOrder.visit)
            .options(joinedload(OPDVisitOrder.visit).joinedload(OPDVisit.patient))
            .where(OPDVisitOrder.order_type == "investigation", OPDVisitOrder.service_area == service_area)
            .order_by(OPDVisit.visit_date.desc(), OPDVisitOrder.created_at.desc())
        )
        if branch_id:
            stmt = stmt.where(OPDVisit.branch_id == branch_id)
        if patient_id:
            stmt = stmt.where(OPDVisit.patient_id == patient_id)
        if unlinked_only:
            link = OPDVisitOrder.lab_order_id if service_area == "laboratory" else OPDVisitOrder.radiology_order_id
            stmt = stmt.where(link.is_(None))
        return list(self.db.scalars(stmt).unique())

    def get_summary(self, branch_id=None, visit_date: date | None = None, doctor_user_id=None) -> tuple[int, int, int, int]:
        stmt = select(
            func.count(OPDVisit.id),
            func.count().filter(OPDVisit.status == "waiting"),
            func.count().filter(OPDVisit.status == "in_consultation"),
            func.count().filter(OPDVisit.status == "completed"),
        )
        if branch_id:
            stmt = stmt.where(OPDVisit.branch_id == branch_id)
        if visit_date:
            stmt = stmt.where(OPDVisit.visit_date == visit_date)
        if doctor_user_id:
            stmt = stmt.where(OPDVisit.consulting_doctor_user_id == doctor_user_id)
        row = self.db.execute(stmt).one()
        return row[0], row[1], row[2], row[3]

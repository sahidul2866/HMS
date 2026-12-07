from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.partner_program import PatientPartnerEnrollment, PartnerProgram
from app.models.user import User
from app.schemas.partner_program import PartnerEnrollmentDecision, PartnerEnrollmentRead, PartnerProgramCreate, PartnerProgramRead, PartnerProgramUpdate


class PartnerProgramService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _scope(self, actor: User, stmt):
        if actor.branch_id:
            return stmt.where((PartnerProgram.branch_id == actor.branch_id) | (PartnerProgram.branch_id.is_(None)))
        return stmt

    def list_programs(self, actor: User, active_only: bool = False) -> list[PartnerProgramRead]:
        stmt = self._scope(actor, select(PartnerProgram)).order_by(PartnerProgram.title.asc())
        if active_only:
            stmt = stmt.where(PartnerProgram.is_active.is_(True))
        return [PartnerProgramRead.model_validate(item) for item in self.db.scalars(stmt)]

    def create_program(self, payload: PartnerProgramCreate, actor: User) -> PartnerProgramRead:
        code = payload.code or f"CP-{uuid4().hex[:10].upper()}"
        duplicate = self.db.scalar(select(PartnerProgram).where(PartnerProgram.branch_id == actor.branch_id, PartnerProgram.code == code))
        if duplicate:
            raise AppException(409, "partner_program_duplicate", "A partner program with this code already exists")
        values = payload.model_dump(exclude={"code"})
        item = PartnerProgram(branch_id=actor.branch_id, code=code, created_by=actor.id, updated_by=actor.id, **values)
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return PartnerProgramRead.model_validate(item)

    def update_program(self, program_id: UUID, payload: PartnerProgramUpdate, actor: User) -> PartnerProgramRead:
        item = self.db.scalar(self._scope(actor, select(PartnerProgram).where(PartnerProgram.id == program_id)))
        if not item:
            raise AppException(404, "partner_program_not_found", "Partner program not found")
        for key, value in payload.model_dump().items():
            setattr(item, key, value)
        item.updated_by = actor.id
        self.db.commit()
        self.db.refresh(item)
        return PartnerProgramRead.model_validate(item)

    def list_enrollments(self, actor: User, status: str | None = None) -> list[PartnerEnrollmentRead]:
        stmt = select(PatientPartnerEnrollment, PartnerProgram.title).join(PartnerProgram).where(
            (PartnerProgram.branch_id == actor.branch_id) | (PartnerProgram.branch_id.is_(None))
        ).order_by(PatientPartnerEnrollment.created_at.desc())
        if status:
            stmt = stmt.where(PatientPartnerEnrollment.status == status)
        return [self._enrollment_read(item, title) for item, title in self.db.execute(stmt)]

    def decide_enrollment(self, enrollment_id: UUID, payload: PartnerEnrollmentDecision, actor: User) -> PartnerEnrollmentRead:
        row = self.db.execute(select(PatientPartnerEnrollment, PartnerProgram.title).join(PartnerProgram).where(PatientPartnerEnrollment.id == enrollment_id)).first()
        if not row:
            raise AppException(404, "partner_enrollment_not_found", "Partner enrollment not found")
        item, title = row
        if actor.branch_id and item.branch_id != actor.branch_id:
            raise AppException(403, "forbidden", "Enrollment belongs to a different branch")
        item.status = payload.status
        item.rejection_reason = payload.rejection_reason if payload.status == "rejected" else None
        item.verified_by = actor.id if payload.status == "verified" else None
        item.verified_at = datetime.now(UTC) if payload.status == "verified" else None
        item.updated_by = actor.id
        self.db.commit()
        self.db.refresh(item)
        return self._enrollment_read(item, title)

    @staticmethod
    def _enrollment_read(item: PatientPartnerEnrollment, title: str) -> PartnerEnrollmentRead:
        return PartnerEnrollmentRead(
            id=item.id, patient_id=item.patient_id, partner_program_id=item.partner_program_id,
            partner_title=title, member_identifier=item.member_identifier, relationship_type=item.relationship_type,
            evidence_type=item.evidence_type, evidence_reference=item.evidence_reference,
            issuer_or_committee=item.issuer_or_committee, status=item.status,
            rejection_reason=item.rejection_reason, verified_at=item.verified_at,
        )

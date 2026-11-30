from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from uuid import uuid4
import pytest
from pydantic import ValidationError
from sqlalchemy import select, func
from test_opd_workflow_integration import database, db, seed, visit
from app.schemas.patient import PatientCreate
from app.models.patient import Patient
from app.models.branch import Branch
from app.modules.patients.service import PatientsService
from app.core.exceptions import AppException


def payload(**kw):
    return PatientCreate(**dict(dict(full_name="Single", phone="01712345678", gender="Male", registration_request_id=uuid4()), **kw))

@pytest.mark.parametrize("phone", ["1712345678", "0171234567", "017123456789", "02712345678", "0171234567a", "+8801712345678", " 01712345678"])
def test_invalid_phone(phone):
    with pytest.raises(ValidationError): payload(phone=phone)

@pytest.mark.parametrize("name", ["Single", "English Full Name", "\u09b0\u09b9\u09bf\u09ae", "  \u09ae\u09cb\u09b9\u09be\u09ae\u09cd\u09ae\u09a6   \u09b0\u09b9\u09bf\u09ae  "])
def test_complete_name(name):
    p=payload(full_name=name)
    assert p.first_name == " ".join(name.split()) and p.last_name == ""

@pytest.mark.parametrize("age,unit", [(0,"days"),(9,"days"),(6,"months"),(46,"years")])
def test_reported_age(db,age,unit):
    actor,_,_,_=seed(db)
    p=PatientsService(db).create_patient(payload(reported_age_value=age,reported_age_unit=unit),actor,{})
    assert p.date_of_birth is None and p.reported_age_value==age and p.reported_age_unit==unit
    assert p.age_reference_date == datetime.now(ZoneInfo("Asia/Dhaka")).date()

@pytest.mark.parametrize("values", [{"reported_age_value":-1,"reported_age_unit":"years"},{"reported_age_value":131,"reported_age_unit":"years"},{"reported_age_value":1.5,"reported_age_unit":"years"},{"reported_age_value":5},{"date_of_birth":datetime.now(ZoneInfo("Asia/Dhaka")).date()+timedelta(days=1)},{"date_of_birth":"2000-01-01","reported_age_value":2,"reported_age_unit":"years"}])
def test_bad_age(values):
    with pytest.raises(ValidationError): payload(**values)


def test_family_lookup_scope_and_retry(db):
    actor,_,_,_=seed(db); svc=PatientsService(db)
    other=Branch(code="OTHER", name="Other test branch"); db.add(other); db.flush()
    for i in range(30):
        db.add(Patient(branch_id=actor.branch_id,patient_number=f"FAMILY-{i}",first_name=f"Family {i}",last_name="",phone=["01712345678","+880 1712-345678","00880(1712)345678"][i%3]))
    db.add(Patient(branch_id=other.id,patient_number="PRIVATE",first_name="Other",last_name="",phone="01712345678")); db.commit()
    result=svc.lookup_patients_by_mobile("01712345678",actor)
    assert len(result.patients)==30 and result.can_add_more
    assert all("email" not in p.model_dump() and "address" not in p.model_dump() for p in result.patients)
    p=payload(); first=svc.create_patient(p,actor,{}); second=svc.create_patient(p,actor,{})
    assert first.id==second.id and len(svc.lookup_patients_by_mobile(p.phone,actor).patients)==31
    with pytest.raises(AppException): svc.create_patient(p.model_copy(update={"first_name":"Changed"}),actor,{})
    with pytest.raises(AppException): svc.create_patient(payload(branch_id=other.id),actor,{})


def test_existing_patient_links_unchanged(db):
    actor,doctors,patient,slot=seed(db)
    patient.phone="01712345678"; db.commit()
    before=db.scalar(select(func.count()).select_from(Patient))
    selected=PatientsService(db).lookup_patients_by_mobile(patient.phone,actor).patients[0]
    row=visit(db,actor,doctors[0],patient,slot)
    history=PatientsService(db).get_clinical_history(selected.id,actor)
    assert history.opd_visits[0].id==row.id
    assert db.scalar(select(func.count()).select_from(Patient))==before


def test_concurrent_retry_is_one_patient(database):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import Session
    from app.models.user import User
    with Session(database, expire_on_commit=False) as db:
        branch = Branch(code="CONCURRENT", name="Concurrent test branch")
        db.add(branch); db.flush()
        actor = User(branch_id=branch.id, username="concurrent", email="concurrent@example.test", full_name="Test", hashed_password="unused")
        db.add(actor); db.commit()
        actor_id = actor.id
    request = payload()
    gate = Barrier(2)
    def submit():
        with Session(database, expire_on_commit=False) as db:
            actor = db.get(User, actor_id)
            gate.wait(timeout=10)
            return PatientsService(db).create_patient(request, actor, {}).id
    with ThreadPoolExecutor(max_workers=2) as executor:
        ids = list(executor.map(lambda _: submit(), range(2)))
    assert ids[0] == ids[1]
    with Session(database) as db:
        assert db.scalar(select(func.count()).select_from(Patient).where(Patient.registration_request_id == request.registration_request_id)) == 1


def test_dob_and_legacy_name_compatibility(db):
    actor,_,_,_=seed(db)
    old = PatientCreate(first_name="Legacy",last_name="Name",phone="01812345678",date_of_birth="2000-01-01")
    result = PatientsService(db).create_patient(old,actor,{})
    assert result.first_name=="Legacy" and result.last_name=="Name"
    assert str(result.date_of_birth)=="2000-01-01" and result.reported_age_value is None

@pytest.mark.parametrize("values", [{"full_name":"   "},{"gender":""},{"gender":"invalid"}])
def test_required_identity(values):
    with pytest.raises(ValidationError): payload(**values)

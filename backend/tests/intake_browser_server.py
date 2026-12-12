"""Local browser acceptance fixture. Never connects application writes to the main DB."""
import os
from sqlalchemy.engine import make_url
from app.core.config import get_settings
url=make_url(get_settings().database_url)
assert url.host in {"localhost", "127.0.0.1"}
os.environ["DATABASE_URL"]=url.set(database="hms_intake_test").render_as_string(hide_password=False)
os.environ["AUTO_DB_BOOTSTRAP"]="false"
get_settings.cache_clear()
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User
from app.models.branch import Branch
from app.models.permission import Permission
from app.models.patient import Patient
from app.models.role import Role
from app.utils.seed_data import PERMISSION_CATALOG
from sqlalchemy import select
from app.main import app
with SessionLocal() as db:
    if not db.scalar(select(User).where(User.username=="intake_test")):
        branch=Branch(code="INTAKE_TEST",name="Isolated Intake Test")
        permissions=[]
        for code,module,action,_ in PERMISSION_CATALOG:
            p=db.scalar(select(Permission).where(Permission.code==code))
            if not p: p=Permission(code=code,module=module,action=action);db.add(p)
            permissions.append(p)
        db.add(branch);db.flush()
        actor=User(branch_id=branch.id,username="intake_test",email="intake@example.test",full_name="Test Reception",hashed_password=get_password_hash("IntakeTest123!"),direct_permissions=permissions)
        role=Role(code="INTAKE_DOCTOR",name="Test Doctor",is_doctor_role=True)
        doctor=User(branch_id=branch.id,username="intake_doctor",email="doctor@example.test",full_name="Test Doctor",hashed_password=get_password_hash("IntakeTest123!"),roles=[role])
        db.add_all([actor,doctor])
        for i,name in enumerate(["Family One","Family Two","Family Three"]):
            db.add(Patient(branch_id=branch.id,patient_number=f"INTAKE-FAMILY-{i}",first_name=name,last_name="",phone=["01712345678","+880 1712-345678","00880(1712)345678"][i],gender="Male",reported_age_value=10+i,reported_age_unit="years"))
        db.commit()
from app.models.encounter import DoctorOPDSchedule
with SessionLocal() as db:
    doctor=db.scalar(select(User).where(User.username=="intake_doctor"))
    doctor.opd_consultation_fee = 500
    actor=db.scalar(select(User).where(User.username=="intake_test"))
    nursing=db.scalar(select(Permission).where(Permission.code=="opd.nursing.assess"))
    if nursing and nursing not in actor.direct_permissions: actor.direct_permissions.append(nursing)
    for weekday in range(7):
        if not db.scalar(select(DoctorOPDSchedule).where(DoctorOPDSchedule.doctor_user_id==doctor.id, DoctorOPDSchedule.weekday==weekday)):
            db.add(DoctorOPDSchedule(branch_id=doctor.branch_id,doctor_user_id=doctor.id,weekday=weekday,start_time="09:00",end_time="17:00",slot_duration_minutes=15,buffer_minutes=0))
    db.commit()
from app.models.patient_portal_account import PatientPortalAccount
with SessionLocal() as db:
    if not db.scalar(select(PatientPortalAccount).where(PatientPortalAccount.username=="journey_patient")):
        patient=db.scalar(select(Patient).where(Patient.patient_number=="INTAKE-FAMILY-0"))
        db.add(PatientPortalAccount(branch_id=patient.branch_id,patient_id=patient.id,username="journey_patient",email="journey@example.test",full_name=patient.first_name,hashed_password=get_password_hash("IntakeTest123!")))
        db.commit()
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8011,log_level="warning",access_log=False)


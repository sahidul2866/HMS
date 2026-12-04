"""Branch, departments, staff users with roles/scopes, doctors, HR masters and employees."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import text

from . import bd_data as D
from .core import NOW, START, TODAY, Inserter, at, chance, money, pick, rng, uid
from .helpers import address, dob_for_age, full, person, phone, slug, username

HOSPITAL = "Dhaka Central Hospital"
HOSPITAL_ADDRESS = "Plot 12, Road 7, Dhanmondi R/A, Dhaka-1205"

# role code -> (count, department code, designation)
STAFF_PLAN = [
    ("ADMIN", 2, "ADM", "Manager (Admin)"), ("MANAGEMENT", 2, "ADM", "Medical Director"),
    ("RECEPTIONIST", 8, "ADM", "Front Desk Executive"), ("BILLING_STAFF", 7, "ACC", "Billing Officer"),
    ("ACCOUNTANT", 3, "ACC", "Accountant"), ("NURSE", 48, "NUR", "Staff Nurse"), ("DOCTOR_ASSISTANT", 8, "CLN", "Front Desk Executive"),
    ("LAB_TECHNICIAN", 10, "LAB", "Lab Technologist"), ("RADIOLOGY_TECHNICIAN", 6, "RAD", "Radiographer"),
    ("PHARMACIST", 7, "PHR", "Pharmacist"), ("INVENTORY_MANAGER", 1, "INV", "Store Keeper"), ("INVENTORY_STAFF", 4, "INV", "Store Keeper"),
    ("HR_MANAGER", 1, "HR", "HR Executive"), ("PAYROLL_OFFICER", 1, "HR", "HR Executive"), ("BLOOD_BANK_OFFICER", 3, "BBK", "Lab Technologist"),
    ("OT_MANAGER", 1, "OT", "Nursing Superintendent"), ("OT_NURSE", 6, "OT", "Senior Staff Nurse"), ("OT_BILLING_OFFICER", 1, "OT", "Billing Officer"),
    ("DIETITIAN", 1, "CLN", "Medical Officer"), ("KITCHEN_STAFF", 4, "ADM", "Cook"),
]
NON_USER_STAFF = [("Ward Boy", 18, "NUR", "other"), ("Aya", 14, "NUR", "other"), ("Cleaner", 16, "ADM", "cleaner"),
                  ("Security Guard", 12, "ADM", "security"), ("Driver", 7, "TRN", "other"), ("Cook", 4, "ADM", "other"), ("IT Officer", 3, "ADM", "admin_staff")]
CATEGORY_BY_ROLE = {"NURSE": "nurse", "OT_NURSE": "nurse", "PHARMACIST": "pharmacist", "ACCOUNTANT": "accountant", "BILLING_STAFF": "accountant",
                    "LAB_TECHNICIAN": "lab_technician", "BLOOD_BANK_OFFICER": "lab_technician", "RADIOLOGY_TECHNICIAN": "lab_technician"}


def build(db: Inserter, ctx) -> None:
    conn = db.conn
    ctx.roles = {r.code: r.id for r in conn.execute(text("select id, code from roles"))}
    ctx.branch_id = conn.execute(text("select id from branches limit 1")).scalar()
    conn.execute(text("update branches set code='DCH', name=:n, description='Main hospital - 250 beds, 24/7 emergency', address=:a"), {"n": HOSPITAL, "a": HOSPITAL_ADDRESS})
    conn.execute(text("update users set full_name='System Administrator', branch_id=:b where username='superadmin'"), {"b": ctx.branch_id})
    ctx.depts = {r.code: (r.id, r.name) for r in conn.execute(text("select id, code, name from departments"))}
    new = [dict(branch_id=ctx.branch_id, code=c, name=n, description=d, _ts=at(START, 9)) for c, n, d in D.CLINICAL_DEPARTMENTS if c not in ctx.depts]
    db.insert("departments", new)
    ctx.depts.update({r["code"]: (r["id"], r["name"]) for r in new})

    db.insert("doctor_categories", [dict(branch_id=ctx.branch_id, code=c, name=n, description=f"{n} consultants") for c, n, _ in D.CLINICAL_DEPARTMENTS])
    db.insert("doctor_rooms", [dict(branch_id=ctx.branch_id, code=f"RM-{r}", room_number=r, description=f"Consultation room {r}, floor {r[0]}") for r in D.DOCTOR_ROOMS])

    from app.core.security import get_password_hash
    staff_hash = get_password_hash("Staff@123")
    ctx.users, ctx.doctors, ctx.by_role, user_roles, scopes = [], [], {}, [], []

    def add_user(name, role_codes, dept_code, extra=None, uname=None, email_domain="dch.com.bd"):
        uname = username(uname or slug(name))
        dept_id = ctx.depts[dept_code][0]
        row = dict(branch_id=ctx.branch_id, department_id=dept_id, username=uname, email=f"{uname}@{email_domain}", full_name=name,
                   hashed_password=staff_hash, must_reset_password=False, last_login_at=NOW - timedelta(hours=rng.randint(1, 400)),
                   _ts=at(START - timedelta(days=rng.randint(30, 900)), 10), **(extra or {}))
        row["_roles"] = role_codes
        row["_dept"] = dept_code
        ctx.users.append(row)
        for code in role_codes:
            ctx.by_role.setdefault(code, []).append(row)
        return row

    # Doctors
    room_iter = iter(D.DOCTOR_ROOMS)
    for code, n in D.DOCTORS_PER_DEPT.items():
        degrees, title, (lo, hi) = D.DOCTOR_PROFILES[code]
        for i in range(n):
            first, last, gender = person()
            senior = i == 0 and code != "EMR"
            name = f"{'Prof. ' if senior and chance(0.6) else ''}Dr. {full(first, last)}"
            fee = rng.randrange(lo, hi + 1, 100) if hi > lo else lo
            room = next(room_iter)
            roles = ["DOCTOR"] + (["SURGEON"] if code in ("SURG", "ORTH", "GYN", "URO", "EYE", "ENT") and i < 2 else [])
            doc = add_user(name, roles, code, uname="dr." + slug(full(first, last)), extra=dict(
                opd_consultation_fee=money(fee), opd_follow_up_fee=money(round(fee * 0.6, -1)), opd_follow_up_days=pick([7, 14, 15, 30]),
                opd_prescription_header_name=name, opd_prescription_header_degrees=pick(degrees),
                opd_prescription_header_specialty=f"{('Senior ' if senior else '')}{title}, {ctx.depts[code][1]}",
                opd_prescription_header_workplace=HOSPITAL, opd_prescription_header_chamber=f"Room {room}, {room[0]}{'nd' if room[0] == '2' else 'rd' if room[0] == '3' else 'th'} floor",
                opd_prescription_header_phone="10666 (Hotline)", opd_prescription_header_address=HOSPITAL_ADDRESS,
                opd_bmdc_registration=f"A-{rng.randint(20000, 99999)}"))
            doc.update(_fee=fee, _room=room, _senior=senior, _gender=gender)
            ctx.doctors.append(doc)
    for _ in range(3):  # anesthetists
        first, last, g = person()
        d = add_user(f"Dr. {full(first, last)}", ["ANESTHETIST", "DOCTOR"], "OT", uname="dr." + slug(full(first, last)), extra=dict(
            opd_prescription_header_degrees="MBBS, DA, FCPS (Anaesthesiology)", opd_prescription_header_specialty="Consultant Anaesthesiologist",
            opd_prescription_header_workplace=HOSPITAL, opd_bmdc_registration=f"A-{rng.randint(20000, 99999)}"))
        d.update(_fee=0, _room=None, _senior=False, _gender=g)
        ctx.anesthetists = ctx.by_role["ANESTHETIST"]
    for role, count, dept, _ in STAFF_PLAN:
        for _ in range(count):
            first, last, g = person("female" if role in ("NURSE", "OT_NURSE") and chance(0.85) else None)
            add_user(full(first, last), [role], dept)["_gender"] = g

    db.insert("users", ctx.users)
    for u in ctx.users:
        for code in u["_roles"]:
            user_roles.append(dict(user_id=u["id"], role_id=ctx.roles[code]))
    db.insert("user_roles", user_roles)
    ctx.super_id = conn.execute(text("select id from users where username='superadmin'")).scalar()

    # Access scopes (queue/ward/lab sections) so scoped staff see their work.
    wards = [w[0] for w in D.WARDS]
    for i, n in enumerate(ctx.by_role["NURSE"]):
        scopes.append(dict(user_id=n["id"], scope_type="ward", scope_value=wards[i % len(wards)], module="ipd", is_primary=True, reason="Ward duty assignment"))
        scopes.append(dict(user_id=n["id"], scope_type="shift", scope_value=pick(["morning", "evening", "night"]), module="ipd", reason="Rostered shift"))
    for i, a in enumerate(ctx.by_role["DOCTOR_ASSISTANT"]):
        doc = ctx.doctors[i * 3 % len(ctx.doctors)]
        scopes.append(dict(user_id=a["id"], scope_type="queue_scope", scope_value="opd", module="queue", is_primary=True, reason="OPD queue support"))
        scopes.append(dict(user_id=a["id"], scope_type="doctor_profile", scope_value=doc["username"], module="opd", reason=f"Assistant to {doc['full_name']}"))
    for u in ctx.by_role["BILLING_STAFF"]:
        scopes.append(dict(user_id=u["id"], scope_type="queue_scope", scope_value="billing", module="queue", is_primary=True, reason="Billing counter"))
    sections = ["hematology", "biochemistry", "immunology", "microbiology", "clinical_pathology"]
    for i, u in enumerate(ctx.by_role["LAB_TECHNICIAN"]):
        scopes.append(dict(user_id=u["id"], scope_type="lab_section", scope_value=sections[i % len(sections)], module="laboratory", is_primary=True, reason="Lab section posting"))
    for i, u in enumerate(ctx.by_role["RADIOLOGY_TECHNICIAN"]):
        scopes.append(dict(user_id=u["id"], scope_type="radiology_unit", scope_value=["xray", "ultrasound", "ct", "mri"][i % 4], module="radiology", is_primary=True, reason="Imaging unit posting"))
    for u in ctx.by_role["BLOOD_BANK_OFFICER"]:
        scopes.append(dict(user_id=u["id"], scope_type="blood_bank_unit", scope_value="main", module="blood_bank", is_primary=True, reason="Main blood bank"))
    db.insert("user_scopes", [dict(s, branch_id=ctx.branch_id, status="active", is_temporary=False, is_override=False, meta={}) for s in scopes])
    db.insert("role_scopes", [dict(branch_id=ctx.branch_id, role_id=ctx.roles[c], scope_type="branch", scope_value="DCH", scope_ref_id=ctx.branch_id,
                                   status="active", is_primary=True, reason="Main branch access", meta={}) for c in ("ADMIN", "MANAGEMENT", "ACCOUNTANT")])

    # Doctor OPD schedules (UTC). Morning 09:00-14:00 BDT = 03:00-08:00 UTC; evening 17:00-21:00 BDT = 11:00-15:00 UTC.
    sched = []
    for d in ctx.doctors:
        if d["_dept"] == "EMR":
            continue
        evening = chance(0.45)
        days = [0, 1, 2, 3, 5, 6]
        if chance(0.5):
            days.remove(pick(days))
        for wd in days:
            sched.append(dict(branch_id=ctx.branch_id, doctor_user_id=d["id"], weekday=wd, start_time="11:00" if evening else "03:00",
                              end_time="15:00" if evening else "08:00", slot_duration_minutes=pick([10, 15, 15, 20]), buffer_minutes=0))
        d["_days"] = days
        d["_evening"] = evening
    db.insert("doctor_opd_schedules", sched)

    db.insert("referred_doctors", [dict(branch_id=ctx.branch_id, doctor_code=f"REF-{i + 1:03d}", full_name=f"Dr. {full(*person()[:2])}",
                                         specialty=pick(["General Practitioner", "Medicine", "Gynaecology", "Paediatrics", "Rural Medical Practitioner"]),
                                         phone=phone(), email=None, referrer_type=pick(["external_doctor"] * 4 + ["clinic"])) for i in range(45)])
    ctx.referred = [dict(r._mapping) for r in conn.execute(text("select id, full_name from referred_doctors"))]

    _hr(db, ctx)


def _hr(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    desig = [dict(branch_id=b, name=n, code=n.upper().replace(" ", "_").replace("(", "").replace(")", ""), grade=g, description=f"{n} ({g})") for n, g in D.HR_DESIGNATIONS]
    db.insert("hr_designations", desig)
    ctx.desig = {d["name"]: d["id"] for d in desig}
    shifts = [("Morning", "MORN", "morning", "08:00", "14:00", 0), ("Evening", "EVEN", "evening", "14:00", "20:00", 0), ("Night", "NIGHT", "night", "20:00", "08:00", 500),
              ("General", "GEN", "morning", "09:00", "17:00", 0), ("On Call", "ONCALL", "on_call", "00:00", "23:59", 800)]
    rows = [dict(branch_id=b, name=n, code=c, shift_type=t, start_time=s, end_time=e, break_minutes=30, allowance_amount=money(a)) for n, c, t, s, e, a in shifts]
    db.insert("hr_shifts", rows)
    ctx.shifts = rows
    leaves = [("Casual Leave", "CL", 10, True), ("Sick Leave", "SL", 14, True), ("Earned Leave", "EL", 20, True), ("Maternity Leave", "ML", 112, True),
              ("Paternity Leave", "PL", 7, True), ("Unpaid Leave", "UL", 30, False), ("Festival Leave", "FL", 11, True)]
    lrows = [dict(branch_id=b, name=n, code=c, annual_quota=money(q), is_paid=p, requires_approval=True) for n, c, q, p in leaves]
    db.insert("hr_leave_types", lrows)
    ctx.leave_types = lrows
    settings = {"staff_code_prefix": "DCH", "working_days_per_month": "26", "late_grace_minutes": "15", "overtime_multiplier": "1.5",
                "provident_fund_percentage": "5", "festival_bonus_percentage": "100", "weekly_holiday": "Friday", "salary_disbursement_day": "7",
                "attendance_source": "biometric"}
    db.insert("hr_settings", [dict(branch_id=b, setting_key=k, setting_value=v, description=f"HR setting: {k.replace('_', ' ')}") for k, v in settings.items()])

    emps, n = [], 1000
    def emp(name, gender, dept, desig, category, etype, user=None, specialization=None, license_no=None, joined=None):
        nonlocal n
        n += 1
        joined = joined or (TODAY - timedelta(days=rng.randint(60, 3000)))
        e = dict(branch_id=b, staff_code=f"DCH-{n}", user_id=user["id"] if user else None, department_id=ctx.depts[dept][0], designation_id=ctx.desig[desig],
                 full_name=name, gender=gender, date_of_birth=dob_for_age(rng.randint(24, 58)), phone=phone(), email=(user or {}).get("email"),
                 address=address(), national_id=str(rng.randint(10**9, 10**10 - 1)), employee_type=etype, employee_category=category,
                 joining_date=joined, employment_status="active", qualification=specialization or desig, specialization=specialization,
                 license_number=license_no, emergency_contact_name=full(*person()[:2]), emergency_contact_phone=phone(),
                 bank_name=pick(["Dutch-Bangla Bank PLC", "BRAC Bank PLC", "Islami Bank Bangladesh PLC", "City Bank PLC", "Eastern Bank PLC"]),
                 bank_account_name=name, bank_account_number=str(rng.randint(10**12, 10**13 - 1)), tax_id=f"TIN-{rng.randint(10**11, 10**12 - 1)}",
                 _ts=at(joined, 10))
        emps.append(e)
        return e

    ctx.emp_by_user = {}
    for u in ctx.users:
        if u.get("_dept") is None:
            continue
        role = u["_roles"][0]
        if role in ("DOCTOR", "ANESTHETIST"):
            desig, cat = ("Consultant" if u.get("_senior") or chance(0.6) else "Medical Officer"), "doctor"
        else:
            desig = next((d for r, _, _, d in STAFF_PLAN if r == role), "Front Desk Executive")
            cat = CATEGORY_BY_ROLE.get(role, "admin_staff")
        e = emp(u["full_name"], u.get("_gender", "male"), u["_dept"], desig, cat, "full_time" if chance(0.88) else "contract", user=u,
                specialization=u.get("opd_prescription_header_specialty"), license_no=u.get("opd_bmdc_registration"))
        ctx.emp_by_user[u["id"]] = e
    for desig, count, dept, cat in NON_USER_STAFF:
        for _ in range(count):
            first, last, g = person("female" if desig == "Aya" else "male")
            emp(full(first, last), g, dept, desig, cat, "contract" if chance(0.3) else "full_time")
    # reporting managers: department's first employee
    first_in_dept = {}
    for e in emps:
        first_in_dept.setdefault(e["department_id"], e)
    db.insert("hr_employees", emps)
    for e in emps:
        m = first_in_dept[e["department_id"]]
        e["_manager"] = m["id"] if m is not e else None
    db.update("update hr_employees set reporting_manager_id=:m where id=:i", [dict(m=e["_manager"], i=e["id"]) for e in emps if e["_manager"]])
    ctx.employees = emps

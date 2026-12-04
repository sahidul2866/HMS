"""Queue counters, notifications, audit trail, telemedicine, transport, bots, scanner, partner programs, settings."""
from __future__ import annotations

from datetime import timedelta

from . import bd_data as D
from .core import NOW, START, TODAY, Inserter, at, chance, money, pick, rng, serial, uid
from .helpers import docno, full, person, phone


def sample(pop, n):
    pop = list(pop)
    return rng.sample(pop, min(n, len(pop)))


def build(db: Inserter, ctx) -> None:
    _queue(db, ctx)
    _telemedicine(db, ctx)
    _transport(db, ctx)
    _bots(db, ctx)
    _scanner(db, ctx)
    _partners(db, ctx)
    _settings(db, ctx)
    _notifications_and_audit(db, ctx)
    _extras(db, ctx)


def _queue(db, ctx):
    b = ctx.branch_id
    counters = []
    for d in ctx.doctors:
        if d["_room"]:
            counters.append(dict(branch_id=b, code=f"OPD-{d['_room']}", name=f"Room {d['_room']} - {d['full_name']}", module="opd", service_area="consultation", department_name=ctx.depts[d["_dept"]][1],
                                 room_number=d["_room"], doctor_user_id=d["id"], status="active" if d["_dept"] != "EMR" else "paused", audio_enabled=True, display_enabled=True, settings={"display_name": d["full_name"]}))
    for code, name, module, area, room in [("BILL-1", "Billing Counter 1", "billing", "cash", "G-01"), ("BILL-2", "Billing Counter 2", "billing", "cash", "G-02"), ("BILL-3", "Billing Counter 3 (IPD)", "billing", "ipd", "G-03"),
                                           ("LAB-S1", "Sample Collection 1", "laboratory", "sample_collection", "Lab-101"), ("LAB-S2", "Sample Collection 2", "laboratory", "sample_collection", "Lab-101"),
                                           ("RAD-XR", "X-Ray Reception", "radiology", "xray", "Rad-01"), ("RAD-USG", "Ultrasound Reception", "radiology", "ultrasound", "Rad-03"),
                                           ("PHR-1", "Pharmacy Counter 1", "pharmacy", "dispense", "G-10"), ("PHR-2", "Pharmacy Counter 2", "pharmacy", "dispense", "G-11")]:
        counters.append(dict(branch_id=b, code=code, name=name, module=module, service_area=area, room_number=room, status="active", audio_enabled=True, display_enabled=True,
                             assigned_user_id=pick(ctx.by_role["BILLING_STAFF" if module == "billing" else "LAB_TECHNICIAN" if module == "laboratory" else "RADIOLOGY_TECHNICIAN" if module == "radiology" else "PHARMACIST"])["id"], settings={}))
    db.insert("queue_counters", counters)
    db.update("update queue_tokens set counter_id=c.id from queue_counters c where c.doctor_user_id=queue_tokens.doctor_user_id and queue_tokens.queue_scope='opd'")
    db.update("update queue_counters c set current_token_id=t.id from queue_tokens t where t.counter_id=c.id and t.token_date=:d and t.status='in_progress'", {"d": TODAY})
    db.insert("queue_settings", [dict(branch_id=b, setting_key="opd", setting_value={"enabled": True, "call_mode": "doctor_room", "announce_language": "bn", "token_reset": "daily", "show_patient_name": False}),
                                 dict(branch_id=b, setting_key="global", setting_value={"enabled": True, "display_theme": "dark", "ticker": "Welcome to Dhaka Central Hospital - Hotline 10666"}),
                                 dict(branch_id=b, setting_key="laboratory", setting_value={"enabled": True, "call_mode": "counter"}),
                                 dict(branch_id=b, setting_key="pharmacy", setting_value={"enabled": True, "call_mode": "counter"})])
    logs = []
    for t in sample([x for x in ctx.visits if x["visit_date"] >= TODAY - timedelta(days=20) and x["status"] in ("completed", "prescribed")], 2500):
        logs.append(dict(branch_id=b, user_id=t["consulting_doctor_user_id"], action=pick(["token.called", "token.in_progress", "token.completed"]), module="opd",
                         detail={"visit_number": t["visit_number"], "token": t["queue_number"]}, _ts=t["slot_start_at"]))
    db.insert("queue_audit_logs", logs)


def _telemedicine(db, ctx):
    b = ctx.branch_id
    docs = [d for d in ctx.doctors if d["_dept"] in ("MED", "ENDO", "DERM", "PSY", "PED", "CARD", "GYN")]
    appts, cons, files, chats, invs = [], [], [], [], []
    for _ in range(1100):
        doc = pick(docs)
        pat = pick(ctx.patients)
        when = at(TODAY - timedelta(days=int(330 * (1 - rng.random() ** 1.2))) + timedelta(days=10), rng.choice([10, 11, 15, 16, 20, 21]), rng.choice([0, 15, 30, 45]))
        future = when > NOW
        status = pick(["scheduled", "confirmed"]) if future else pick(["completed"] * 8 + ["no_show", "cancelled"])
        tid, cid = uid(), uid()
        fee = round(doc["_fee"] * 0.8, -1)
        appts.append(dict(id=tid, branch_id=b, patient_id=pat["id"], department_id=ctx.depts[doc["_dept"]][0], department_name=ctx.depts[doc["_dept"]][1], doctor_user_id=doc["id"],
                          telemedicine_number=docno("TELE", when - timedelta(days=2)), appointment_at=when, consultation_reason=pick(D.RX_TEMPLATES[doc["_dept"]])[0], visit_type=pick(["new", "follow_up"]),
                          appointment_type=pick(["video", "video", "audio"]), contact_phone=pat["phone"], contact_email=pat["email"], status=status,
                          payment_status="paid" if status in ("completed", "confirmed") else pick(["pending", "paid"]), consultation_fee=money(fee), consent_required=True,
                          consent_accepted=status == "completed", consent_at=when - timedelta(minutes=5) if status == "completed" else None, consent_by=f"{pat['first_name']} {pat['last_name']}" if status == "completed" else None,
                          consent_terms_version="v1.2", video_provider="jitsi", meeting_id=f"dch-{rng.getrandbits(40):010x}", join_url=f"https://meet.jit.si/dch-{rng.getrandbits(40):010x}",
                          booked_by_user_id=pick(ctx.by_role["RECEPTIONIST"])["id"] if chance(0.5) else None, _ts=when - timedelta(days=2)))
        if status == "completed":
            tmpl = pick(D.RX_TEMPLATES[doc["_dept"]])
            cons.append(dict(id=cid, branch_id=b, telemedicine_appointment_id=tid, patient_id=pat["id"], doctor_user_id=doc["id"], started_at=when, ended_at=when + timedelta(minutes=rng.randint(8, 20)),
                             patient_joined_at=when - timedelta(minutes=2), doctor_joined_at=when, connection_status="connected", media_status={"video": True, "audio": True},
                             current_complaint=tmpl[0], notes=tmpl[1], diagnosis=tmpl[3], prescription_text="\n".join(f"{r[0]} - {r[1]} {r[2]} {r[3]} ({r[4]})" for r in tmpl[4]),
                             advice=tmpl[6], follow_up_date=(when + timedelta(days=14)).date(), status="completed", prescription_status="finalized", completed_by_user_id=doc["id"],
                             completed_at=when + timedelta(minutes=20), _ts=when))
            chats += [dict(consultation_id=cid, sender_user_id=doc["id"], sender_role="doctor", message="Assalamu alaikum. Please tell me your problem.", message_type="text", read_at=when + timedelta(minutes=1), _ts=when),
                      dict(consultation_id=cid, sender_patient_id=pat["id"], sender_role="patient", message=tmpl[0], message_type="text", read_at=when + timedelta(minutes=2), _ts=when + timedelta(minutes=1))]
            if chance(0.35):
                files.append(dict(branch_id=b, telemedicine_appointment_id=tid, consultation_id=cid, patient_id=pat["id"], file_category=pick(["previous_prescription", "lab_report", "medical_document"]),
                                  file_name=pick(["prescription.jpg", "cbc_report.pdf", "xray.jpg"]), mime_type=pick(["image/jpeg", "application/pdf"]), file_size_bytes=rng.randint(80000, 2400000),
                                  file_url=f"/uploads/telemedicine/{tid}/doc", validation_status="accepted", _ts=when - timedelta(hours=1)))
            for inv in tmpl[5][:2]:
                if chance(0.5):
                    invs.append(dict(consultation_id=cid, patient_id=pat["id"], service_area=ctx.tests[inv]["service_area"], item_name=inv, instructions=None,
                                     billing_status=pick(["pending", "billed"]), status=pick(["ordered", "completed"]), _ts=when + timedelta(minutes=15)))
        elif not future and status != "cancelled":
            cons.append(dict(id=cid, branch_id=b, telemedicine_appointment_id=tid, patient_id=pat["id"], doctor_user_id=doc["id"], connection_status="not_connected", status="no_show", prescription_status="pending", _ts=when))
    for name, rows in (("telemedicine_appointments", appts), ("telemedicine_consultations", cons), ("telemedicine_files", files), ("telemedicine_chat_messages", chats), ("telemedicine_investigation_orders", invs)):
        db.insert(name, rows)


def _transport(db, ctx):
    b = ctx.branch_id
    drivers_emp = [e for e in ctx.employees if e["department_id"] == ctx.depts["TRN"][0]]
    vehicles = [dict(id=uid(), branch_id=b, vehicle_number=n, registration_number=reg, vehicle_type=t, capacity=cap, equipment_available=eq, insurance_details="Comprehensive - Green Delta Insurance",
                     insurance_expiry=TODAY + timedelta(days=rng.randint(20, 300)), fitness_expiry=TODAY + timedelta(days=rng.randint(10, 300)), registration_expiry=TODAY + timedelta(days=rng.randint(60, 700)),
                     fuel_type=fuel, current_status="available", readiness_status="ready", remarks=None)
                for n, reg, t, cap, eq, fuel in [("AMB-01", "Dhaka Metro-Cha 51-2231", "ambulance", 2, ["Oxygen cylinder", "Stretcher", "Suction", "Monitor"], "diesel"),
                                                 ("AMB-02", "Dhaka Metro-Cha 51-2232", "ambulance", 2, ["Oxygen cylinder", "Stretcher"], "diesel"),
                                                 ("AMB-03", "Dhaka Metro-Cha 53-1180", "icu_ambulance", 2, ["Ventilator", "Defibrillator", "Monitor", "Oxygen"], "diesel"),
                                                 ("AMB-04", "Dhaka Metro-Cha 53-1181", "ambulance", 2, ["Oxygen cylinder", "Stretcher"], "cng"),
                                                 ("MB-01", "Dhaka Metro-Cha 15-7781", "microbus", 10, [], "octane"), ("PU-01", "Dhaka Metro-Ta 11-4410", "pickup", 2, [], "diesel")]]
    drivers = []
    for v, e in zip(vehicles, drivers_emp + [None] * 6):
        name = e["full_name"] if e else full(*person("male")[:2])
        drivers.append(dict(id=uid(), branch_id=b, employee_id=e["id"] if e else None, driver_name=name, contact_number=e["phone"] if e else phone(),
                            license_number=f"DK{4410000 + serial('lic')}L{rng.randint(10, 99)}", license_expiry_date=TODAY + timedelta(days=rng.randint(60, 1500)),
                            shift=pick(["day", "night", "rotating"]), availability_status="available", emergency_contact=phone()))
    db.insert("transport_vehicles", vehicles)
    db.insert("transport_drivers", drivers)
    db.update("update transport_vehicles set assigned_driver_id=:d where id=:v", [dict(d=d["id"], v=v["id"]) for v, d in zip(vehicles, drivers)])
    db.update("update transport_drivers set assigned_vehicle_id=:v where id=:d", [dict(d=d["id"], v=v["id"]) for v, d in zip(vehicles, drivers)])
    reqs, trips, scheds, maint, fuel = [], [], [], [], []
    for _ in range(1300):
        when = at(TODAY - timedelta(days=int(365 * (1 - rng.random() ** 1.2))), rng.randint(0, 23), rng.randint(0, 59))
        if when > NOW:
            when = NOW - timedelta(hours=rng.randint(1, 5))
        recent = (NOW - when).total_seconds() < 3 * 3600
        vi = rng.randrange(4)
        v, d = vehicles[vi], drivers[vi]
        rtype = pick(["patient_transport", "patient_transport", "inter_hospital_transfer", "home_pickup", "dead_body_carrier"])
        pat = pick(ctx.patients)
        status = pick(["requested", "vehicle_assigned", "in_transit"]) if recent else pick(["completed"] * 9 + ["cancelled"])
        rid = uid()
        pickup, drop = (pick([a for a, _ in D.AREAS]), "Dhaka Central Hospital") if rtype == "home_pickup" else ("Dhaka Central Hospital", pick(D.HOSPITALS_REFER) if rtype == "inter_hospital_transfer" else pick([a for a, _ in D.AREAS]))
        km = round(rng.uniform(3, 28), 1)
        charge = 2500 if km < 15 else 3500
        reqs.append(dict(id=rid, branch_id=b, request_number=docno("TR", when), request_type=rtype, trip_type="one_way", source_department=pick(["Emergency", "IPD", "OPD"]), patient_id=pat["id"],
                         pickup_location=pickup, dropoff_location=drop, required_at=when + timedelta(minutes=20), urgency=pick(["routine", "urgent", "emergency"]), priority=pick(["normal", "high"]),
                         reason=pick(["Referral for higher care", "Discharge home", "Pickup for dialysis", "CT scan at other centre"]), required_vehicle_type="ambulance", attendant_required=chance(0.4),
                         requested_by_user_id=pick(ctx.by_role["RECEPTIONIST"])["id"], receiving_facility=drop if rtype == "inter_hospital_transfer" else None, status=status,
                         assigned_vehicle_id=v["id"] if status != "requested" else None, assigned_driver_id=d["id"] if status != "requested" else None, billing_required=True,
                         billing_status="billed" if status == "completed" else "pending", _ts=when))
        if status in ("completed", "in_transit", "vehicle_assigned"):
            trips.append(dict(branch_id=b, request_id=rid, trip_number=docno("TRIP", when), vehicle_id=v["id"], driver_id=d["id"], patient_id=pat["id"], pickup_location=pickup, dropoff_location=drop,
                              scheduled_at=when + timedelta(minutes=20), start_time=when + timedelta(minutes=25) if status != "vehicle_assigned" else None,
                              end_time=when + timedelta(minutes=25 + km * 4) if status == "completed" else None, distance_km=money(km if status == "completed" else 0), waiting_minutes=rng.randint(0, 30),
                              priority="normal", status=status, charges={"base": charge, "waiting": 0, "total": charge}, billing_status="billed" if status == "completed" else "pending",
                              completed_by_user_id=None, completed_at=when + timedelta(minutes=25 + km * 4) if status == "completed" else None, posting_policy="manual_review", _ts=when))
    for v in vehicles:
        for k in range(0, 365, 3 if v["vehicle_type"] != "pickup" else 7):
            fd = TODAY - timedelta(days=k)
            q = rng.randint(20, 45)
            fuel.append(dict(branch_id=b, vehicle_id=v["id"], fuel_date=fd, quantity=money(q), fuel_cost=money(q * (114 if v["fuel_type"] == "diesel" else 130 if v["fuel_type"] == "octane" else 43)),
                             odometer_reading=money(85000 + (365 - k) * 60), filled_by=pick(drivers)["driver_name"], expense_category="fuel", _ts=at(fd, 9)))
        for k in range(0, 365, 45):
            sd = TODAY - timedelta(days=k)
            maint.append(dict(branch_id=b, vehicle_id=v["id"], maintenance_type=pick(["Engine oil change", "Brake pad replacement", "Tyre change", "AC servicing", "General servicing"]),
                              service_date=sd, odometer_reading=money(85000 + (365 - k) * 60), workshop_vendor=pick(["Navana Toyota Service", "Rangs Workshop", "Local garage, Tejgaon"]),
                              cost=money(rng.randint(3500, 28000)), next_service_date=sd + timedelta(days=45), status="completed" if sd < TODAY else "scheduled", _ts=at(sd, 11)))
        for k in range(1, 8):
            st = at(TODAY + timedelta(days=k), pick([9, 14, 21]))
            scheds.append(dict(branch_id=b, vehicle_id=v["id"], driver_id=drivers[vehicles.index(v)]["id"], schedule_type=pick(["duty_shift", "booking"]), start_at=st, end_at=st + timedelta(hours=8),
                               status="scheduled", purpose=pick(["Standby at emergency", "Dialysis patient pickup", "Staff shuttle"])))
    for name, rows in (("transport_requests", reqs), ("transport_trips", trips), ("transport_schedules", scheds), ("transport_maintenance", maint), ("transport_fuel_logs", fuel)):
        db.insert(name, rows)


def _bots(db, ctx):
    b = ctx.branch_id
    convs, msgs, intents, answers, recs, audit, gem = [], [], [], [], [], [], []
    rules = [("fever", "Medicine", "Medicine / Internal Medicine doctor"), ("chest pain", "Cardiology", "Cardiologist"), ("pregnancy", "Gynaecology & Obstetrics", "Gynecology / Obstetrics doctor"),
             ("skin rash", "Dermatology", "Dermatologist"), ("child fever", "Paediatrics", "Pediatrician"), ("tooth pain", "Dental", "Dentist"), ("back pain", "Orthopaedics", "Orthopaedic surgeon"),
             ("sugar", "Endocrinology", "Diabetes specialist")]
    for p in sample(ctx.patients, 450):
        when = at(TODAY - timedelta(days=rng.randint(0, 200)), rng.randint(7, 23), rng.randint(0, 59))
        kw, dept, dtype = pick(rules)
        cid = uid()
        urgent = kw == "chest pain" and chance(0.4)
        convs.append(dict(id=cid, branch_id=b, patient_id=p["id"], title="Patient assistant chat", current_intent=pick(["symptom_check", "appointment_booking"]), state="responded",
                          intake={"main_symptom": kw, "duration": pick(["2 days", "1 week", "3 weeks"]), "severity": pick(["mild", "moderate", "severe"])},
                          recommended_department=dept, recommended_doctor_type=dtype, safety_level="urgent" if urgent else "normal", gemini_calls_today=0, _ts=when))
        script = [("patient", "I have symptoms"), ("bot", "Please describe your main symptom."), ("patient", f"I have {kw}"), ("bot", "How long have you had it?"),
                  ("patient", pick(["2 days", "1 week", "3 weeks"])), ("bot", f"Based on your answers, a {dtype} at {dept} department is recommended. Would you like to book an appointment?")]
        for i, (s, c) in enumerate(script):
            msgs.append(dict(conversation_id=cid, patient_id=p["id"], sender=s, message_type="text", content=c, payload={}, gemini_used=False, _ts=when + timedelta(seconds=20 * i)))
        intents.append(dict(conversation_id=cid, patient_id=p["id"], intent="symptom_check", confidence=rng.randint(70, 98), source="local", _ts=when))
        answers.append(dict(conversation_id=cid, patient_id=p["id"], field_name="main_symptom", answer=kw, _ts=when + timedelta(seconds=40)))
        recs.append(dict(conversation_id=cid, patient_id=p["id"], intent="symptom_check", department="Emergency" if urgent else dept, doctor_type="Emergency department" if urgent else dtype,
                         reason="Chest pain can be serious; please visit emergency now." if urgent else f"{kw.title()} is usually assessed by {dtype}.", safety_level="urgent" if urgent else "normal",
                         payload={"doctors": []}, _ts=when + timedelta(minutes=2)))
        audit.append(dict(conversation_id=cid, patient_id=p["id"], branch_id=b, action="recommendation.created", payload={"department": dept}, _ts=when + timedelta(minutes=2)))
        if chance(0.15):
            gem.append(dict(branch_id=b, patient_id=p["id"], conversation_id=cid, model_name="gemini-2.0-flash", prompt_context={"intent": "symptom_check"}, response_summary="Triage suggestion returned",
                            status="success", called_at=when + timedelta(minutes=1), _ts=when + timedelta(minutes=1)))
    for name, rows in (("patient_bot_conversations", convs), ("patient_bot_messages", msgs), ("patient_bot_intents", intents), ("patient_bot_intake_answers", answers),
                       ("patient_bot_recommendations", recs), ("patient_bot_audit_logs", audit), ("gemini_api_logs", gem)):
        db.insert(name, rows)
    sconv, smsg, saudit = [], [], []
    qa = [("How many patients are admitted today?", "hospital_summary", "IPD"), ("Show today's OPD collection", "hospital_summary", "Billing"), ("Where do I register a new patient?", "navigation", "patients"),
          ("How to finalize a prescription?", "navigation", "opd"), ("Which medicines are below reorder level?", "inventory_lookup", "pharmacy")]
    for u in sample(ctx.users, 120):
        when = at(TODAY - timedelta(days=rng.randint(0, 90)), rng.randint(9, 20))
        q, intent, mod = pick(qa)
        cid = uid()
        sconv.append(dict(id=cid, branch_id=b, user_id=u["id"], title=q[:60], context={"module": mod}, _ts=when))
        smsg += [dict(conversation_id=cid, sender="user", message=q, meta={}, _ts=when), dict(conversation_id=cid, sender="bot", message=f"Open the {mod} module from the left menu to see this.", meta={}, _ts=when + timedelta(seconds=3))]
        saudit.append(dict(branch_id=b, user_id=u["id"], conversation_id=cid, question=q, intent=intent, source_module=mod, used_database=intent != "navigation", used_gemini=False,
                           response_summary="Answered from hospital data" if intent != "navigation" else "Navigation help", _ts=when))
    db.insert("staff_bot_conversations", sconv)
    db.insert("staff_bot_messages", smsg)
    db.insert("staff_bot_audit_logs", saudit)


def _scanner(db, ctx):
    b = ctx.branch_id
    codes, events = [], []
    for p in ctx.patients:
        codes.append(dict(branch_id=b, code_value=p["patient_number"], code_type="code39", purpose="patient_id_card", record_type="patient", record_id=p["id"], display_value=p["patient_number"], meta={}))
    for p in sample(ctx.patients, 3500):
        when = at(TODAY - timedelta(days=rng.randint(0, 120)), rng.randint(8, 21), rng.randint(0, 59))
        u = pick(ctx.by_role["RECEPTIONIST"] + ctx.by_role["BILLING_STAFF"] + ctx.by_role["PHARMACIST"])
        ok = chance(0.97)
        events.append(dict(branch_id=b, user_id=u["id"], scanned_code=p["patient_number"], normalized_code=p["patient_number"], module=pick(["patients", "billing", "pharmacy", "opd"]),
                           action="lookup", record_type="patient", record_id=p["id"] if ok else None, success="true" if ok else "false", message=None if ok else "Code not readable",
                           device_label=pick(["Front desk scanner 1", "Front desk scanner 2", "Billing scanner", "Pharmacy scanner"]), location_label="Ground floor", meta={}, _ts=when))
    db.insert("scan_codes", codes)
    db.insert("scan_events", events)
    db.insert("scan_settings", [dict(branch_id=b, setting_key="default", setting_value={"enabled": True, "symbology": ["code39", "qr"], "beep": True, "auto_open_record": True})])


def _partners(db, ctx):
    b = ctx.branch_id
    progs = [("BRAC-STAFF", "BRAC Bank Staff Health Scheme", "corporate", "BRAC Bank PLC", "percentage", 15), ("GP-CARE", "Grameenphone Employee Care", "corporate", "Grameenphone Ltd", "percentage", 20),
             ("FF-WELFARE", "Freedom Fighter Welfare", "community", "Ministry of Liberation War Affairs", "percentage", 30), ("SENIOR-65", "Senior Citizen Card", "community", None, "percentage", 10),
             ("POOR-FUND", "Poor Patient Welfare Fund", "charity", "Hospital Welfare Committee", "percentage", 50), ("STAFF-FAMILY", "DCH Staff & Family", "staff", "Dhaka Central Hospital", "percentage", 25)]
    rows = [dict(branch_id=b, code=c, title=t, partner_type=pt, organization_name=o, description=f"{t} discount programme", discount_type=dt, discount_value=money(v),
                 service_scope=["laboratory", "radiology", "opd"], evidence_types=["employee_id"] if pt == "corporate" else ["nid", "certificate"], approval_required=pt in ("charity", "community"),
                 valid_from=START, valid_until=TODAY + timedelta(days=365), service_policies=[{"service_area": "laboratory", "discount_value": v}, {"service_area": "radiology", "discount_value": v}])
            for c, t, pt, o, dt, v in progs]
    db.insert("partner_programs", rows)
    enroll = []
    for p in sample(ctx.patients, 380):
        prog = pick(rows)
        st = pick(["verified", "verified", "verified", "pending", "rejected"])
        enroll.append(dict(branch_id=b, patient_id=p["id"], partner_program_id=prog["id"], member_identifier=f"{prog['code']}-{rng.randint(10000, 99999)}", relationship_type=pick(["self", "self", "spouse", "child", "parent"]),
                           evidence_type=prog["evidence_types"][0], evidence_reference=f"DOC-{rng.randint(100000, 999999)}", issuer_or_committee=prog["organization_name"], status=st,
                           verified_by=ctx.accountant["id"] if st != "pending" else None, verified_at=NOW - timedelta(days=rng.randint(1, 200)) if st != "pending" else None,
                           rejection_reason="Document expired" if st == "rejected" else None))
    db.insert("patient_partner_enrollments", enroll)


def _settings(db, ctx):
    b = ctx.branch_id
    db.insert("blood_bank_settings", [dict(branch_id=b, setting_key=k, setting_value=v) for k, v in {
        "expiry_alert_days": {"value": 5}, "crossmatch_validity_hours": {"value": 72}, "donor_deferral_days": {"male": 90, "female": 120}, "mandatory_tests": {"tests": ["HIV", "HBsAg", "HCV", "VDRL", "MP"]}}.items()])
    db.insert("notification_settings", [dict(branch_id=b, setting_key=k, setting_value=v) for k, v in {
        "channels": {"in_app": True, "sms": True, "email": False}, "sms_gateway": {"provider": "SSL Wireless", "sender_id": "DCH"}, "escalation": {"after_minutes": 60}}.items()])
    db.insert("staff_bot_settings", [dict(branch_id=b, setting_key="default", setting_value={"enabled": True, "use_database": True, "use_gemini": False})])
    db.insert("catering_settings", [dict(branch_id=b, setting_key=k, setting_value=v, description=d) for k, v, d in [("meal_cutoff_minutes", "60", "Order cutoff before serving"),
                                     ("staff_meal_price", "80", "Subsidised staff lunch price (BDT)"), ("cabin_diet_billable", "true", "Bill cabin patients for diet")]])
    db.insert("transport_settings", [dict(branch_id=b, setting_key=k, setting_value=v, description=d) for k, v, d in [("base_fare_within_dhaka", "2500", "Ambulance fare within Dhaka (BDT)"),
                                      ("per_km_outside_dhaka", "60", "Per km beyond city limits"), ("icu_ambulance_fare", "8000", "ICU ambulance base fare")]])
    db.insert("telemedicine_settings", [dict(branch_id=b, setting_key=k, setting_value=v, description=d) for k, v, d in [("video_provider", "jitsi", "Video platform"),
                                         ("consent_terms_version", "v1.2", "Current consent version"), ("fee_discount_percentage", "20", "Discount vs physical OPD fee")]])
    from app.core.module_registry import MODULE_CATALOG
    rows = []
    for d in MODULE_CATALOG:
        rows.append(dict(branch_id=b, module_code=d.code, module_name=d.name, version="1.0.0", enabled=d.default_enabled, activation_status="active" if d.default_enabled else "disabled",
                         phase=d.phase, tenant_scope="single", branch_scope="branch", route_manifest={"prefix": f"/{d.code.lower()}"},
                         event_manifest={"created": f"{d.code}.created", "status_changed": f"{d.code}.status_changed"},
                         permission_manifest={"actions": ["view", "create", "update", "approve", "export"]}, report_manifest={"worklist": True, "throughput": True, "exceptions": True},
                         config_schema={"branch_scoped": True}, ai_capabilities={"enabled": False, "assistive_only": True}, data_classification="clinical" if d.code in ("M03", "M07", "M08") else "operational", compatibility_range=">=1.0.0", owner="Hospital IT",
                         approved_by=ctx.super_id if d.default_enabled else None, approved_at=at(START, 10) if d.default_enabled else None))
    db.insert("module_registry_entries", rows)


def _notifications_and_audit(db, ctx):
    b = ctx.branch_id
    templates = [
        ("Lab report ready", "CBC report for {p} is verified and ready.", "lab", "laboratory", "/laboratory", "Open Lab", "laboratory.view", "instant", "LAB_TECHNICIAN"),
        ("Critical lab value", "Potassium 6.4 mmol/L for {p}. Please review urgently.", "clinical", "laboratory", "/laboratory", "Open Lab", "laboratory.view", "system_alert", "DOCTOR"),
        ("New OPD patient in queue", "{p} is waiting in your queue.", "clinical", "opd", "/opd/visits", "Open OPD", "opd.view", "instant", "DOCTOR"),
        ("Payment due", "{p} has an outstanding due on invoice.", "billing", "billing", "/billing/due-payments", "Process Payment", "billing.view", "payment_due", "BILLING_STAFF"),
        ("Medicine below reorder level", "Napa 500 mg stock is below reorder level.", "inventory", "inventory", "/pharmacy", "Review Items", "inventory.view", "system_alert", "PHARMACIST"),
        ("Nursing task due", "Vitals check due for {p}.", "nursing", "ipd", "/ipd", "Complete Task", "ipd.nursing_note.create", "task_assignment", "NURSE"),
        ("Leave request pending", "A leave request is awaiting your approval.", "hr", "hr", "/hr/leave", "Open Leave", "hr.leave.manage", "approval_request", "HR_MANAGER"),
        ("Payroll ready for review", "Monthly payroll has been calculated.", "payroll", "hr", "/hr/payroll", "Review Payroll", "payroll.view", "approval_request", "PAYROLL_OFFICER"),
        ("Voucher awaiting approval", "A journal voucher is awaiting approval.", "accounting", "accounting", "/accounting", "Open Accounting", "accounting.view", "approval_request", "ACCOUNTANT"),
        ("Emergency arrival", "Red triage patient {p} arrived at emergency.", "clinical", "er", "/er", "Open ER", "er.view", "system_alert", "DOCTOR"),
    ]
    notes, nlogs = [], []
    for _ in range(5200):
        title, msg, cat, mod, route, label, perm, ntype, role = pick(templates)
        recipients = ctx.by_role.get(role) or ctx.doctors
        u = pick(recipients)
        p = pick(ctx.patients)
        when = NOW - timedelta(minutes=int(60 * 24 * 60 * rng.random() ** 2))
        st = pick(["read", "read", "read", "unread", "dismissed", "action_required"]) if (NOW - when).days > 1 else pick(["unread", "unread", "read", "action_required"])
        nid = uid()
        notes.append(dict(id=nid, branch_id=b, recipient_user_id=u["id"], title=title, message=msg.format(p=f"{p['first_name']} {p['last_name']}"), category=cat, module=mod,
                          priority="high" if ntype == "system_alert" else pick(["medium", "informational"]), status=st, notification_type=ntype, source_key=f"{mod}:{nid.hex[:8]}",
                          related_record_type="patient", related_record_id=p["id"], related_display=p["patient_number"], route=route, action_label=label, action_permission=perm,
                          read_at=when + timedelta(minutes=rng.randint(1, 120)) if st in ("read", "dismissed") else None, dismissed_at=when + timedelta(hours=2) if st == "dismissed" else None,
                          meta={}, _ts=when))
        nlogs.append(dict(branch_id=b, notification_id=nid, user_id=u["id"], action="notification.created", module=mod, detail={"source_key": notes[-1]["source_key"]}, _ts=when))
        if st in ("read", "dismissed"):
            nlogs.append(dict(branch_id=b, notification_id=nid, user_id=u["id"], action=f"notification.{st}", module=mod, detail={}, _ts=notes[-1]["read_at"]))
    db.insert("notifications", notes)
    db.insert("notification_audit_logs", nlogs)
    logs = []
    agents = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edge/131.0"]
    for u in ctx.users:
        for _ in range(rng.randint(20, 60)):
            when = NOW - timedelta(minutes=int(60 * 24 * 120 * rng.random()))
            logs.append(dict(user_id=u["id"], action="auth.login", module="auth", entity_type="user", entity_id=str(u["id"]), detail={"username": u["username"]},
                             ip_address=f"192.168.10.{rng.randint(20, 220)}", user_agent=pick(agents), created_at=when))
    for p in ctx.patients:
        logs.append(dict(user_id=p.get("created_by"), action="patient.create", module="patients", entity_type="patient", entity_id=str(p["id"]), detail={"patient_number": p["patient_number"]},
                         ip_address=f"192.168.10.{rng.randint(20, 60)}", user_agent=pick(agents), created_at=p["created_at"]))
    for inv in sample(ctx.invoices, min(15000, len(ctx.invoices))):
        logs.append(dict(user_id=inv["billed_by_user_id"], action="billing.invoice.create", module="billing", entity_type="billing_invoice", entity_id=str(inv["id"]),
                         detail={"invoice_number": inv["invoice_number"], "total": float(inv["total_amount"])}, ip_address=f"192.168.10.{rng.randint(60, 90)}", user_agent=pick(agents), created_at=inv["created_at"]))
    for v in sample(ctx.visits, 8000):
        logs.append(dict(user_id=v["consulting_doctor_user_id"], action="opd.visit.status.update", module="opd", entity_type="opd_visit", entity_id=str(v["id"]),
                         detail={"visit_number": v["visit_number"], "status": v["status"]}, ip_address=f"192.168.10.{rng.randint(100, 160)}", user_agent=pick(agents), created_at=v["created_at"]))
    db.insert("audit_logs", logs)


def _extras(db, ctx):
    """Tables that would otherwise only get generic filler rows."""
    b = ctx.branch_id
    db.update("""insert into configuration_profile_versions (id, profile_id, version, snapshot, created_by, updated_by, created_at, updated_at, is_active)
                 select gen_random_uuid(), id, version, json_build_object('name', name, 'scope', scope, 'target_type', target_type, 'target_id', target_id, 'payload', payload),
                        created_by, updated_by, created_at, created_at, true from configuration_profiles""")
    shortcuts = []
    for d in ctx.doctors:
        tmpls = D.RX_TEMPLATES.get(d["_dept"]) or []
        for t in tmpls[: rng.randint(2, 4)]:
            shortcuts.append(dict(owner_id=d["id"], branch_id=b, kind="medicine", name=t[3][:150],
                                  content={"items": [{"name": r[0], "instruction": f"{r[1]} | {r[2]} | {r[3]} | Oral | {r[4]}"} for r in t[4]]}))
            if t[5]:
                shortcuts.append(dict(owner_id=d["id"], branch_id=b, kind="investigation", name=f"Workup: {t[3]}"[:150], content={"items": list(t[5])}))
            shortcuts.append(dict(owner_id=d["id"], branch_id=b, kind="advice", name=f"Advice: {t[3]}"[:150], content={"text": t[6]}))
    db.insert("prescription_shortcuts", shortcuts)
    lab_att = []
    for o in sample([o for o in ctx.lab_orders if o["status"] in ("completed", "verified")], 2200):
        lab_att.append(dict(order_id=o["id"], file_name=f"{o['order_number']}.pdf", mime_type="application/pdf", url=f"/uploads/laboratory/{o['id']}/report.pdf",
                            file_size_bytes=rng.randint(60000, 420000), created_by_user_id=o["completed_by_user_id"], _ts=o["completed_at"]))
    db.insert("lab_attachments", lab_att)
    rad_att = []
    for o in sample([o for o in ctx.rad_orders if o["status"] in ("completed", "verified")], 2600):
        ext, mime = ("pdf", "application/pdf") if o["modality"] in ("ECG", "Echo") else ("jpg", "image/jpeg")
        rad_att.append(dict(order_id=o["id"], file_name=f"{o['modality'].lower()}_{o['order_number'][-8:]}.{ext}", mime_type=mime, url=f"/uploads/radiology/{o['id']}/image.{ext}",
                            file_size_bytes=rng.randint(150000, 3500000), created_by_user_id=o["completed_by_user_id"], _ts=o["completed_at"]))
    db.insert("radiology_attachments", rad_att)
    reviews = []
    pharm, mgr = ctx.by_role["PHARMACIST"], ctx.by_role["INVENTORY_MANAGER"]
    meds = list(ctx.meds.values())
    for _ in range(260):
        m = pick(meds)
        when = NOW - timedelta(days=rng.randint(0, 300), hours=rng.randint(0, 10))
        kind = pick(["adjustment", "adjustment", "expiry_write_off", "damage"])
        st = pick(["approved", "approved", "approved", "rejected"]) if (NOW - when).days > 3 else "pending"
        qty = rng.choice([2, 5, 10, 10, 20, 30])
        reviews.append(dict(branch_id=b, kind=kind, status=st, submitted_by_id=pick(pharm)["id"],
                            details={"medicine_id": str(m["id"]), "medicine_name": m["name"], "quantity": -qty if kind != "adjustment" or chance(0.7) else qty,
                                     "reason": {"adjustment": pick(["Physical count mismatch", "Cycle count correction"]), "expiry_write_off": "Batch expired",
                                                "damage": pick(["Strip damaged", "Bottle broken", "Water damage in store"])}[kind]},
                            reviewed_by_id=pick(mgr)["id"] if st != "pending" else None, review_note=("Verified with stock card" if st == "approved" else "Recount required") if st != "pending" else None,
                            reviewed_at=(when + timedelta(hours=rng.randint(2, 30))).isoformat() if st != "pending" else None, _ts=when))
    db.insert("pharmacy_stock_reviews", reviews)
    ext = []
    for v in sample([v for v in ctx.visits if v["status"] in ("completed", "prescribed")], 180):
        kind = pick(["collection", "collection", "refund"])
        amt = rng.choice([500, 700, 800, 1000, 1200])
        ref = f"{pick(['BKASH', 'NAGAD', 'CARD'])}{rng.getrandbits(36):09X}"
        ext.append(dict(visit_id=v["id"], kind=kind, amount=money(amt), request_key=f"ext-{v['id'].hex[:12]}-{kind}",
                        reason="Fee collected via hospital merchant account before registration" if kind == "collection" else "Consultation cancelled by doctor; fee returned",
                        settlement_snapshot={"method": ref[:5].lower(), "reference": ref, "amount": amt, "settled_at": v["created_at"].isoformat()}, _ts=v["created_at"]))
    db.insert("opd_external_payments", ext)
    prs = []
    for r in ctx.receivings:
        rd = r["received_date"]
        prs.append(dict(item_id=r["item_id"], supplier_id=r["supplier_id"], department="Central Store", requested_quantity=r["quantity"], priority=pick(["normal"] * 4 + ["urgent"]),
                        expected_date=rd, status="received", note="Monthly replenishment", requested_by=pick(ctx.by_role["INVENTORY_STAFF"])["id"],
                        approved_by=pick(ctx.by_role["INVENTORY_MANAGER"])["id"], created_by=r["created_by"], updated_by=r["updated_by"], _ts=at(rd - timedelta(days=rng.randint(4, 9)), 12)))
    db.insert("purchase_requests", prs)

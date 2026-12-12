"""IPD (bed timeline simulation), ER, OT, blood bank and catering."""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from . import bd_data as D
from .clinical import _collect, _new_patient, _payment_method
from .core import NOW, START, TODAY, Inserter, at, chance, jitter, money, pick, rng, serial, uid
from .helpers import docno, full, person, phone


def build(db: Inserter, ctx) -> None:
    _ipd(db, ctx)
    _er(db, ctx)
    _ot(db, ctx)
    _blood(db, ctx)
    _catering(db, ctx)


def _doctor(ctx, dept):
    pool = [d for d in ctx.doctors if d["_dept"] == dept and d["_fee"]]
    return pick(pool or ctx.doctors)


def _ipd(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    beds = []
    for ward, prefix, btype, count, rate in D.WARDS:
        for i in range(1, count + 1):
            beds.append(dict(id=uid(), branch_id=b, ward_name=ward, bed_number=f"{prefix}-{i:02d}", bed_type=btype, daily_rate=money(rate), status="available", note=None,
                             _ts=at(START - timedelta(days=60), 9)))
    cases_by_ward = defaultdict(list)
    for c in D.IPD_CASES:
        cases_by_ward[c[4]].append(c)
    admissions, movements, stays, notes, nursing, orders, med_admin, tasks, staff, handovers, timeline = ([] for _ in range(11))
    invoices, items, payments, events, advances = [], [], [], [], []
    out = dict(payments=payments, events=events)
    nurses, receptionists, billing = ctx.by_role["NURSE"], ctx.by_role["RECEPTIONIST"], ctx.by_role["BILLING_STAFF"]
    med_names = list(ctx.meds)
    for bed in beds:
        cursor = at(START, 10) + timedelta(hours=rng.randint(0, 96))
        btype = bed["bed_type"]
        pool = cases_by_ward.get("Cabin" if btype == "Cabin" else btype, []) or cases_by_ward["General"]
        if bed["ward_name"].endswith("(Female)"):
            pool = [c for c in pool if True]
        while cursor < NOW:
            dx, dept, avg, discharge_dx, _ = pick(pool if btype not in ("General", "Cabin") else D.IPD_CASES if btype == "Cabin" and chance(0.5) else pool)
            stay = max(1, int(rng.gauss(avg, avg * 0.35)))
            admitted = cursor
            discharge = admitted + timedelta(days=stay, hours=rng.randint(-4, 6))
            current = discharge > NOW
            gender = "female" if ("Female" in bed["ward_name"] or btype == "Maternity" or dept == "GYN") else ("male" if "Male" in bed["ward_name"] else None)
            age = rng.randint(0, 1) if "Neonatal" in dx else rng.randint(1, 12) if btype == "Pediatric" else rng.randint(18, 40) if dept == "GYN" else rng.randint(25, 85)
            candidates = [p for p in rng.sample(ctx.patients, 25) if (gender is None or p["gender"] == gender) and ((age < 13) == (p["_age"] < 13))]
            pat = candidates[0] if candidates else _new_patient(ctx, admitted - timedelta(hours=2), age)
            doc = _doctor(ctx, dept)
            nurse = pick(nurses)
            aid = uid()
            status = "admitted" if current else "discharged"
            adm = dict(id=aid, branch_id=b, patient_id=pat["id"], admission_number=docno("IPD", admitted), admitted_at=admitted,
                       admission_type="Emergency" if chance(0.45) else "general", ward_name=bed["ward_name"], bed_number=bed["bed_number"], bed_id=bed["id"],
                       attending_doctor_name=doc["full_name"], attending_doctor_user_id=doc["id"], assigned_nurse_user_id=nurse["id"], diagnosis=dx,
                       daily_charge=bed["daily_rate"], advance_amount=money(0), status=status, expected_discharge_date=(admitted + timedelta(days=avg)).date(),
                       discharged_at=None if current else discharge, discharge_condition=None if current else pick(D.DISCHARGE_CONDITIONS),
                       discharge_diagnosis=None if current else discharge_dx,
                       discharge_summary=None if current else f"Admitted with {dx.lower()}. Managed conservatively with IV fluids, antibiotics and supportive care. Condition improved; discharged with advice.",
                       discharge_note=None if current else "Follow up in OPD after 7 days with reports.", discharged_by_user_id=None if current else doc["id"],
                       admitted_by_user_id=pick(receptionists)["id"], admission_source=pick(["opd", "er", "er", "direct", "referral"]), department_name=ctx.depts[dept][1],
                       payment_type=pick(["cash", "cash", "cash", "insurance", "corporate"]), patient_condition=pick(["Stable", "Stable", "Serious", "Critical"]) if btype in ("ICU", "CCU", "HDU") else "Stable",
                       billing_status="unbilled" if current else "billed", discharge_status=("discharge_planned" if current and chance(0.15) else "not_planned") if current else "discharged",
                       pharmacy_clearance_status="pending" if current else "cleared", lab_clearance_status="pending" if current else "cleared",
                       radiology_clearance_status="pending" if current else "cleared", created_by=receptionist_id(ctx), _ts=admitted, _pat=pat, _doc=doc, _dept=dept)
            admissions.append(adm)
            end = NOW if current else discharge
            days = max(1, (end.date() - admitted.date()).days)
            movements.append(dict(admission_id=aid, movement_type="admission", moved_at=admitted, to_ward_name=bed["ward_name"], to_bed_number=bed["bed_number"],
                                  note=f"Admitted under {doc['full_name']}", moved_by_user_id=adm["admitted_by_user_id"], _ts=admitted))
            stays.append(dict(admission_id=aid, bed_id=bed["id"], ward_name=bed["ward_name"], bed_number=bed["bed_number"], daily_rate=bed["daily_rate"],
                              started_at=admitted, ended_at=None if current else discharge, estimated=current, _ts=admitted))
            staff.append(dict(admission_id=aid, staff_user_id=doc["id"], staff_name=doc["full_name"], role_type="doctor", assignment_type="primary",
                              assigned_at=admitted, ended_at=None if current else discharge, assigned_by_user_id=adm["admitted_by_user_id"], ward_name=bed["ward_name"],
                              bed_number=bed["bed_number"], department_name=adm["department_name"], schedule_status="active" if current else "completed", _ts=admitted))
            staff.append(dict(admission_id=aid, staff_user_id=nurse["id"], staff_name=nurse["full_name"], role_type="nurse", assignment_type="primary",
                              shift_name=pick(["morning", "evening", "night"]), assigned_at=admitted, ended_at=None if current else discharge,
                              assigned_by_user_id=adm["admitted_by_user_id"], ward_name=bed["ward_name"], bed_number=bed["bed_number"], _ts=admitted))
            detailed = (NOW - admitted).days < 120
            if not current:
                movements.append(dict(admission_id=aid, movement_type="discharge", moved_at=discharge, from_ward_name=bed["ward_name"], from_bed_number=bed["bed_number"],
                                      note="Discharged home", moved_by_user_id=doc["id"], _ts=discharge))
            # clinical content (detailed for recent/current admissions)
            n_days = min(days, 8) if detailed else min(days, 2)
            meds = rng.sample(med_names, 3)
            for k, name in enumerate(["Ceftron", "Normal Saline", "Nexum IV"] if btype != "Pediatric" else ["Napa Syrup", "Orsaline-N", "Zinc B"]):
                oid = uid()
                orders.append(dict(id=oid, admission_id=aid, order_type="medication", service_area="pharmacy", item_name=f"{name} {ctx.meds[name]['strength']}",
                                   dose=pick(["1 g", "1 vial", "1000 ml", "1 tab", "5 ml"]), route=pick(["IV", "IV", "Oral"]), frequency=pick(["12 hourly", "8 hourly", "Once daily"]),
                                   duration=f"{min(days, 7)} days", quantity=money(min(days, 7) * 2), priority="routine", status="active" if current else "completed",
                                   billing_status="unbilled" if current else "billed", ordered_by_user_id=doc["id"], ordered_at=admitted + timedelta(hours=1), _ts=admitted + timedelta(hours=1)))
                if detailed:
                    for d in range(n_days):
                        when = admitted + timedelta(days=d, hours=8 + 12 * (k % 2))
                        if when > NOW:
                            break
                        med_admin.append(dict(admission_id=aid, order_id=oid, medicine_name=orders[-1]["item_name"], dose=orders[-1]["dose"], route=orders[-1]["route"],
                                              frequency=orders[-1]["frequency"], scheduled_at=when, administered_at=jitter(when, 40) if chance(0.93) else None,
                                              status="administered" if chance(0.93) else pick(["held", "skipped", "refused"]), administered_by_user_id=nurse["id"], _ts=when))
            for test in rng.sample(["Complete Blood Count", "Serum Creatinine", "Serum Electrolytes", "Random Blood Sugar", "CRP", "Chest X-Ray (PA View)"], 2):
                orders.append(dict(admission_id=aid, order_type="lab" if ctx.tests[test]["service_area"] == "laboratory" else "radiology", service_area=ctx.tests[test]["service_area"],
                                   item_name=test, quantity=money(1), priority=pick(["routine", "urgent"]), status="completed", billing_status="unbilled" if current else "billed",
                                   ordered_by_user_id=doc["id"], ordered_at=admitted + timedelta(hours=2), _ts=admitted + timedelta(hours=2)))
            for d in range(n_days):
                day_t = admitted + timedelta(days=d)
                if day_t > NOW:
                    break
                notes.append(dict(admission_id=aid, note_type="progress_note" if d else "admission_note", title="Daily progress note" if d else "Admission note",
                                  note=f"Day {d + 1}: " + pick(["Patient is clinically improving.", "Afebrile, vitals stable.", "Complains of mild weakness, eating well.",
                                                                "Pain reduced, mobilising.", "Continue current management."]), diagnosis=dx,
                                  treatment_plan="Continue IV antibiotics and fluids; monitor vitals 4 hourly.", version=1, authored_by_user_id=doc["id"],
                                  authored_at=day_t + timedelta(hours=10), _ts=day_t + timedelta(hours=10)))
                for h in (8, 20) if detailed else (8,):
                    t = day_t.replace(hour=h)
                    if t > NOW:
                        break
                    sbp = rng.randint(100, 150)
                    nursing.append(dict(admission_id=aid, note_type="nursing_note", note=pick(["Vitals checked, patient resting.", "IV line patent.", "Medication given as charted.", "Patient slept well."]),
                                        temperature=money(round(rng.uniform(36.4, 38.3), 1)), pulse=rng.randint(68, 112), respiratory_rate=rng.randint(14, 26), systolic_bp=sbp,
                                        diastolic_bp=rng.randint(60, 95), spo2=rng.randint(92, 99), pain_score=rng.randint(0, 6), intake_ml=money(rng.randint(800, 2400)),
                                        output_ml=money(rng.randint(600, 2000)), fall_risk=pick(["low", "low", "moderate", "high"]), abnormal_alert=sbp > 145,
                                        recorded_by_user_id=nurse["id"], recorded_at=t, _ts=t))
            if current:
                for k in range(rng.randint(1, 3)):
                    due = NOW + timedelta(hours=rng.randint(-3, 8))
                    tasks.append(dict(admission_id=aid, assigned_nurse_user_id=nurse["id"], task_type=pick(["observation", "medication", "dressing", "sample_collection"]),
                                      title=pick(["Check vitals", "Give 2 pm medication", "Change dressing", "Collect blood sample", "Monitor urine output"]),
                                      ward_name=bed["ward_name"], bed_number=bed["bed_number"], shift_name=pick(["morning", "evening", "night"]), due_at=due,
                                      status="pending" if due > NOW else pick(["completed", "pending"]), _ts=NOW - timedelta(hours=6)))
                handovers.append(dict(admission_id=aid, handover_type="nursing", shift_name="morning", summary=f"{pat['first_name']} {pat['last_name']} - {dx}. Stable overnight.",
                                      pending_items="Morning bloods pending", sender_user_id=nurse["id"], receiver_user_id=pick(nurses)["id"], handed_over_at=NOW.replace(hour=8, minute=0),
                                      status=pick(["pending_ack", "acknowledged"]), patient_condition="Stable", active_diagnosis=dx, _ts=NOW.replace(hour=8, minute=0)))
            for et, title, t in (("admission", "Patient admitted", admitted), ("discharge", "Patient discharged", None if current else discharge)):
                if t:
                    timeline.append(dict(admission_id=aid, event_type=et, title=title, detail=f"{bed['ward_name']} / {bed['bed_number']}", occurred_at=t, actor_user_id=doc["id"], _ts=t))
            # advance + final invoice (discharged) / advance only (current)
            adv_amt = rng.choice([5000, 10000, 20000, 30000, 50000]) if bed["bed_type"] != "General" or chance(0.5) else 0
            if adv_amt:
                advances.append(dict(branch_id=b, patient_id=pat["id"], receipt_number=docno("ADV", admitted + timedelta(minutes=30)), source_module="ipd", amount=money(adv_amt),
                                     adjusted_amount=money(0 if current else adv_amt), refunded_amount=money(0), balance_amount=money(adv_amt if current else 0),
                                     payment_method=pick(["cash", "cash", "card", "mobile_banking"]), status="active" if current else "adjusted",
                                     collected_by_user_id=pick(billing)["id"], note=f"Advance against {adm['admission_number']}", _ts=admitted + timedelta(minutes=30)))
                adm["advance_amount"] = money(adv_amt)
            if not current:
                lines = [(f"Bed charge - {bed['ward_name']} ({days} days)", float(bed["daily_rate"]) * days),
                         ("Nursing care", 500.0 * days), ("Doctor visit (indoor)", 1000.0 * min(days, 10)), ("Service charge", 1000.0),
                         ("Medicines & IV fluids", float(rng.randint(1500, 9000) * max(1, days // 2))), ("Investigations (indoor)", float(rng.choice([1200, 2400, 3500, 5200])))]
                if btype in ("ICU", "CCU", "HDU"):
                    lines.append(("Oxygen & monitoring", 100.0 * 24 * min(days, 5)))
                total = sum(x[1] for x in lines)
                disc = round(total * 0.05) if chance(0.2) else 0
                inv_id = uid()
                bill_t = discharge - timedelta(hours=2)
                due = 0 if chance(0.92) else round((total - disc) * 0.15)
                inv = dict(id=inv_id, branch_id=b, patient_id=pat["id"], invoice_number=docno("INV", bill_t), sub_total=money(total), discount_percentage=money(5 if disc else 0),
                           discount_amount=money(disc), invoice_discount_amount=money(disc), item_discount_amount=money(0), total_amount=money(total - disc), referred_doctor_amount=money(0),
                           billed_by_user_id=pick(billing)["id"], status="posted", paid_amount=money(total - disc - due), due_amount=money(due),
                           payment_status="paid" if not due else "partial", refunded_amount=money(0), source_ipd_admission_id=aid, source_module="ipd", billing_stage="discharge",
                           billing_type_id=ctx.btype["IPD"]["id"], billing_type_name=ctx.btype["IPD"]["name"], billing_department=adm["department_name"],
                           discount_reason="Management discount" if disc else None, _ts=bill_t)
                invoices.append(inv)
                events.append(dict(branch_id=b, invoice_id=inv_id, actor_id=inv["billed_by_user_id"], kind="invoice_created", snapshot={"total": float(total - disc)}, _ts=bill_t))
                for name, amt in lines:
                    items.append(dict(invoice_id=inv_id, service_name=name, quantity=money(1), unit_price=money(amt), line_total=money(amt), discount_percentage=money(0),
                                      discount_amount=money(0), doctor_share_percentage=money(0), doctor_share_amount=money(0), source_module="ipd", billing_type_name="Indoor Services",
                                      billing_department=adm["department_name"], bed_charge_date=discharge.date() if name.startswith("Bed") else None, _ts=bill_t))
                pay_amt = total - disc - due
                if pay_amt > 0:
                    _collect(ctx, out, inv, pay_amt, bill_t + timedelta(minutes=20), pick(billing))
            cursor = (discharge if not current else NOW) + timedelta(hours=rng.randint(3, 60) if btype not in ("ICU", "CCU") else rng.randint(6, 30))
            if current:
                bed["status"] = "occupied"
        if bed["status"] == "available" and chance(0.05):
            bed["status"] = "cleaning"
    db.insert("ipd_beds", beds)
    db.insert("patients", [p for p in ctx.patients if "created_at" not in p])
    db.insert("ipd_admissions", admissions)
    db.insert("ipd_admission_movements", movements)
    db.insert("ipd_bed_stays", stays)
    db.insert("ipd_staff_assignments", staff)
    db.insert("ipd_orders", orders)
    db.insert("ipd_medication_administrations", med_admin)
    db.insert("ipd_clinical_notes", notes)
    db.insert("ipd_nursing_notes", nursing)
    db.insert("ipd_nursing_tasks", tasks)
    db.insert("ipd_handovers", handovers)
    db.insert("ipd_timeline_events", timeline)
    db.insert("advance_payments", advances)
    db.insert("billing_invoices", invoices)
    db.insert("billing_invoice_items", items)
    db.insert("billing_payments", payments)
    db.insert("billing_events", events)
    ctx.admissions, ctx.beds = admissions, beds
    ctx.invoices += invoices
    ctx.payments += payments


def receptionist_id(ctx):
    return pick(ctx.by_role["RECEPTIONIST"])["id"]


def _er(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    er_docs = [d for d in ctx.doctors if d["_dept"] == "EMR"]
    visits, amb, invoices, items, payments, events = [], [], [], [], [], []
    out = dict(payments=payments, events=events)
    admissions_from_er = [a for a in ctx.admissions if a["admission_source"] == "er"]
    adm_iter = iter(admissions_from_er)
    for _ in range(3200):
        day = TODAY - timedelta(days=int(365 * (1 - rng.random() ** 1.25)))
        arrival = at(day, rng.randint(0, 23), rng.randint(0, 59))
        if arrival > NOW:
            arrival = NOW - timedelta(minutes=rng.randint(10, 300))
        complaint, triage, level = pick(D.ER_COMPLAINTS)
        recent = (NOW - arrival).total_seconds() < 6 * 3600
        pat = pick(ctx.patients)
        disp = pick(["discharged"] * 12 + ["admitted"] * 4 + ["referred"] * 2 + ["transferred", "left_without_being_seen"])
        status = pick(["waiting", "triaged", "under_assessment", "in_treatment", "observation"]) if recent else disp
        adm = next(adm_iter, None) if status == "admitted" else None
        doc = pick(er_docs)
        vid = uid()
        mode = pick(["walk_in", "walk_in", "walk_in", "ambulance", "ambulance", "transfer"])
        visits.append(dict(id=vid, branch_id=b, patient_id=adm["patient_id"] if adm else pat["id"], visit_number=docno("ER", arrival), arrival_mode=mode, arrival_time=arrival,
                           emergency_contact_name=full(*person()[:2]), emergency_contact_phone=phone(), triage_category=triage, triage_level=level,
                           vitals=f"BP {rng.randint(90, 170)}/{rng.randint(55, 100)} mmHg, Pulse {rng.randint(60, 130)}/min, SpO2 {rng.randint(88, 99)}%, GCS {rng.choice([15, 15, 15, 13, 10])}/15",
                           chief_complaint=complaint, initial_diagnosis=complaint if not recent else None, assigned_doctor_user_id=doc["id"], assigned_nurse_user_id=pick(ctx.by_role["NURSE"])["id"],
                           assigned_location=pick(["Resuscitation Bay 1", "Resuscitation Bay 2", "Observation Bed 3", "Observation Bed 5", "Minor OT", "Triage Area"]),
                           treatment_status="completed" if not recent else pick(["pending", "under_assessment", "in_progress", "observation"]),
                           treatment_notes="Initial stabilisation done, IV access secured." if not recent else None, disposition=None if recent else disp,
                           referral_hospital=pick(D.HOSPITALS_REFER) if disp in ("referred", "transferred") and not recent else None,
                           disposition_note=None if recent else {"discharged": "Discharged with advice", "admitted": "Admitted to ward", "referred": "Referred for higher care",
                                                                   "transferred": "Transferred by ambulance", "left_without_being_seen": "Left against medical advice"}[disp],
                           status=status, admitted_to_ipd_admission_id=adm["id"] if adm else None,
                           discharged_at=arrival + timedelta(hours=rng.randint(1, 6)) if status == "discharged" else None, _ts=arrival))
        if mode == "ambulance":
            amb.append(dict(er_visit_id=vid, ambulance_service=pick(["Hospital Ambulance", "999 National Emergency", "Al-Markazul Islami Ambulance", "Private Ambulance"]),
                            driver_name=full(*person("male")[:2]), pickup_location=pick([a for a, _ in D.AREAS]), drop_off_location="Emergency Entrance",
                            received_at=arrival, note=None, _ts=arrival))
        if not recent and status != "left_without_being_seen":
            lines = [("Emergency Consultation", 500.0)] + rng.sample([("Wound Dressing", 300.0), ("Nebulization", 150.0), ("Suturing (per stitch)", 200.0 * rng.randint(2, 8)),
                                                                    ("ECG (12 Lead)", 400.0), ("Random Blood Sugar", 150.0)], rng.randint(0, 2))
            total = sum(x[1] for x in lines)
            inv_id = uid()
            inv = dict(id=inv_id, branch_id=b, patient_id=visits[-1]["patient_id"], invoice_number=docno("INV", arrival + timedelta(minutes=40)), sub_total=money(total),
                       discount_percentage=money(0), discount_amount=money(0), invoice_discount_amount=money(0), item_discount_amount=money(0), total_amount=money(total),
                       referred_doctor_amount=money(0), billed_by_user_id=pick(ctx.by_role["BILLING_STAFF"])["id"], status="posted", paid_amount=money(total), due_amount=money(0),
                       payment_status="paid", refunded_amount=money(0), source_module="er", billing_stage="er", billing_type_id=ctx.btype["ER"]["id"],
                       billing_type_name=ctx.btype["ER"]["name"], billing_department="Emergency", _ts=arrival + timedelta(minutes=40))
            invoices.append(inv)
            for name, amt in lines:
                items.append(dict(invoice_id=inv_id, service_name=name, quantity=money(1), unit_price=money(amt), line_total=money(amt), discount_percentage=money(0), discount_amount=money(0),
                                  doctor_share_percentage=money(0), doctor_share_amount=money(0), source_module="custom", billing_type_name="Emergency", billing_department="Emergency", _ts=inv["_ts"]))
            events.append(dict(branch_id=b, invoice_id=inv_id, actor_id=inv["billed_by_user_id"], kind="invoice_created", snapshot={"total": total}, _ts=inv["_ts"]))
            _collect(ctx, out, inv, total, inv["_ts"] + timedelta(minutes=5), pick(ctx.by_role["BILLING_STAFF"]))
    db.insert("er_visits", visits)
    db.insert("er_ambulance_records", amb)
    db.insert("billing_invoices", invoices)
    db.insert("billing_invoice_items", items)
    db.insert("billing_payments", payments)
    db.insert("billing_events", events)
    ctx.er_visits = visits
    ctx.invoices += invoices
    ctx.payments += payments


def _ot(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    rooms = [dict(branch_id=b, room_number=f"OT-{i}", name=n, room_type=t, status="available", floor="Level 3", equipment_summary=e, hourly_charge=money(c))
             for i, (n, t, e, c) in enumerate([("Major OT 1", "major", "Laminar airflow, Drager anaesthesia workstation, C-arm", 6000),
                                               ("Major OT 2", "major", "Laparoscopy tower (Karl Storz), diathermy", 6000),
                                               ("Gynae & Obs OT", "major", "Neonatal resuscitation corner, anaesthesia workstation", 5000),
                                               ("Eye & ENT OT", "minor", "Phaco machine (Alcon), operating microscope", 3500),
                                               ("Emergency OT", "emergency", "24/7 emergency setup", 5000)], start=1)]
    db.insert("ot_rooms", rooms)
    surgeons = {}
    for d in ctx.doctors:
        surgeons.setdefault(d["_dept"], []).append(d)
    anes = ctx.by_role["ANESTHETIST"]
    otn = ctx.by_role["OT_NURSE"]
    bookings, schedules, teams, checks, anes_rec, notes, recovery, consum, equip, docs_, billing, audit = ([] for _ in range(12))
    room_busy = set()
    for _ in range(900):
        proc, dept, stype, dur, charge = pick(D.OT_PROCEDURES)
        day = TODAY - timedelta(days=int(380 * (1 - rng.random() ** 1.2))) + timedelta(days=14)
        start = at(day, rng.choice([9, 10, 11, 13, 14, 15, 16]) if stype != "emergency" else rng.randint(0, 23), 0)
        if day.weekday() == 4 and stype != "emergency":
            continue
        room = rooms[4] if stype == "emergency" else rooms[3] if dept in ("EYE", "ENT") else rooms[2] if dept == "GYN" else pick(rooms[:2])
        hours = {(room["id"], start + timedelta(minutes=30 * k)) for k in range(-(-dur // 30) + 1)}
        if hours & room_busy:
            continue
        room_busy |= hours
        pat = pick([p for p in rng.sample(ctx.patients, 20) if (dept != "GYN" or p["gender"] == "female") and p["_age"] >= 14] or ctx.patients)
        surgeon = pick(surgeons.get(dept) or surgeons["SURG"])
        future = start > NOW
        status = "scheduled" if future and (start - NOW).days > 1 else ("ready_for_ot" if future else ("cancelled" if chance(0.04) else "completed"))
        bid, sid = uid(), uid()
        bookings.append(dict(id=bid, branch_id=b, patient_id=pat["id"], source_module="opd", booking_number=docno("OTB", start - timedelta(days=rng.randint(1, 10))), procedure_name=proc,
                             surgery_type=stype, priority_level="critical" if stype == "emergency" else pick(["normal", "normal", "high"]), preferred_start_at=start,
                             estimated_duration_minutes=dur, department_name=ctx.depts[dept][1], diagnosis=proc.replace("Lower Segment Caesarean Section", "Term pregnancy, previous LSCS"),
                             requested_by_user_id=surgeon["id"], status=status, cancellation_reason="Patient unfit for anaesthesia" if status == "cancelled" else None, _ts=start - timedelta(days=3)))
        a = pick(anes)
        n1, n2 = rng.sample(otn, 2)
        done = status == "completed"
        schedules.append(dict(id=sid, branch_id=b, booking_id=bid, room_id=room["id"], scheduled_start_at=start, scheduled_end_at=start + timedelta(minutes=dur),
                              primary_surgeon_user_id=surgeon["id"], assistant_surgeon_user_id=pick(ctx.doctors)["id"], anesthetist_user_id=a["id"], scrub_nurse_user_id=n1["id"],
                              circulating_nurse_user_id=n2["id"], status=status, patient_shifted_at=start - timedelta(minutes=30) if done else None,
                              room_entry_at=start - timedelta(minutes=10) if done else None, surgery_start_at=start + timedelta(minutes=10) if done else None,
                              surgery_end_at=start + timedelta(minutes=dur + rng.randint(-10, 25)) if done else None, room_exit_at=start + timedelta(minutes=dur + 30) if done else None,
                              delay_reason="Previous case overran" if done and chance(0.1) else None, _ts=start - timedelta(days=2)))
        for role, u in (("primary_surgeon", surgeon), ("anesthetist", a), ("scrub_nurse", n1), ("circulating_nurse", n2)):
            teams.append(dict(schedule_id=sid, user_id=u["id"], role=role, staff_name=u["full_name"], response_status="confirmed", confirmed_at=start - timedelta(days=1), _ts=start - timedelta(days=2)))
        checks.append(dict(schedule_id=sid, consent_signed=True, anesthesia_cleared=status != "scheduled", lab_verified=True, radiology_verified=True, blood_arranged=dur > 90,
                           npo_confirmed=status != "scheduled", site_marked=True, equipment_confirmed=True, implant_confirmed=True, allergy_info="No known drug allergy",
                           pre_op_diagnosis=bookings[-1]["diagnosis"], ready_for_ot=status in ("ready_for_ot", "completed"), checked_by_user_id=n1["id"], _ts=start - timedelta(hours=12)))
        anes_rec.append(dict(schedule_id=sid, anesthesia_type="local" if stype == "minor" else ("spinal" if dept in ("GYN", "ORTH", "URO") else "general"),
                             pre_assessment=f"ASA {pick(['I', 'II', 'II', 'III'])}, airway Mallampati {pick(['I', 'II'])}", notes="Standard ASA monitoring",
                             anesthesia_start_at=start if done else None, anesthesia_end_at=start + timedelta(minutes=dur + 15) if done else None,
                             clearance_status="cleared" if status != "scheduled" else "pending", signed_off_by_user_id=a["id"] if done else None,
                             signed_off_at=start + timedelta(minutes=dur + 20) if done else None, _ts=start - timedelta(hours=20)))
        if done:
            notes.append(dict(schedule_id=sid, procedure_performed=proc, operative_findings="Findings as expected; procedure completed without complication.",
                              surgeon_notes="Haemostasis secured, wound closed in layers.", instrument_count_confirmed=True, sponge_count_confirmed=True,
                              surgery_outcome="successful" if chance(0.97) else "complicated", surgeon_signed_by_user_id=surgeon["id"], anesthetist_signed_by_user_id=a["id"],
                              nurse_signed_by_user_id=n1["id"], signed_off_at=start + timedelta(minutes=dur + 40), _ts=start + timedelta(minutes=dur + 40)))
            recovery.append(dict(schedule_id=sid, transfer_to=pick(["recovery", "ward", "ward", "icu"]) if dur > 100 else "recovery", recovery_admission_at=start + timedelta(minutes=dur + 30),
                                 vitals_summary="Stable", pain_score=rng.randint(1, 5), consciousness_status="Awake", post_op_instructions="NPO for 6 hours, then liquid diet.",
                                 recovery_discharge_at=start + timedelta(minutes=dur + 120), _ts=start + timedelta(minutes=dur + 30)))
            for item in rng.sample([i for i in ctx.items if i["category_id"] and i["_store"] == "OT Store"], 2):
                consum.append(dict(schedule_id=sid, inventory_item_id=item["id"], item_name=item["name"], batch_no=f"OT{start:%y%m}", quantity_used=money(1), quantity_returned=money(0),
                                   wastage_quantity=money(0), unit_cost=money(item["_cost"]), charged_amount=money(round(item["_cost"] * 1.3)), _ts=start))
            equip.append(dict(schedule_id=sid, equipment_name=pick(["Anaesthesia workstation", "Laparoscopy tower", "C-arm", "Phaco machine", "Diathermy"]), usage_notes="Used",
                              charge_amount=money(pick([1200, 2500, 3000])), confirmed=True, _ts=start))
            billing.append(dict(schedule_id=sid, charge_type="procedure", description=proc, amount=money(charge), payment_status="paid" if chance(0.9) else "pending", _ts=start))
            billing.append(dict(schedule_id=sid, charge_type="ot_room", description=f"{room['name']} charge", amount=money(float(room["hourly_charge"]) * max(1, dur // 60)), payment_status="paid", _ts=start))
        docs_.append(dict(schedule_id=sid, document_type="consent", title=f"Consent - {proc}", body="Informed consent explained in Bangla and signed by patient/guardian.", status="stored", _ts=start - timedelta(days=1)))
        audit.append(dict(branch_id=b, actor_user_id=surgeon["id"], action="booking.created", entity_type="ot_booking", entity_id=str(bid), detail=proc, _ts=start - timedelta(days=3)))
    for name, rows in (("ot_bookings", bookings), ("surgery_schedules", schedules), ("surgery_team_assignments", teams), ("pre_op_checklists", checks),
                       ("anesthesia_records", anes_rec), ("surgery_notes", notes), ("post_op_recovery", recovery), ("ot_consumable_usage", consum),
                       ("ot_equipment_usage", equip), ("ot_documents", docs_), ("ot_billing_items", billing), ("ot_audit_logs", audit)):
        db.insert(name, rows)
    ctx.ot_bookings = bookings


def _blood(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    officers = ctx.by_role["BLOOD_BANK_OFFICER"]
    locs = [dict(branch_id=b, code=c, name=n, location_type=t, temperature_min=money(lo), temperature_max=money(hi), current_temperature=money((lo + hi) / 2))
            for c, n, t, lo, hi in [("BB-REF-1", "Blood Bank Refrigerator 1", "refrigerator", 2, 6), ("BB-REF-2", "Blood Bank Refrigerator 2", "refrigerator", 2, 6),
                                    ("BB-FRZ-1", "Plasma Deep Freezer", "freezer", -40, -18), ("BB-AGT-1", "Platelet Agitator", "agitator", 20, 24)]]
    db.insert("blood_storage_locations", locs)
    donors, screenings, collections, units, tests, requests, xmatch, issues, transfusions, returns, discards = ([] for _ in range(11))
    for i in range(1400):
        f, l, g = person("male" if chance(0.8) else "female")
        age = rng.randint(18, 55)
        bg = pick(D.BLOOD_GROUPS)
        last = TODAY - timedelta(days=rng.randint(10, 400))
        did = uid()
        donors.append(dict(id=did, branch_id=b, donor_number=f"DNR-{i + 1:05d}", name=full(f, l), age=age, gender=g, blood_group=bg, phone=phone(),
                           address=pick([a for a, _ in D.AREAS]), last_donation_date=last, eligibility_status="eligible" if (TODAY - last).days > 120 else "deferred",
                           medical_screening_status="passed", remarks=pick([None, "Voluntary donor", "Replacement donor (patient relative)", "Sandhani volunteer"]), _ts=at(last, 10)))
        for k in range(rng.choice([1, 1, 1, 2])):
            cday = last - timedelta(days=130 * k)
            if cday < START:
                break
            ok = chance(0.92)
            sid, cid = uid(), uid()
            screenings.append(dict(id=sid, donor_id=did, weight=money(rng.randint(50, 85)), hemoglobin_level=money(round(rng.uniform(11.8, 16.5), 1)), blood_pressure=f"{rng.randint(105, 135)}/{rng.randint(65, 88)}",
                                   temperature=money(98.4), pulse=rng.randint(64, 90), eligibility_result="eligible" if ok else "deferred",
                                   deferral_reason=None if ok else pick(["Low haemoglobin", "Recent fever", "High blood pressure"]), screening_staff_id=pick(officers)["id"],
                                   screened_at=at(cday, 10), _ts=at(cday, 10)))
            if not ok:
                continue
            unit_no = f"DCH{cday:%y%m%d}{serial('unit'):05d}"
            collections.append(dict(id=cid, donor_id=did, screening_id=sid, collection_number=f"COL-{cday:%y%m%d}-{serial('col'):05d}", unit_number=unit_no, blood_group=bg,
                                    collection_volume_ml=450, bag_type="Triple bag", anticoagulant_type="CPDA-1", collected_at=at(cday, 11), collection_staff_id=pick(officers)["id"],
                                    collection_location=pick(["Blood Bank", "Blood Bank", "Camp - Dhaka University", "Camp - BUET"]), _ts=at(cday, 11)))
            for comp, vol, shelf, loc in (("whole_blood", 450, 35, 0), ("packed_red_cells", 280, 42, 1), ("fresh_frozen_plasma", 200, 365, 2), ("platelet_concentrate", 50, 5, 3))[:1 if chance(0.5) else 3]:
                uidv = uid()
                exp = cday + timedelta(days=shelf)
                st = "expired" if exp < TODAY else "available"
                units.append(dict(id=uidv, collection_id=cid, donor_id=did, unit_number=f"{unit_no}-{comp[:2].upper()}", blood_group=bg, rh_factor="negative" if bg.endswith("-") else "positive",
                                  component_type=comp, collection_date=cday, prepared_at=at(cday, 13), expiry_date=exp, volume_ml=vol, storage_location_id=locs[loc]["id"],
                                  status=st, testing_status="passed", prepared_by=pick(officers)["id"], branch_id=b, _ts=at(cday, 13), _bg=bg, _comp=comp, _exp=exp))
                for t, code in (("HIV I/II", "HIV"), ("HBsAg", "HBSAG"), ("Anti-HCV", "HCV"), ("Syphilis (VDRL)", "VDRL"), ("Malaria (ICT)", "MP")):
                    tests.append(dict(unit_id=uidv, test_name=t, test_code=code, status="verified", result="non_reactive", performed_by=pick(officers)["id"], verified_by=pick(officers)["id"],
                                      performed_at=at(cday, 15), verified_at=at(cday, 17), _ts=at(cday, 15)))
    avail = defaultdict(list)
    for u in units:
        avail[(u["_bg"], u["_comp"])].append(u)
    req_pool = [a for a in ctx.admissions] + [None] * 200
    for _ in range(1100):
        adm = pick(req_pool)
        when = adm["admitted_at"] + timedelta(hours=rng.randint(2, 30)) if adm else at(TODAY - timedelta(days=rng.randint(0, 360)), rng.randint(8, 22))
        if when > NOW:
            when = NOW - timedelta(hours=1)
        pat_id = adm["patient_id"] if adm else pick(ctx.patients)["id"]
        bg = pick(D.BLOOD_GROUPS)
        comp = pick(["whole_blood", "whole_blood", "packed_red_cells", "packed_red_cells", "fresh_frozen_plasma", "platelet_concentrate"])
        qty = rng.choice([1, 1, 2, 2, 3])
        rid = uid()
        cands = [u for u in avail[(bg, comp)] if u["status"] == "available" and u["collection_date"] <= when.date() <= u["_exp"]][:qty]
        status = "issued" if len(cands) >= 1 else pick(["pending", "pending", "crossmatched", "cancelled"])
        if (NOW - when).days < 1 and chance(0.5):
            status = pick(["pending", "crossmatched"])
            cands = []
        requests.append(dict(id=rid, branch_id=b, request_number=docno("BLD", when), patient_id=pat_id, admission_id=adm["id"] if adm else None,
                             requesting_doctor_id=adm["attending_doctor_user_id"] if adm else pick(ctx.doctors)["id"], department_name=adm["department_name"] if adm else "Emergency",
                             blood_group=bg, component_type=comp, quantity_units=qty, urgency=pick(["routine", "routine", "urgent", "emergency"]), indication=pick(["Severe anaemia", "Post-partum haemorrhage", "Peri-operative", "Thrombocytopenia (dengue)", "Trauma"]),
                             required_at=when + timedelta(hours=4), diagnosis=adm["diagnosis"] if adm else None, status=status, payment_status="paid" if status == "issued" else "pending", _ts=when))
        for u in cands:
            xid, iid = uid(), uid()
            u["status"] = "transfused" if chance(0.95) else "returned"
            u["current_request_id"] = rid
            u["current_patient_id"] = pat_id
            xmatch.append(dict(id=xid, request_id=rid, unit_id=u["id"], patient_blood_group=bg, unit_blood_group=bg, component_type=comp, result="compatible", compatibility_status="compatible",
                               tested_by=pick(officers)["id"], verified_by=pick(officers)["id"], tested_at=when + timedelta(hours=1), _ts=when + timedelta(hours=1)))
            issues.append(dict(id=iid, issue_number=docno("BLD-ISS", when + timedelta(hours=2)), request_id=rid, patient_id=pat_id, unit_id=u["id"], crossmatch_id=xid, quantity=1,
                               issued_by=pick(officers)["id"], received_by=pick(ctx.by_role["NURSE"])["full_name"], issued_at=when + timedelta(hours=2),
                               destination=adm["ward_name"] if adm else "Emergency", transport_condition="Cold box (2-8°C)", _ts=when + timedelta(hours=2)))
            if u["status"] == "transfused":
                transfusions.append(dict(issue_id=iid, unit_id=u["id"], patient_id=pat_id, status="completed", started_by=pick(ctx.by_role["NURSE"])["id"], started_at=when + timedelta(hours=2, minutes=30),
                                         completed_by=pick(ctx.by_role["NURSE"])["id"], completed_at=when + timedelta(hours=6), vitals={"pre_pulse": rng.randint(70, 110), "post_pulse": rng.randint(70, 100)},
                                         reaction_observed=chance(0.02), _ts=when + timedelta(hours=2, minutes=30)))
            else:
                returns.append(dict(issue_id=iid, unit_id=u["id"], returned_by=pick(ctx.by_role["NURSE"])["full_name"], returned_at=when + timedelta(hours=3), condition_on_return="Seal intact",
                                    minutes_outside_bank=rng.randint(20, 90), reason="Transfusion not required", decision="discard" if chance(0.4) else "restock", checked_by=pick(officers)["id"], _ts=when + timedelta(hours=3)))
    for u in units:
        if u["status"] == "expired" and chance(0.6):
            u["status"] = "discarded"
            discards.append(dict(unit_id=u["id"], reason="Expired", details="Unit crossed expiry date in storage", discarded_by=pick(officers)["id"],
                                 discarded_at=at(u["_exp"] + timedelta(days=1), 10), approved_by=pick(officers)["id"], _ts=at(u["_exp"] + timedelta(days=1), 10)))
    for name, rows in (("blood_donors", donors), ("blood_donor_screenings", screenings), ("blood_collections", collections), ("blood_requests", requests),
                       ("blood_units", units), ("blood_test_results", tests), ("blood_crossmatches", xmatch), ("blood_issues", issues),
                       ("blood_transfusions", transfusions), ("blood_returns", returns), ("blood_discards", discards)):
        db.insert(name, rows)


def _catering(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    dtypes = [dict(branch_id=b, code=c, name=n, description=f"{n} as advised by dietitian", is_npo=npo, requires_approval=appr, default_restrictions=r) for c, n, npo, appr, r in D.DIET_TYPES]
    db.insert("catering_diet_types", dtypes)
    dmap = {d["code"]: d for d in dtypes}
    from datetime import time as dtime
    db.insert("catering_meal_schedules", [dict(branch_id=b, meal_type=m, display_name=n, serving_time=dtime(*map(int, t.split(":"))), cutoff_minutes=60, sort_order=i) for i, (m, n, t) in enumerate(D.MEALS, 1)])
    kitchen_store = ctx.stores.get("Kitchen Store")
    rice = next(i for i in ctx.items if i["name"] == "Miniket Rice")
    plans = [dict(branch_id=b, diet_type_id=dmap[c]["id"], name=n, meal_type=m, description=n, ingredients=ing, calories=cal, protein_grams=money(round(cal / 25)),
                  billable_amount=money(150 if m != "breakfast" else 100), inventory_item_id=rice["id"], inventory_quantity=money(0.15), inventory_store_id=kitchen_store["id"] if kitchen_store else None)
             for c, m, n, ing, cal in D.MEAL_PLANS]
    db.insert("catering_meal_plans", plans)
    plan_by = {(p["diet_type_id"], p["meal_type"]): p for p in plans}
    orders, tasks, usage = [], [], []
    kitchen = ctx.by_role["KITCHEN_STAFF"]
    for adm in ctx.admissions:
        if (NOW - adm["admitted_at"]).days > 45:
            continue
        diet = dmap[pick(["REG", "REG", "SOFT", "DIAB", "CARD", "RENAL", "LIQ", "PED" if adm["ward_name"].startswith("Paed") else "REG"])]
        oid = uid()
        end = adm["discharged_at"]
        orders.append(dict(id=oid, branch_id=b, patient_id=adm["patient_id"], ipd_admission_id=adm["id"], diet_type_id=diet["id"], admission_number=adm["admission_number"],
                           ward_name=adm["ward_name"], bed_number=adm["bed_number"], restrictions=diet["default_restrictions"], allergies=None, start_at=adm["admitted_at"] + timedelta(hours=2),
                           end_at=end, status="active" if adm["status"] == "admitted" else "completed", ordered_by_user_id=adm["attending_doctor_user_id"], requires_approval=diet["requires_approval"],
                           approved_by_user_id=ctx.by_role["DIETITIAN"][0]["id"] if diet["requires_approval"] else None, _ts=adm["admitted_at"] + timedelta(hours=2)))
        day = max(adm["admitted_at"].date(), TODAY - timedelta(days=7))
        last = (end or NOW).date()
        while day <= last:
            for m, label, t in (D.MEALS[0], D.MEALS[2], D.MEALS[4]):
                due = at(day, int(t[:2]), int(t[3:]))
                if due > NOW + timedelta(hours=6) or (end and due > end):
                    continue
                delivered = due < NOW
                plan = plan_by.get((diet["id"], m)) or plan_by.get((dmap["REG"]["id"], m))
                tid = uid()
                tasks.append(dict(id=tid, branch_id=b, diet_order_id=oid, patient_id=adm["patient_id"], meal_plan_id=plan["id"] if plan else None, meal_number=f"MEAL-{day:%Y%m%d}-{serial('meal'):06d}",
                                  meal_date=day, meal_type=m, due_at=due, ward_name=adm["ward_name"], bed_number=adm["bed_number"], diet_type_name=diet["name"],
                                  preparation_status="delivered" if delivered else pick(["pending", "preparing", "ready"]), delivery_status="delivered" if delivered else "pending",
                                  safety_status="clear", prepared_by_user_id=pick(kitchen)["id"], prepared_at=due - timedelta(minutes=40) if delivered else None,
                                  delivered_by_user_id=pick(kitchen)["id"] if delivered else None, delivered_at=due + timedelta(minutes=rng.randint(0, 25)) if delivered else None,
                                  received_by="Patient attendant" if delivered else None, patient_response=pick(["accepted", "accepted", "accepted", "partially_eaten", "refused"]) if delivered else None,
                                  billable_amount=plan["billable_amount"] if plan else money(0), inventory_status="consumed" if delivered else "pending", posting_policy="manual_review", _ts=due - timedelta(hours=3)))
                if delivered and chance(0.3):
                    usage.append(dict(branch_id=b, meal_task_id=tid, inventory_item_id=rice["id"], item_name=rice["name"], quantity_used=money(0.15), unit="kg", stock_status="consumed",
                                      inventory_store_id=kitchen_store["id"] if kitchen_store else None, _ts=due))
            day += timedelta(days=1)
    db.insert("catering_diet_orders", orders)
    db.insert("catering_meal_tasks", tasks)
    db.insert("catering_inventory_usage", usage)
    staff_meals = []
    for k in range(60):
        day = TODAY - timedelta(days=k)
        for e in rng.sample(ctx.employees, rng.randint(25, 55)):
            staff_meals.append(dict(branch_id=b, employee_id=e["id"], department_id=e["department_id"], staff_name=e["full_name"], staff_code=e["staff_code"], meal_date=day,
                                    meal_type=pick(["lunch", "lunch", "dinner", "breakfast"]), eligibility_type=pick(["paid", "paid", "subsidized", "free_duty_meal"]),
                                    amount=money(pick([60, 80, 80, 0])), status="served" if day < TODAY else pick(["requested", "served"]), token_code=f"SM{day:%m%d}{serial('sm'):05d}",
                                    payroll_deductible=chance(0.4), deduction_state="manual_review", _ts=at(day, 11)))
    db.insert("catering_staff_meal_orders", staff_meals)

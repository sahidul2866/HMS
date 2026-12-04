"""Patients, appointments, OPD visits with prescriptions, lab/radiology, OPD billing, queue and pharmacy."""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timedelta

from . import bd_data as D
from .core import NOW, START, TODAY, TZ, Inserter, at, chance, jitter, money, pick, rng, uid
from .helpers import address, docno, dob_for_age, full, patient_age, person, phone, slug, vitals_text

N_VISITS = 20000
EXTRA_PATIENTS = 450
FUTURE_DAYS = 14


def _visit_day_counts(total: int) -> dict:
    days, weights = [], []
    span = (TODAY - START).days
    for i in range(span + 1):
        d = START + timedelta(days=i)
        w = (0.6 + 0.4 * i / span) * (0.3 if d.weekday() == 4 else 1.12 if d.weekday() == 5 else 1.0)
        days.append(d)
        weights.append(w)
    s = sum(weights)
    return {d: max(1, int(round(total * w / s * rng.uniform(0.85, 1.15)))) for d, w in zip(days, weights)}


def _new_patient(ctx, reg_dt: datetime, age: int | None = None) -> dict:
    first, last, gender = person()
    age = patient_age() if age is None else age
    known_dob = chance(0.82)
    p = dict(id=uid(), branch_id=ctx.branch_id, patient_number=f"PAT-{reg_dt.astimezone(TZ):%Y%m%d%H%M%S}-{rng.getrandbits(16):04X}",
             first_name=first, last_name=last, phone=phone(), gender=gender, date_of_birth=dob_for_age(age) if known_dob else None,
             email=(f"{slug(first).replace('.', '')}.{slug(last).replace('.', '')}{rng.randint(1, 999)}@{pick(['gmail.com', 'gmail.com', 'yahoo.com', 'outlook.com'])}" if chance(0.28) and age > 16 else None),
             address=address(), emergency_contact_name=full(*person()[:2]), emergency_contact_phone=phone(),
             reported_age_value=None if known_dob else (age if age > 0 else rng.randint(1, 11)), reported_age_unit=None if known_dob else ("years" if age > 0 else "months"),
             age_reference_date=None if known_dob else reg_dt.date(), created_by=pick(ctx.by_role["RECEPTIONIST"])["id"], _ts=reg_dt, _age=age, _reg=reg_dt.date())
    ctx.patients.append(p)
    return p


def build(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    ctx.patients = []
    receptionists, billing, labt, radt, nurses, pharm = (ctx.by_role[r] for r in ("RECEPTIONIST", "BILLING_STAFF", "LAB_TECHNICIAN", "RADIOLOGY_TECHNICIAN", "NURSE", "PHARMACIST"))
    doctors_by_dept = defaultdict(list)
    for d in ctx.doctors:
        if d["_fee"]:
            doctors_by_dept[d["_dept"]].append(d)
    dept_codes = [c for c in D.DEPT_LOAD if D.DEPT_LOAD[c] > 0]
    dept_w = [D.DEPT_LOAD[c] for c in dept_codes]

    visits, appts, orders, slot_bookings, tokens = [], [], [], [], []
    lab_orders, lab_items, lab_results, lab_result_items = [], [], [], []
    rad_orders, rad_reports, rad_sections, pacs = [], [], [], []
    invoices, inv_items, payments, events, links = [], [], [], [], []
    revisions, rx_events = [], []
    last_seen: dict[tuple, datetime] = {}
    token_seq: dict[tuple, int] = defaultdict(int)
    day_counts = _visit_day_counts(N_VISITS)

    for day in sorted(day_counts):
        for _ in range(day_counts[day]):
            dept = rng.choices(dept_codes, dept_w)[0]
            pool = [d for d in doctors_by_dept[dept] if day.weekday() in d.get("_days", [])] or doctors_by_dept[dept]
            doc = pick(pool)
            start_h = 9 if not doc.get("_evening") else 17
            slot = at(day, start_h, 0) + timedelta(minutes=rng.randrange(0, 300 if start_h == 9 else 240, 10))
            p_new = max(0.21, 1 - len(ctx.patients) / 260)
            if not ctx.patients or chance(p_new):
                pat = _new_patient(ctx, slot - timedelta(minutes=rng.randint(15, 70)))
            else:
                pat = pick(ctx.patients)
            key = (pat["id"], doc["id"])
            follow = key in last_seen and (slot - last_seen[key]).days <= max(doc["opd_follow_up_days"], 30)
            last_seen[key] = slot
            _make_visit(ctx, locals_=dict(day=day, doc=doc, dept=dept, slot=slot, pat=pat, follow=follow), out=dict(
                visits=visits, appts=appts, orders=orders, slot_bookings=slot_bookings, tokens=tokens, lab_orders=lab_orders, lab_items=lab_items,
                lab_results=lab_results, lab_result_items=lab_result_items, rad_orders=rad_orders, rad_reports=rad_reports, rad_sections=rad_sections,
                pacs=pacs, invoices=invoices, inv_items=inv_items, payments=payments, events=events, links=links, revisions=revisions,
                rx_events=rx_events), token_seq=token_seq)

    # Future appointments (next two weeks)
    for k in range(1, FUTURE_DAYS + 1):
        day = TODAY + timedelta(days=k)
        if day.weekday() == 4:
            continue
        for _ in range(rng.randint(35, 70)):
            dept = rng.choices(dept_codes, dept_w)[0]
            doc = pick(doctors_by_dept[dept])
            pat = pick(ctx.patients)
            slot = at(day, 17 if doc.get("_evening") else 9) + timedelta(minutes=rng.randrange(0, 240, 15))
            aid = uid()
            portal = chance(0.25)
            appts.append(dict(id=aid, branch_id=b, patient_id=pat["id"], doctor_user_id=doc["id"], appointment_number=docno("APT", slot - timedelta(days=rng.randint(1, 6))),
                              appointment_at=slot, slot_start_at=slot, status=pick(["scheduled", "scheduled", "confirmed"]), reason=pick(D.RX_TEMPLATES[dept])[0],
                              note="Booked via patient portal" if portal else "Booked by phone (hotline 10666)", booked_by_user_id=None if portal else pick(receptionists)["id"],
                              visit_type=pick(["new", "follow_up", "report_review"]), _ts=slot - timedelta(days=rng.randint(1, 6))))
            slot_bookings.append(dict(branch_id=b, doctor_user_id=doc["id"], patient_id=pat["id"], slot_start_at=slot, slot_end_at=slot + timedelta(minutes=15),
                                      source_type="appointment", appointment_id=aid, status="booked"))

    for _ in range(EXTRA_PATIENTS):
        _new_patient(ctx, at(pick([TODAY - timedelta(days=rng.randint(0, 365))]), rng.randint(8, 21), rng.randint(0, 59)))

    db.insert("patients", ctx.patients)
    _portal_accounts(db, ctx)
    db.insert("appointments", appts)
    db.insert("opd_visits", visits)
    db.insert("lab_orders", lab_orders)
    db.insert("lab_order_items", lab_items)
    db.insert("lab_results", lab_results)
    db.insert("lab_result_items", lab_result_items)
    db.insert("radiology_orders", rad_orders)
    db.insert("radiology_reports", rad_reports)
    db.insert("radiology_report_sections", rad_sections)
    db.insert("pacs_links", pacs)
    db.insert("opd_visit_orders", orders)
    db.insert("billing_invoices", invoices)
    db.insert("billing_invoice_items", inv_items)
    db.insert("billing_payments", payments)
    db.insert("billing_events", events)
    db.insert("billing_item_links", links)
    db.insert("queue_tokens", tokens)
    seen_slots = set()
    slot_bookings = [s for s in slot_bookings if (k := (s["doctor_user_id"], s["slot_start_at"])) not in seen_slots and not seen_slots.add(k)]
    db.insert("doctor_slot_bookings", slot_bookings)
    db.insert("prescription_revisions", revisions)
    db.insert("prescription_events", rx_events)
    ctx.visits, ctx.invoices, ctx.payments, ctx.orders = visits, invoices, payments, orders
    ctx.lab_orders, ctx.rad_orders = lab_orders, rad_orders
    _pharmacy(db, ctx, visits, orders)


def _status_for(slot: datetime) -> str:
    if slot.date() < TODAY:
        r = rng.random()
        return "cancelled" if r < 0.04 else "prescribed" if r < 0.09 else "completed"
    delta = (NOW - slot).total_seconds() / 60
    if delta > 60:
        return pick(["completed", "completed", "prescribed"])
    if delta > 0:
        return pick(["in_consultation", "waiting", "prescribed"])
    if delta > -90:
        return pick(["waiting", "billed", "awaiting_billing"])
    return pick(["awaiting_arrival", "awaiting_billing", "billed"])


def _payment_method():
    r = rng.random()
    if r < 0.58:
        return "cash", None
    if r < 0.85:
        return "mobile_banking", pick(["bkash", "bkash", "nagad", "rocket"])
    if r < 0.97:
        return "card", pick(["visa", "mastercard", "amex"])
    return "bank_transfer", pick(["dbbl", "brac_bank", "city_bank"])


def _collect(ctx, out, inv, amount, when, collector):
    method, provider = _payment_method()
    pay = dict(id=uid(), invoice_id=inv["id"], patient_id=inv["patient_id"], branch_id=ctx.branch_id, receipt_number=docno("RCPT", when),
               payment_method=method, payment_provider=provider, reference_number=(f"TXN{rng.getrandbits(40):010X}" if method != "cash" else None),
               amount=money(amount), note=None, received_at=when, collected_by_user_id=collector["id"], status="settled", settled_at=when,
               payment_details={"method": method, "provider": provider} if provider else None, created_by=collector["id"], _ts=when)
    out["payments"].append(pay)
    out["events"].append(dict(branch_id=ctx.branch_id, invoice_id=inv["id"], actor_id=collector["id"], kind="payment_collected",
                              reason=f"{method.replace('_', ' ').title()} payment {pay['receipt_number']}", snapshot={"amount": float(amount), "method": method}, _ts=when))
    return pay


def _invoice(ctx, out, pat, visit, when, lines, collector, module, pay_ratio, referred=None):
    """lines: list of (service_name, price, source_module, source_entity_id, order_id, dept, btype, doctor_share%)."""
    inv_id = uid()
    sub = sum(l[1] for l in lines)
    disc_pct = pick([0, 0, 0, 0, 0, 0, 5, 10]) if sub > 600 else 0
    disc = round(sub * disc_pct / 100)
    total = sub - disc
    ref_amt = round(total * 0.1) if referred else 0
    paid = total if pay_ratio >= 1 else round(total * pay_ratio)
    inv = dict(id=inv_id, branch_id=ctx.branch_id, patient_id=pat["id"], invoice_number=docno("INV", when), referred_doctor_id=referred["id"] if referred else None,
               referred_doctor_name=referred["full_name"] if referred else None, sub_total=money(sub), discount_percentage=money(disc_pct), discount_amount=money(disc),
               invoice_discount_amount=money(disc), item_discount_amount=money(0), total_amount=money(total), referred_doctor_amount=money(ref_amt),
               note=None, billed_by_user_id=collector["id"], status="posted", paid_amount=money(paid), due_amount=money(total - paid),
               payment_status="paid" if paid >= total else ("partial" if paid > 0 else "unpaid"), refunded_amount=money(0),
               source_opd_visit_id=visit["id"] if visit else None, source_module=module, billing_stage="opd",
               billing_type_id=ctx.btype[lines[0][6]]["id"], billing_type_name=ctx.btype[lines[0][6]]["name"], billing_department=lines[0][5],
               discount_reason="Senior citizen / staff family discount" if disc else None, created_by=collector["id"], _ts=when)
    out["invoices"].append(inv)
    out["events"].append(dict(branch_id=ctx.branch_id, invoice_id=inv_id, actor_id=collector["id"], kind="invoice_created", reason=None,
                              snapshot={"total": float(total), "items": len(lines)}, _ts=when))
    for name, price, smod, sent, order_id, dept, btype, share in lines:
        item = dict(id=uid(), invoice_id=inv_id, service_name=name, quantity=money(1), unit_price=money(price), line_total=money(price),
                    discount_percentage=money(0), discount_amount=money(0), doctor_share_percentage=money(share), doctor_share_amount=money(price * share / 100),
                    source_opd_visit_order_id=order_id, source_module=smod, source_entity_id=sent, billing_type_name=ctx.btype[btype]["name"],
                    billing_department=dept, created_by=collector["id"], _ts=when)
        out["inv_items"].append(item)
        if order_id and smod == "laboratory":
            out["_lab_item_for_order"][order_id] = item
    if paid > 0:
        _collect(ctx, out, inv, paid, when + timedelta(minutes=rng.randint(0, 4)), collector)
    return inv


def _make_visit(ctx, locals_, out, token_seq) -> None:
    day, doc, dept, slot, pat, follow = (locals_[k] for k in ("day", "doc", "dept", "slot", "pat", "follow"))
    out.setdefault("_lab_item_for_order", {})
    b = ctx.branch_id
    status = _status_for(slot)
    tmpl = pick(D.RX_TEMPLATES[dept])
    complaint, hpi, exam, dx, rx, invs, advice = tmpl
    if follow:
        complaint = f"Follow-up: {dx}"
    reception = pick(ctx.by_role["RECEPTIONIST"])
    collector = pick(ctx.by_role["BILLING_STAFF"])
    reg_dt = slot - timedelta(minutes=rng.randint(10, 60))
    fee = float(doc["opd_follow_up_fee"]) if follow else doc["_fee"]
    seen = status in ("completed", "prescribed")
    vid = uid()
    appt_id = None
    if chance(0.42):
        appt_id = uid()
        booked = slot - timedelta(days=rng.randint(1, 8), hours=rng.randint(0, 10))
        out["appts"].append(dict(id=appt_id, branch_id=b, patient_id=pat["id"], doctor_user_id=doc["id"], appointment_number=docno("APT", booked), appointment_at=slot,
                                 slot_start_at=slot, status="cancelled" if status == "cancelled" else ("completed" if seen else "confirmed" if day == TODAY else "completed"),
                                 reason=complaint, note=pick([None, "Booked by phone", "Booked at front desk", "Booked via patient portal"]),
                                 booked_by_user_id=reception["id"], visit_type="follow_up" if follow else "new", _ts=booked))
        out["slot_bookings"].append(dict(branch_id=b, doctor_user_id=doc["id"], patient_id=pat["id"], slot_start_at=slot, slot_end_at=slot + timedelta(minutes=15),
                                         source_type="appointment", appointment_id=appt_id, opd_visit_id=vid, status="cancelled" if status == "cancelled" else "booked"))
    paid_consult = status not in ("cancelled", "awaiting_billing", "awaiting_arrival")
    tkey = (doc["id"], day)
    token_seq[tkey] += 1
    prefix = doc.get("_qprefix")
    if not prefix:
        base = slug(doc["username"]).replace(".", "").upper().removeprefix("DR")[:6]
        taken = {d.get("_qprefix") for d in ctx.doctors}
        prefix, n = base, 1
        while prefix in taken:
            n += 1
            prefix = f"{base[:5]}{n}"
        doc["_qprefix"] = prefix
    token = f"{prefix}-{token_seq[tkey]:03d}"
    nurse = pick(ctx.by_role["NURSE"])
    queue_status = {"completed": "completed", "prescribed": "completed", "in_consultation": "in_progress", "waiting": "waiting", "billed": "waiting",
                    "awaiting_billing": "not_assigned", "awaiting_arrival": "awaiting_arrival", "cancelled": "cancelled"}[status]
    follow_date = (day + timedelta(days=pick(D.FOLLOW_UP_DAYS))) if seen and chance(0.7) else None
    v = dict(id=vid, branch_id=b, patient_id=pat["id"], visit_number=docno("OPD", reg_dt), visit_date=day, department_name=ctx.depts[dept][1],
             consulting_doctor_name=doc["full_name"], consulting_doctor_user_id=doc["id"], chief_complaint=complaint, status=status,
             consultation_fee=money(fee), consultation_discount=money(0), consultation_total=money(fee),
             consultation_payment_status="paid" if paid_consult else "unpaid", consultation_paid_at=reg_dt if paid_consult else None,
             consultation_payment_source="invoice" if paid_consult else "pending", registered_by_user_id=reception["id"], source_appointment_id=appt_id,
             visit_type="follow_up" if follow else "new", slot_start_at=slot, queue_number=token, queue_status=queue_status,
             queue_called_at=slot if status in ("completed", "prescribed", "in_consultation") else None, billing_serial_required=False,
             attendance_status="not_arrived" if status == "awaiting_arrival" else "present",
             nursing_assessed_at=(slot - timedelta(minutes=10)) if status not in ("awaiting_arrival", "awaiting_billing", "cancelled") else None,
             nursing_assessed_by=nurse["id"] if status not in ("awaiting_arrival", "awaiting_billing", "cancelled") else None,
             vital_signs=vitals_text(pat["_age"]) if status not in ("awaiting_arrival", "awaiting_billing", "cancelled") else None,
             history_of_present_illness=hpi if seen or status == "in_consultation" else None, past_history=pick([None, "Known hypertensive", "Known diabetic", "No significant past illness", "Asthmatic since childhood"]) if seen else None,
             allergy=pick(["No known drug allergy"] * 8 + ["Allergic to penicillin", "Allergic to sulpha drugs"]) if seen else None,
             examination_note=exam if seen else None, provisional_diagnosis=dx if seen else None, final_diagnosis=dx if seen else None,
             follow_up_date=follow_date, follow_up_note=advice if seen else None, prescription_status="finalized" if seen else "draft",
             clinical_version=1 if seen else 0, created_by=reception["id"], _ts=reg_dt)
    out["visits"].append(v)
    if status == "cancelled":
        return

    # queue token
    called = slot if seen or status == "in_consultation" else None
    out["tokens"].append(dict(branch_id=b, token_number=token, token_sequence=token_seq[tkey], token_date=day, queue_scope="opd", module="opd", service_area="consultation",
                              department_name=v["department_name"], doctor_user_id=doc["id"], patient_id=pat["id"], patient_label=f"{pat['first_name']} {pat['last_name']}",
                              priority="elderly" if pat["_age"] >= 65 else ("follow_up" if follow else "normal"), status=queue_status if queue_status != "not_assigned" else "awaiting_arrival",
                              source_type="opd_visit", source_id=vid, visit_id=vid, appointment_id=appt_id, called_at=called, started_at=called,
                              completed_at=(slot + timedelta(minutes=rng.randint(6, 18))) if seen else None, due_at=slot, meta={}, _ts=reg_dt))

    # consultation invoice
    if paid_consult:
        share = 70
        sc = ctx.services[f"OPD-{'FOLLOWUP' if follow else 'CONS'}-{doc['username'].upper()}"]
        referred = pick(ctx.referred) if chance(0.07) else None
        _invoice(ctx, out, pat, v, reg_dt, [(sc["service_name"], fee, "opd", doc["id"], None, v["department_name"], "OPD", share)], collector, "opd", 1.0, referred)
    if not seen:
        return
    end = slot + timedelta(minutes=rng.randint(6, 18))

    # prescription orders
    rx_lines = []
    for brand, dose, freq, dur, timing in rx:
        if chance(0.12):
            continue
        per_day = sum(int(x) for x in freq.split("+")) if all(x.isdigit() for x in freq.split("+")) else 1
        days = int(dur.split()[0]) * (30 if "month" in dur else 1) if dur.split()[0].isdigit() else 30
        qty = max(1, min(per_day * days, 120)) if ctx.meds[brand]["dosage_form"] in ("Tablet", "Capsule") else 1
        oid = uid()
        instructions = " | ".join(x for x in [dose, freq, dur, "Oral" if ctx.meds[brand]["dosage_form"] in ("Tablet", "Capsule", "Syrup", "Suspension") else None, timing] if x)
        out["orders"].append(dict(id=oid, visit_id=vid, order_type="prescription", item_name=f"{brand} {ctx.meds[brand]['strength']}", instructions=instructions,
                                  quantity=money(qty), status="pending", service_area="pharmacy", version=1, created_by=doc["id"], _ts=end, _brand=brand, _visit=v))
        rx_lines.append({"medicine": brand, "dose": dose, "frequency": freq, "duration": dur, "timing": timing})

    # investigations
    chosen = [t for t in invs if chance(0.8)] if not follow else [t for t in invs if chance(0.35)]
    lab_tests = [t for t in chosen if ctx.tests[t]["service_area"] == "laboratory"]
    rad_tests = [t for t in chosen if ctx.tests[t]["service_area"] == "radiology"]
    done_here = chance(0.78)
    inv_lines, inv_time = [], end + timedelta(minutes=rng.randint(5, 30))
    lab_order = None
    if lab_tests and done_here:
        lab_order = _lab(ctx, out, pat, v, lab_tests, inv_time, dx)
    for t in chosen:
        test = ctx.tests[t]
        oid = uid()
        area = test["service_area"]
        verified = done_here and day < TODAY
        order = dict(id=oid, visit_id=vid, order_type="investigation", item_name=t, instructions=pick([None, "Fasting 8-10 hours" if "Fasting" in t or "Lipid" in t else None, "Urgent"]),
                     quantity=money(1), service_area=area, room_number=test["room_number"], version=1, created_by=doc["id"], _ts=end,
                     status=("verified" if verified else "completed" if done_here else "pending"))
        if area == "laboratory" and lab_order:
            order["lab_order_id"] = lab_order["id"]
            order["result_text"] = lab_order["_summary"].get(t)
            order["sample_collected_at"] = lab_order.get("collected_at")
            order["sample_collected_by_user_id"] = lab_order.get("collected_by_user_id")
        if area == "radiology" and done_here:
            ro = _rad(ctx, out, pat, v, test, inv_time)
            order["radiology_order_id"] = ro["id"]
            order["result_text"] = ro["_impression"]
        if order["status"] != "pending":
            order["completed_at"] = inv_time + timedelta(hours=2)
            order["completed_by_user_id"] = pick(ctx.by_role["LAB_TECHNICIAN"] if area == "laboratory" else ctx.by_role["RADIOLOGY_TECHNICIAN"])["id"]
            if verified:
                order["verified_at"] = inv_time + timedelta(hours=3)
                order["verified_by_user_id"] = order["completed_by_user_id"]
        out["orders"].append(order)
        if done_here:
            inv_lines.append((t, float(test["fee"]), area, test["id"], oid, "Laboratory" if area == "laboratory" else "Radiology & Imaging", "LAB" if area == "laboratory" else "RAD", 0))
    if inv_lines:
        ratio = 1.0 if chance(0.94) or day == TODAY else pick([0.5, 0.6, 0.0])
        inv = _invoice(ctx, out, pat, v, inv_time, inv_lines, collector, "billing", ratio, pick(ctx.referred) if chance(0.1) else None)
        for line in out["inv_items"][-len(inv_lines):]:
            lab_item = out["_lab_item_for_order"].pop(line.get("source_opd_visit_order_id"), None)
            if lab_item and lab_order:
                li = lab_order["_items_by_test"].get(line["service_name"])
                if li:
                    out["links"].append(dict(invoice_item_id=line["id"], branch_id=b, source_module="laboratory", source_entity_type="lab_order_item",
                                             source_entity_id=li["id"], meta={"order_number": lab_order["order_number"]}, _ts=inv_time))
    signed = end
    out["revisions"].append(dict(visit_id=vid, version=1, status="finalized", doctor_id=doc["id"], reason="Initial prescription", signed_at=signed,
                                 snapshot={"visit_number": v["visit_number"], "diagnosis": dx, "complaint": complaint, "medicines": rx_lines, "investigations": chosen,
                                           "advice": advice, "follow_up_date": str(follow_date) if follow_date else None}, created_by=doc["id"], _ts=signed))
    out["rx_events"].append(dict(visit_id=vid, actor_id=doc["id"], kind="finalized", detail={"version": 1, "medicines": len(rx_lines), "investigations": len(chosen)}, created_by=doc["id"], _ts=signed))


def _value(lo, hi, abnormal):
    if lo is None:
        return None
    span = hi - lo
    if abnormal:
        v = hi + span * rng.uniform(0.1, 0.8) if chance(0.65) else max(0, lo - span * rng.uniform(0.1, 0.4))
    else:
        v = lo + span * rng.uniform(0.1, 0.9)
    return round(v, 1 if span < 20 else 0)


QUAL = {"Dengue NS1 Ag": ("Negative", "Positive"), "S. Typhi O": ("1:40", "1:160"), "S. Typhi H": ("1:40", "1:320"), "HBsAg": ("Non-reactive", "Reactive"),
        "Anti-HEV IgM": ("Negative", "Positive"), "Blood Group": None, "Albumin": ("Nil", "++"), "Sugar": ("Nil", "+"), "Consistency": ("Formed", "Watery"),
        "Ova/Cyst": ("Not found", "Cyst of E. histolytica found"), "Culture Result": ("No growth after 72 hours", "Salmonella typhi isolated"),
        "AFB": ("Not found", "AFB found (1+)")}


def _lab(ctx, out, pat, v, tests, when, dx) -> dict:
    b = ctx.branch_id
    day = v["visit_date"]
    tech = pick(ctx.by_role["LAB_TECHNICIAN"])
    verifier = pick(ctx.by_role["LAB_TECHNICIAN"])
    past = day < TODAY
    status = "verified" if past else pick(["pending", "collected", "in_progress", "completed"])
    oid = uid()
    o = dict(id=oid, branch_id=b, patient_id=pat["id"], visit_id=v["id"], order_number=docno("LAB", when), status=status, priority="urgent" if chance(0.06) else "routine",
             collected_at=when + timedelta(minutes=15) if status != "pending" else None, collected_by_user_id=tech["id"] if status != "pending" else None,
             received_at=when + timedelta(minutes=30) if status in ("in_progress", "completed", "verified") else None,
             received_by_user_id=tech["id"] if status in ("in_progress", "completed", "verified") else None,
             completed_at=when + timedelta(hours=3) if status in ("completed", "verified") else None, completed_by_user_id=tech["id"] if status in ("completed", "verified") else None,
             verified_at=when + timedelta(hours=4) if status == "verified" else None, verified_by_user_id=verifier["id"] if status == "verified" else None,
             note=None, created_by=tech["id"], _ts=when, _summary={}, _items_by_test={})
    out["lab_orders"].append(o)
    result_id = uid() if status in ("completed", "verified") else None
    if result_id:
        out["lab_results"].append(dict(id=result_id, order_id=oid, report_number=docno("LR", when + timedelta(hours=3)), status="final" if status == "verified" else "preliminary",
                                       overall_interpretation=None, reviewed_at=o["completed_at"], reviewed_by_user_id=tech["id"], approved_at=o["verified_at"],
                                       approved_by_user_id=o["verified_by_user_id"], created_by=tech["id"], _ts=when + timedelta(hours=3)))
    sick = dx.lower()
    for t in tests:
        test = ctx.tests[t]
        analytes = test["_analytes"]
        lo, hi = analytes[0][2], analytes[0][3]
        item = dict(id=uid(), order_id=oid, test_name=t, specimen_type=test["specimen_type"], quantity=money(1), unit_price=test["fee"],
                    reference_range_low=money(lo) if lo is not None else None, reference_range_high=money(hi) if hi is not None else None,
                    reference_range_text=test["normal_range"], unit=analytes[0][1] or None, status="completed" if result_id else "ordered", _ts=when)
        out["lab_items"].append(item)
        o["_items_by_test"][t] = item
        if not result_id:
            continue
        parts = []
        for name, unit, alo, ahi in analytes:
            abnormal = chance(0.22) or ("dengue" in sick and name in ("Platelet Count",)) or ("diabet" in sick and name in ("HbA1c", "Glucose (Fasting)", "Glucose (Random)"))
            if alo is None:
                pair = QUAL.get(name)
                if pair is None:
                    val = pick(D.BLOOD_GROUPS)
                    flag = None
                else:
                    pos = abnormal and (("dengue" in sick and "NS1" in name) or chance(0.25))
                    val, flag = pair[1] if pos else pair[0], ("abnormal" if pos else "normal")
            else:
                if "dengue" in sick and name == "Platelet Count":
                    val = rng.randint(35, 120)
                else:
                    val = _value(alo, ahi, abnormal)
                flag = "high" if val > ahi else "low" if val < alo else "normal"
            out["lab_result_items"].append(dict(result_id=result_id, order_item_id=item["id"], analyte_name=name, value=str(val), unit=unit or None,
                                                reference_range_low=money(alo) if alo is not None else None, reference_range_high=money(ahi) if ahi is not None else None,
                                                flag=flag, method=None, instrument=pick(["Sysmex XN-550", "Beckman AU480", "Roche Cobas e411", "Manual"]), _ts=when + timedelta(hours=3)))
            parts.append(f"{name}: {val} {unit or ''}{' (' + flag[0].upper() + ')' if flag in ('high', 'low') else ''}".strip())
        o["_summary"][t] = "; ".join(parts)
    return o


def _rad(ctx, out, pat, v, test, when) -> dict:
    b = ctx.branch_id
    modality = test["_modality"]
    past = v["visit_date"] < TODAY
    tech = pick(ctx.by_role["RADIOLOGY_TECHNICIAN"])
    status = "verified" if past else pick(["pending", "in_progress", "completed"])
    rid = uid()
    findings, impression = D.RADIOLOGY_FINDINGS.get(modality, ("Study performed. Findings documented.", "See findings."))
    if chance(0.25):
        impression = {"Ultrasound": "Fatty change of liver (grade I).", "X-ray": "Patchy consolidation in right lower zone.", "ECG": "Sinus tachycardia.",
                      "Echo": "Concentric LVH with grade I diastolic dysfunction."}.get(modality, impression)
    o = dict(id=rid, branch_id=b, patient_id=pat["id"], visit_id=v["id"], order_number=docno("RAD", when), modality=modality, study_description=test["test_name"],
             body_part=test["_part"], status=status, priority="routine", scheduled_at=when + timedelta(minutes=30),
             performed_at=when + timedelta(hours=1) if status != "pending" else None, performed_by_user_id=tech["id"] if status != "pending" else None,
             completed_at=when + timedelta(hours=2) if status in ("completed", "verified") else None, completed_by_user_id=tech["id"] if status in ("completed", "verified") else None,
             verified_at=when + timedelta(hours=3) if status == "verified" else None, verified_by_user_id=tech["id"] if status == "verified" else None,
             created_by=tech["id"], _ts=when, _impression=impression if status in ("completed", "verified") else None)
    out["rad_orders"].append(o)
    if status in ("completed", "verified"):
        rep = dict(id=uid(), order_id=rid, report_number=docno("RR", when + timedelta(hours=2)), status="final" if status == "verified" else "draft",
                   overall_findings=findings, impression=impression, recommendation=pick([None, "Clinical correlation suggested.", "Follow-up study after 3 months."]),
                   reviewed_at=o["completed_at"], reviewed_by_user_id=tech["id"], approved_at=o["verified_at"], approved_by_user_id=o["verified_by_user_id"],
                   created_by=tech["id"], _ts=when + timedelta(hours=2))
        out["rad_reports"].append(rep)
        out["rad_sections"] += [dict(report_id=rep["id"], section_name="Findings", content=findings, display_order=0),
                                dict(report_id=rep["id"], section_name="Impression", content=impression, display_order=1)]
        if modality in ("X-ray", "CT", "MRI") and chance(0.3):
            out["pacs"].append(dict(order_id=rid, study_uid=f"2.25.{rng.getrandbits(100)}", accession_number=o["order_number"][-12:], pacs_provider="Orthanc",
                                    status="pending", dicom_patient_id=pat["patient_number"]))
    return o


def _portal_accounts(db, ctx):
    from app.core.security import get_password_hash
    h = get_password_hash("Patient@123")
    rows = []
    for p in rng.sample(ctx.patients, 600):
        if not p["email"]:
            p_email = f"{slug(p['first_name']).replace('.', '')}{rng.randint(10, 9999)}@gmail.com"
        else:
            p_email = p["email"]
        rows.append(dict(branch_id=ctx.branch_id, patient_id=p["id"], username=f"{slug(p['first_name']).replace('.', '')}{rng.randint(100, 99999)}",
                         email=p_email, full_name=f"{p['first_name']} {p['last_name']}", hashed_password=h, phone=p["phone"],
                         last_login_at=NOW - timedelta(days=rng.randint(0, 120)) if chance(0.7) else None, _ts=at(p["_reg"], 12)))
    seen = set()
    rows = [r for r in rows if not (r["username"] in seen or r["email"] in seen or seen.add(r["username"]) or seen.add(r["email"]))]
    db.insert("patient_portal_accounts", rows)
    ctx.portal = rows


def _pharmacy(db: Inserter, ctx, visits, orders) -> None:
    b = ctx.branch_id
    pharmacists = ctx.by_role["PHARMACIST"]
    customers, cust_by_patient, sales, sale_items, dispenses, returns = [], {}, [], [], [], []
    sold = defaultdict(lambda: defaultdict(float))  # med -> month -> qty
    n_cust = 0

    def customer(pat):
        nonlocal n_cust
        if pat and pat["id"] in cust_by_patient:
            return cust_by_patient[pat["id"]]
        n_cust += 1
        if pat:
            c = dict(id=uid(), branch_id=b, patient_id=pat["id"], customer_number=f"PHC-{n_cust:06d}", name=f"{pat['first_name']} {pat['last_name']}",
                     phone=pat["phone"], email=pat["email"], address=pat["address"], note=None, _ts=at(pat["_reg"], 12))
            cust_by_patient[pat["id"]] = c
        else:
            f, l, _ = person()
            c = dict(id=uid(), branch_id=b, customer_number=f"PHC-{n_cust:06d}", name=full(f, l), phone=phone(), note="Walk-in customer", _ts=at(START, 10))
        customers.append(c)
        return c

    def sale(pat, day, items, visit=None):
        when = at(day, rng.randint(9, 21), rng.randint(0, 59))
        if when > NOW:
            when = NOW - timedelta(minutes=rng.randint(5, 120))
        c = customer(pat)
        sid = uid()
        sub = 0.0
        ph = pick(pharmacists)
        for brand, qty, order in items:
            med = ctx.meds[brand]
            price = float(med["sale_price"])
            line = round(price * qty, 2)
            sub += line
            sale_items.append(dict(id=uid(), sale_id=sid, medicine_id=med["id"], quantity=money(qty), returned_quantity=money(0), unit_price=med["sale_price"],
                                   line_total=money(line), batch_no=f"{brand[:3].upper()}{when:%y%m}{rng.randint(1, 9)}", expiry_date=day + timedelta(days=rng.randint(300, 900)),
                                   source_visit_order_id=order["id"] if order else None, cost_amount=money(float(med["purchase_price"]) * qty), created_by=ph["id"], _ts=when))
            sold[brand][day.strftime("%Y-%m")] += qty
            if order:
                order["status"] = "completed"
                order["completed_at"] = when
                order["completed_by_user_id"] = ph["id"]
                dispenses.append(dict(patient_id=pat["id"], branch_id=b, prescription_ref=visit["visit_number"], medicine_name=order["item_name"], quantity=money(qty),
                                      requested_quantity=order["quantity"], unit_price=med["sale_price"], total_price=money(line), status="dispensed",
                                      source_visit_id=visit["id"], source_visit_order_id=order["id"], dispensed_by_user_id=ph["id"], returned_quantity=money(0),
                                      note="Dispensed against OPD prescription", created_by=ph["id"], _ts=when))
        disc = round(sub * 0.05, 2) if sub > 1000 and chance(0.6) else 0
        method, provider = _payment_method()
        sales.append(dict(id=sid, branch_id=b, customer_id=c["id"], patient_id=pat["id"] if pat else None, sale_number=docno("SALE", when), sale_date=day,
                          subtotal=money(sub), discount_amount=money(disc), return_amount=money(0), net_payable=money(sub - disc), paid_amount=money(sub - disc),
                          payment_method=method if method != "bank_transfer" else "cash", payment_provider=provider if method != "bank_transfer" else None,
                          status="completed", note=None, sold_by_user_id=ph["id"], source_visit_id=visit["id"] if visit else None, created_by=ph["id"], _ts=when))

    rx_by_visit = defaultdict(list)
    for o in orders:
        if o["order_type"] == "prescription":
            rx_by_visit[o["visit_id"]].append(o)
    pat_by_id = {p["id"]: p for p in ctx.patients}
    for v in visits:
        rxs = rx_by_visit.get(v["id"])
        if rxs and chance(0.6):
            items = [(o["_brand"], float(o["quantity"]) if chance(0.75) else max(1, float(o["quantity"]) // 2), o) for o in rxs if chance(0.9)]
            if items:
                sale(pat_by_id[v["patient_id"]], v["visit_date"], items, v)
    common = ["Napa", "Napa Extra", "Ace", "Seclo", "Sergel", "Maxpro", "Fexo", "Alatrol", "Orsaline-N", "Entacyd Plus", "Flatameal DS", "Tusca", "Calbo-D",
              "Neuro-B", "Comet", "Osartil", "Camlodin", "Ecosprin", "Monas", "Motigut", "Zinc B", "Bextram Gold", "Thyrox", "Atova"]
    for _ in range(6500):
        day = TODAY - timedelta(days=int(365 * (1 - rng.random() ** 1.3)))
        pat = pick(ctx.patients) if chance(0.35) else None
        items = [(pick(common), rng.choice([2, 4, 6, 10, 10, 20, 30]), None) for _ in range(rng.randint(1, 4))]
        sale(pat, day, items)
    # a few returns
    for si in rng.sample(sale_items, 220):
        if (si["_ts"] + timedelta(days=1)).date() > TODAY:
            continue
        q = max(1.0, float(si["quantity"]) // 3)
        si["returned_quantity"] = money(q)
        returns.append(dict(branch_id=b, sale_id=si["sale_id"], sale_item_id=si["id"], medicine_id=si["medicine_id"], return_number=docno("RET", si["_ts"] + timedelta(days=1)),
                            returned_at=(si["_ts"] + timedelta(days=1)).date(), quantity=money(q), unit_price=si["unit_price"], total_amount=money(q * float(si["unit_price"])),
                            batch_no=si["batch_no"], expiry_date=si["expiry_date"], note=pick(["Duplicate purchase", "Doctor changed medicine", "Wrong strength"]),
                            returned_by_user_id=pick(pharmacists)["id"], _ts=si["_ts"] + timedelta(days=1)))
    sale_by_id = {s["id"]: s for s in sales}
    for r in returns:
        s = sale_by_id[r["sale_id"]]
        r["customer_id"] = s["customer_id"]
        s["return_amount"] = money(float(s["return_amount"]) + float(r["total_amount"]))
        s["net_payable"] = money(float(s["net_payable"]) - float(r["total_amount"]))
        s["status"] = "partially_returned"

    # purchases so that stock covers sales; movements chronological per medicine
    purchases, movements = [], []
    months, cursor = [], START.replace(day=1)
    while cursor <= TODAY:
        months.append(cursor.strftime("%Y-%m"))
        cursor = (cursor + timedelta(days=32)).replace(day=1)
    depots = [s["name"] for s in ctx.suppliers if "Depot" in s["name"]]
    for brand, med in ctx.meds.items():
        stock = 0.0
        for m in months:
            need = sold[brand].get(m, 0)
            y, mo = map(int, m.split("-"))
            pday = datetime(y, mo, 2, tzinfo=TZ).date()
            if pday < START:
                pday = START
            if pday > TODAY:
                continue
            qty = math.ceil(max(need * 1.2 + float(med["reorder_level"]) - stock, float(med["reorder_level"])) / 10) * 10
            when = at(pday, 11, rng.randint(0, 59))
            pid = uid()
            purchases.append(dict(id=pid, branch_id=b, medicine_id=med["id"], purchase_number=docno("PUR", when), purchase_date=pday,
                                  supplier_name=pick(depots),
                                  invoice_number=f"INV/{m.replace('-', '')}/{rng.randint(1000, 9999)}", batch_no=f"{brand[:3].upper()}{m.replace('-', '')[2:]}",
                                  expiry_date=pday + timedelta(days=rng.randint(450, 900)), quantity=money(qty), bonus_quantity=money(0), unit_cost=med["purchase_price"],
                                  sale_price=med["sale_price"], total_amount=money(qty * float(med["purchase_price"])), note=None,
                                  purchased_by_user_id=pick(pharmacists)["id"], _ts=when))
            movements.append(dict(branch_id=b, medicine_id=med["id"], movement_type="purchase", reference_type="pharmacy_purchase", reference_id=pid,
                                  quantity_change=money(qty), stock_before=money(stock), stock_after=money(stock + qty), batch_no=purchases[-1]["batch_no"],
                                  expiry_date=purchases[-1]["expiry_date"], unit_cost=med["purchase_price"], sale_price=med["sale_price"], _ts=when))
            stock += qty
            if need:
                movements.append(dict(branch_id=b, medicine_id=med["id"], movement_type="sale", reference_type="pharmacy_sale", quantity_change=money(-need),
                                      stock_before=money(stock), stock_after=money(stock - need), note=f"Sales for {m}", _ts=at(min(TODAY, pday + timedelta(days=27)), 20)))
                stock -= need
        med["stock_quantity"] = money(stock)
        med["inventory_value"] = money(stock * float(med["purchase_price"]))
    db.insert("pharmacy_customers", customers)
    n_customers = len(customers)
    db.insert("pharmacy_sales", sales)
    db.insert("pharmacy_sale_items", sale_items)
    db.insert("pharmacy_sale_returns", returns)
    db.insert("pharmacy_dispenses", dispenses)
    db.insert("pharmacy_purchases", purchases)
    db.insert("pharmacy_stock_movements", movements)
    db.update("update pharmacy_medicines set stock_quantity=:q, inventory_value=:v where id=:i",
              [dict(q=m["stock_quantity"], v=m["inventory_value"], i=m["id"]) for m in ctx.meds.values()])
    db.update("update opd_visit_orders set status=:s, completed_at=:c, completed_by_user_id=:u where id=:i",
              [dict(s=o["status"], c=o.get("completed_at"), u=o.get("completed_by_user_id"), i=o["id"]) for o in orders if o["order_type"] == "prescription" and o["status"] == "completed"])
    ctx.pharmacy_sales, ctx.pharmacy_purchases, ctx.pharmacy_customers = sales, purchases, customers

    # pharmacy-desk diagnostics (walk-in investigation bookings)
    inv_rows, inv_items = [], []
    lab_settings = [t for t in ctx.tests.values() if t["service_area"] == "laboratory"]
    for _ in range(1800):
        day = TODAY - timedelta(days=int(365 * (1 - rng.random() ** 1.3)))
        pat = pick(ctx.patients)
        chosen = rng.sample(lab_settings, rng.randint(1, 3))
        fee = sum(float(t["fee"]) for t in chosen)
        disc = round(fee * 0.1) if chance(0.2) else 0
        status = "reported" if day < TODAY else pick(["ordered", "sample_collected"])
        iid = uid()
        inv_rows.append(dict(id=iid, branch_id=b, setting_id=chosen[0]["id"], customer_id=customer(pat)["id"], patient_id=pat["id"],
                             investigation_number=docno("INVEST", at(day, 10)), ordered_at=day, status=status, fee=money(fee), discount_amount=money(disc),
                             total_amount=money(fee - disc), result_text="Reports within normal limits." if status == "reported" else None,
                             report_title=chosen[0]["test_name"], note=None, _ts=at(day, rng.randint(8, 20))))
        for t in chosen:
            inv_items.append(dict(investigation_id=iid, setting_id=t["id"], status="reported" if status == "reported" else "ordered", fee=t["fee"],
                                  normal_range_snapshot=t["normal_range"], unit_snapshot=t["unit"], description_snapshot=t["description"],
                                  report_header_snapshot=t["report_header"], report_template_snapshot=t["report_template"],
                                  report_note_template_snapshot=t["report_note_template"], requires_report=True, _ts=at(day, 11)))
    db.insert("pharmacy_customers", customers[n_customers:])
    db.insert("pharmacy_investigations", inv_rows)
    db.insert("pharmacy_investigation_items", inv_items)

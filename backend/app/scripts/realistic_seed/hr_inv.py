"""HR operations (attendance, rosters, leave, payroll...) and inventory movements."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from . import bd_data as D
from .core import NOW, START, TODAY, Inserter, at, chance, money, pick, rng, uid
from .helpers import docno, full, person, phone

BASIC_BY_GRADE = {"G1": 250000, "G2": 180000, "G3": 90000, "G4": 65000, "G5": 42000, "G6": 30000, "G7": 22000, "G8": 18000, "G9": 13000, "G10": 11000}


def build(db: Inserter, ctx) -> None:
    _hr(db, ctx)
    _inventory(db, ctx)


def _hr(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    emps = ctx.employees
    grade_of = {d: g for d, g in D.HR_DESIGNATIONS}
    desig_name = {v: k for k, v in ctx.desig.items()}
    hr_user = ctx.by_role["HR_MANAGER"][0]
    structures, revisions = [], []
    for e in emps:
        basic = BASIC_BY_GRADE[grade_of[desig_name[e["designation_id"]]]] * rng.uniform(0.9, 1.15)
        basic = round(basic, -2)
        e["_basic"] = basic
        night = 3000 if e["employee_category"] in ("nurse", "doctor", "security") else 0
        structures.append(dict(branch_id=b, employee_id=e["id"], effective_from=max(e["joining_date"], START - timedelta(days=200)), basic_salary=money(basic),
                               house_rent_allowance=money(round(basic * 0.5, -1)), medical_allowance=money(1500 if basic < 50000 else 3000), transport_allowance=money(1500 if basic < 50000 else 5000),
                               food_allowance=money(1800), night_duty_allowance=money(night), on_call_allowance=money(5000 if e["employee_category"] == "doctor" else 0),
                               emergency_duty_allowance=money(0), overtime_hourly_rate=money(round(basic / 208 * 1.5, 2)), bonus_incentive=money(0),
                               tax_deduction=money(round(basic * 0.05, -1) if basic > 40000 else 0), provident_fund_deduction=money(round(basic * 0.05, -1)), other_deductions=money(0)))
        if chance(0.35) and e["joining_date"] < START:
            revisions.append(dict(employee_id=e["id"], branch_id=b, effective_from=date(TODAY.year, 7, 1) if date(TODAY.year, 7, 1) <= TODAY else START,
                                  components={"basic_salary": basic, "house_rent": round(basic * 0.5, -1), "increment_percentage": pick([5, 7, 10])}, _ts=at(date(TODAY.year, 7, 1), 10)))
    db.insert("hr_salary_structures", structures)
    db.insert("hr_salary_revisions", revisions)

    # attendance: last 180 days
    att, rosters = [], []
    shift_by_cat = {"nurse": ctx.shifts[:3], "doctor": [ctx.shifts[3], ctx.shifts[1]], "security": ctx.shifts[:3], "other": ctx.shifts[:3]}
    for e in emps:
        shifts = shift_by_cat.get(e["employee_category"], [ctx.shifts[3]])
        rotational = e["employee_category"] in ("nurse", "security", "other")
        for k in range(180, -1, -1):
            d = TODAY - timedelta(days=k)
            if d < e["joining_date"]:
                continue
            if d.weekday() == 4 and not rotational:
                continue
            if rotational and rng.random() < 1 / 7:
                continue
            sh = pick(shifts)
            r = rng.random()
            status = "present" if r < 0.86 else "late" if r < 0.93 else "on_leave" if r < 0.965 else "absent" if r < 0.985 else "half_day"
            if d == TODAY:
                status = pick(["present", "present", "late"])
            sh_h, sh_m = map(int, sh["start_time"].split(":"))
            late = rng.randint(16, 55) if status == "late" else 0
            cin = at(d, sh_h, sh_m) - timedelta(minutes=rng.randint(0, 12)) + timedelta(minutes=late) if status not in ("absent", "on_leave") else None
            hours = {"present": 8, "late": 7.5, "half_day": 4}.get(status, 0)
            cout = cin + timedelta(hours=hours, minutes=rng.randint(0, 30)) if cin and (d < TODAY) else None
            att.append(dict(branch_id=b, employee_id=e["id"], attendance_date=d, check_in_at=cin, check_out_at=cout, status=status, working_hours=money(hours if cout else 0),
                            late_minutes=late, early_leave_minutes=0 if status != "half_day" else 240, correction_status="approved" if chance(0.01) else None, _ts=cin or at(d, 9)))
        if e["employee_category"] in ("nurse", "doctor", "security", "other"):
            area = {"nurse": wards_for(e), "doctor": "OPD", "security": pick(["Main Gate", "Emergency Gate", "Parking"]), "other": pick(["General Ward", "Emergency", "OT"])}[e["employee_category"]]
            for k in range(-30, 15):
                d = TODAY + timedelta(days=k)
                sh = pick(shifts)
                rosters.append(dict(branch_id=b, employee_id=e["id"], shift_id=sh["id"], roster_date=d, duty_area=area, duty_type=sh["shift_type"],
                                    status="completed" if d < TODAY else "assigned", _ts=at(d - timedelta(days=7), 10)))
    db.insert("hr_attendance", att)
    db.insert("hr_duty_rosters", rosters)

    leaves, overtime, loans, adjustments = [], [], [], []
    for _ in range(750):
        e = pick(emps)
        lt = pick(ctx.leave_types[:3] * 4 + ctx.leave_types[3:])
        start = TODAY - timedelta(days=rng.randint(-20, 340))
        days = 1 if lt["code"] in ("CL",) and chance(0.6) else rng.randint(1, 5) if lt["code"] != "ML" else 112
        st = ("approved" if chance(0.82) else "rejected") if start < TODAY else pick(["pending", "pending", "approved"])
        leaves.append(dict(branch_id=b, employee_id=e["id"], leave_type_id=lt["id"], start_date=start, end_date=start + timedelta(days=days - 1), number_of_days=money(days),
                           reason=pick(["Family program", "Fever", "Personal work", "Wedding in family", "Eid vacation", "Child sick", "Medical check-up", "Village visit"]),
                           status=st, approved_by_user_id=hr_user["id"] if st != "pending" else None, approval_remarks="Approved" if st == "approved" else ("Short staffed" if st == "rejected" else None),
                           _ts=at(start - timedelta(days=rng.randint(1, 10)), 11)))
    for _ in range(950):
        e = pick([x for x in emps if x["employee_category"] in ("nurse", "doctor", "lab_technician", "other", "security")])
        d = TODAY - timedelta(days=rng.randint(0, 330))
        st = "approved" if d < TODAY - timedelta(days=3) else pick(["pending", "approved"])
        overtime.append(dict(branch_id=b, employee_id=e["id"], overtime_date=d, overtime_hours=money(pick([2, 3, 4, 6])), overtime_type=pick(["emergency", "regular", "holiday", "night"]),
                             status=st, reason=pick(["Emergency duty coverage", "Staff shortage", "Mass casualty", "Eid holiday duty", "Extra OT list"]),
                             approved_by_user_id=hr_user["id"] if st == "approved" else None, _ts=at(d, 20)))
    for e in rng.sample(emps, 50):
        amt = pick([20000, 30000, 50000, 100000])
        inst = amt / pick([5, 10])
        start_m = (TODAY - timedelta(days=rng.randint(30, 300))).strftime("%Y-%m")
        paid_months = max(0, (TODAY.year - int(start_m[:4])) * 12 + TODAY.month - int(start_m[5:]))
        remaining = max(0, amt - inst * paid_months)
        loans.append(dict(branch_id=b, employee_id=e["id"], loan_type=pick(["advance", "advance", "personal", "festival"]), approved_amount=money(amt), monthly_installment=money(inst),
                          deduction_start_month=start_m, remaining_balance=money(remaining), status="active" if remaining else "closed", note=pick(["Festival advance", "Medical emergency", "House rent advance"]),
                          _ts=at(date(int(start_m[:4]), int(start_m[5:]), 1), 11)))
    db.insert("hr_leave_requests", leaves)
    db.insert("hr_overtime_requests", overtime)
    db.insert("hr_employee_loans", loans)

    # monthly payroll
    runs, items = [], []
    m = START.replace(day=1)
    while m <= TODAY.replace(day=1):
        month = m.strftime("%Y-%m")
        current = m == TODAY.replace(day=1)
        rid = uid()
        g_sum = d_sum = n_sum = 0.0
        count = 0
        for e, s in zip(emps, structures):
            if e["joining_date"] > (m + timedelta(days=27)):
                continue
            basic = float(s["basic_salary"])
            allow = sum(float(s[k]) for k in ("house_rent_allowance", "medical_allowance", "transport_allowance", "food_allowance", "night_duty_allowance", "on_call_allowance"))
            ot_h = rng.choice([0, 0, 0, 4, 8, 12])
            ot = ot_h * float(s["overtime_hourly_rate"])
            absent = rng.choice([0] * 12 + [1, 2])
            att_ded = round(basic / 30 * absent, 2)
            gross = basic + allow + ot
            ded = float(s["tax_deduction"]) + float(s["provident_fund_deduction"]) + att_ded
            net = gross - ded
            g_sum += gross
            d_sum += ded
            n_sum += net
            count += 1
            items.append(dict(payroll_run_id=rid, employee_id=e["id"], payroll_month=month, present_days=money(26 - absent), absent_days=money(absent), late_days=money(rng.randint(0, 3)),
                              unpaid_leave_days=money(0), overtime_hours=money(ot_h), basic_salary=money(basic), total_allowances=money(allow), overtime_amount=money(ot), gross_salary=money(gross),
                              tax_deduction=s["tax_deduction"], provident_fund_deduction=s["provident_fund_deduction"], loan_deduction=money(0), attendance_deduction=money(att_ded),
                              other_deductions=money(0), total_deductions=money(ded), net_salary=money(net), payment_status="unpaid" if current else "paid",
                              paid_at=None if current else at(min(TODAY, (m + timedelta(days=37))), 12), calculation_note=f"{26 - absent} present, {absent} absent, {ot_h} OT hours",
                              staff_meal_deduction=money(0), adjustment_earnings=money(0), adjustment_deductions=money(0), _ts=at(min(TODAY, m + timedelta(days=27)), 18)))
        runs.append(dict(id=rid, branch_id=b, payroll_month=month, status="calculated" if current else "finalized", total_employees=count, total_gross_salary=money(g_sum),
                         total_deductions=money(d_sum), total_net_salary=money(n_sum), approved_by_user_id=None if current else hr_user["id"],
                         finalized_at=None if current else at(min(TODAY, m + timedelta(days=30)), 12), note=f"Monthly payroll {m:%B %Y}", _ts=at(min(TODAY, m + timedelta(days=27)), 18)))
        m = (m + timedelta(days=32)).replace(day=1)
    db.insert("hr_payroll_runs", runs)
    db.insert("hr_payroll_items", items)
    ctx.payroll_runs = runs
    cur_items = [i for i in items if i["payroll_month"] == TODAY.strftime("%Y-%m")]
    for it in rng.sample(cur_items, min(120, len(cur_items))):
        adjustments.append(dict(employee_id=it["employee_id"], branch_id=b, payroll_item_id=it["id"], target_month=it["payroll_month"], kind=pick(["bonus", "bonus", "arrear", "deduction"]),
                                amount=money(pick([500, 1000, 2000, 5000])), reason=pick(["Performance incentive", "Night duty arrear", "Uniform deduction", "Victory Day special duty"]),
                                status=pick(["pending", "approved"]), approved_by_user_id=hr_user["id"]))
    db.insert("hr_payroll_adjustments", adjustments)

    reviews, docs, letters = [], [], []
    for e in emps:
        for period in ("2026-H1", "2025-H2"):
            if chance(0.8):
                rating = round(rng.uniform(2.8, 5.0), 1)
                reviews.append(dict(employee_id=e["id"], review_period=period, rating=money(rating), feedback=pick(["Punctual and cooperative.", "Good patient handling.", "Needs improvement in documentation.", "Excellent team player.", "Consistently meets targets."]),
                                    kpi_summary=pick(["Attendance, patient satisfaction, documentation", "Turnaround time, accuracy", "Collections, reconciliation"]),
                                    recommendation="Eligible for increment" if rating >= 4 else "Training recommended", _ts=at(TODAY - timedelta(days=rng.randint(10, 200)), 15)))
        for dt, fn in (("nid", "nid.pdf"), ("cv", "cv.pdf"), ("certificate", "certificate.pdf")):
            if chance(0.7):
                docs.append(dict(employee_id=e["id"], document_type=dt, file_name=f"{e['staff_code']}-{fn}", file_url=f"/uploads/hr/{e['staff_code']}/{fn}", expiry_date=None, note=None))
        if e.get("license_number"):
            docs.append(dict(employee_id=e["id"], document_type="license", file_name=f"{e['staff_code']}-bmdc.pdf", file_url=f"/uploads/hr/{e['staff_code']}/bmdc.pdf",
                             expiry_date=TODAY + timedelta(days=rng.randint(-30, 900)), note="BMDC registration"))
    for e in rng.sample(emps, 90):
        lt = pick(["employment", "experience", "salary_certificate", "noc", "promotion"])
        letters.append(dict(employee_id=e["id"], letter_type=lt, title=f"{lt.replace('_', ' ').title()} letter - {e['full_name']}",
                            body=f"This is to certify that {e['full_name']} ({e['staff_code']}) has been working at Dhaka Central Hospital since {e['joining_date']:%d %B %Y}.",
                            status=pick(["draft", "issued", "issued"])))
    db.insert("hr_performance_reviews", reviews)
    db.insert("hr_employee_documents", docs)
    db.insert("hr_letters", letters)
    jobs = []
    for title, dept, n, sal in [("ICU Staff Nurse", "NUR", 6, "BDT 35,000 - 45,000"), ("Medical Officer (Emergency)", "EMR", 3, "BDT 60,000 - 75,000"), ("Lab Technologist", "LAB", 2, "BDT 28,000 - 35,000"),
                                ("Pharmacist (Grade A)", "PHR", 2, "BDT 30,000 - 40,000"), ("Front Desk Executive", "ADM", 3, "BDT 20,000 - 25,000"), ("Consultant Cardiologist", "CARD", 1, "Negotiable"),
                                ("Radiographer", "RAD", 2, "BDT 28,000 - 35,000"), ("Accounts Officer", "ACC", 1, "BDT 35,000 - 45,000"), ("Ward Boy", "NUR", 8, "BDT 12,000 - 14,000"),
                                ("Biomedical Engineer", "ADM", 1, "BDT 50,000 - 65,000"), ("Dietitian", "CLN", 1, "BDT 35,000 - 40,000"), ("Ambulance Driver", "TRN", 2, "BDT 18,000 - 22,000")]:
        jobs.append(dict(branch_id=b, department_id=ctx.depts[dept][0], title=title, number_of_positions=n, status=pick(["open", "open", "closed", "on_hold"]),
                         closing_date=TODAY + timedelta(days=rng.randint(-40, 40)), salary_range=sal, description=f"Recruitment for {title} at Dhaka Central Hospital", _ts=at(TODAY - timedelta(days=rng.randint(20, 120)), 10)))
    db.insert("hr_recruitment_jobs", jobs)
    cands = []
    for j in jobs:
        for _ in range(rng.randint(5, 15)):
            f, l, g = person()
            cands.append(dict(job_id=j["id"], full_name=full(f, l), phone=phone(), email=f"{f.split()[-1].lower()}.{l.lower()}{rng.randint(1, 99)}@gmail.com",
                              status=pick(["applied", "applied", "shortlisted", "interviewed", "rejected", "selected"]), interview_at=at(TODAY + timedelta(days=rng.randint(-30, 14)), rng.randint(10, 16)),
                              notes=pick([None, "Experienced at Square Hospital", "Fresh graduate", "Good communication", "Requested higher salary"])))
    db.insert("hr_candidates", cands)
    res = []
    for e in rng.sample(emps, 16):
        rd = TODAY - timedelta(days=rng.randint(0, 200))
        st = pick(["applied", "approved", "approved", "completed"])
        res.append(dict(employee_id=e["id"], resignation_date=rd, last_working_date=rd + timedelta(days=30), status=st, reason=pick(["Higher study abroad", "Better opportunity", "Family relocation", "Personal reasons"]),
                        exit_interview_note="Exit interview completed" if st == "completed" else None, final_settlement_amount=money(e["_basic"] * 1.5 if st == "completed" else 0),
                        clearance_status="cleared" if st == "completed" else "pending", _ts=at(rd, 11)))
    db.insert("hr_resignations", res)
    db.insert("hr_audit_logs", [dict(branch_id=b, actor_user_id=hr_user["id"], action="payroll.process", entity_type="hr_payroll_run", entity_id=str(r["id"]), detail=r["payroll_month"], _ts=r["_ts"]) for r in runs] +
              [dict(branch_id=b, actor_user_id=hr_user["id"], action="leave.approve", entity_type="hr_leave_request", entity_id=str(l["id"]), detail=l["status"], _ts=l["_ts"]) for l in leaves[:300]])


def wards_for(e):
    return pick([w[0] for w in D.WARDS])


def _inventory(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    inv_staff = ctx.by_role["INVENTORY_STAFF"] + ctx.by_role["INVENTORY_MANAGER"]
    actor = lambda: pick(inv_staff)["id"]
    main = ctx.stores["Central Store"]
    receivings, batches, txns, issues, transfers, adjustments, store_items, prs, reqs = ([] for _ in range(9))
    for item in ctx.items:
        stock, value = 0.0, 0.0
        sub = ctx.stores.get(item["_store"], main)
        sub_qty = 0.0
        m = START.replace(day=1)
        while m <= TODAY:
            rday = max(START, m + timedelta(days=rng.randint(0, 5)))
            if rday > TODAY:
                break
            qty = float(round(float(item["reorder_level"]) * rng.uniform(1.0, 2.2)))
            cost = item["_cost"] * rng.uniform(0.95, 1.08)
            rid, bid = uid(), uid()
            exp = rday + timedelta(days=rng.randint(300, 1000)) if item["item_type"] in ("consumable", "implant") else None
            batch_no = f"B{rday:%y%m}-{item['item_code'][-3:]}"
            receivings.append(dict(id=rid, item_id=item["id"], supplier_id=item["supplier_id"], invoice_number=f"GRN-{rday:%Y%m%d}-{item['item_code'][-3:]}", received_date=rday, department="Central Store",
                                   batch_no=batch_no, expiry_date=exp, quantity=money(qty), unit_cost=money(cost), total_cost=money(qty * cost), store_id=main["id"],
                                   created_by=actor(), updated_by=ctx.super_id, _ts=at(rday, 11)))
            batches.append(dict(id=bid, item_id=item["id"], batch_no=batch_no, expiry_date=exp, manufacturing_date=(exp - timedelta(days=730)) if exp else None, quantity=money(qty),
                                location=item["_store"], unit_cost=money(cost), total_cost=money(qty * cost), store_id=main["id"], created_by=actor(), updated_by=ctx.super_id, _ts=at(rday, 11)))
            txns.append(dict(item_id=item["id"], batch_id=bid, transaction_type="receive", reference_type="stock_receiving", reference_id=rid, quantity_change=money(qty),
                             stock_before=money(stock), stock_after=money(stock + qty), store_id=main["id"], unit_cost=money(cost), cost_amount=money(qty * cost), note="Goods received",
                             created_by=actor(), updated_by=ctx.super_id, _ts=at(rday, 11)))
            stock += qty
            # transfer to sub store and consume
            if sub is not main:
                tq = float(round(qty * rng.uniform(0.6, 0.9)))
                tday = min(TODAY, rday + timedelta(days=rng.randint(1, 4)))
                done = tday < TODAY - timedelta(days=1)
                transfers.append(dict(item_id=item["id"], batch_id=bid, source_location="Central Store", destination_location=sub["name"], quantity=money(tq), transfer_date=tday,
                                      status="received" if done else pick(["requested", "approved", "issued"]), source_store_id=main["id"], destination_store_id=sub["id"], requested_by=actor(),
                                      approved_by=actor() if done else None, issued_by=actor() if done else None, received_by=actor() if done else None, requested_quantity=money(tq),
                                      approved_quantity=money(tq if done else 0), issued_quantity=money(tq if done else 0), received_quantity=money(tq if done else 0),
                                      approved_at=at(tday, 12) if done else None, issued_at=at(tday, 13) if done else None, received_at=at(tday, 15) if done else None,
                                      note=None, created_by=actor(), updated_by=ctx.super_id, _ts=at(tday, 10)))
                if done:
                    txns.append(dict(item_id=item["id"], batch_id=bid, transaction_type="transfer_out", reference_type="stock_transfer", quantity_change=money(-tq), stock_before=money(stock),
                                     stock_after=money(stock - tq), store_id=main["id"], note=f"Transfer to {sub['name']}", created_by=actor(), updated_by=ctx.super_id, _ts=at(tday, 13)))
                    stock -= tq
                    sub_qty += tq
                    use = float(round(tq * rng.uniform(0.7, 0.95)))
                    for part in range(3):
                        q = round(use / 3)
                        iday = min(TODAY, tday + timedelta(days=5 + 8 * part))
                        dept = sub["name"].replace(" Store", "")
                        issues.append(dict(item_id=item["id"], batch_id=bid, department=dept, requestor=full(*person()[:2]), purpose=f"{dept} daily use", quantity=money(q), issue_date=iday,
                                           store_id=sub["id"], note=None, created_by=actor(), updated_by=ctx.super_id, _ts=at(iday, 10)))
                        sub_qty -= q
            m = (m + timedelta(days=32)).replace(day=1)
        if chance(0.25):
            adj = pick([-2, -3, -5, 2])
            adjustments.append(dict(item_id=item["id"], adjustment_type="deduction" if adj < 0 else "addition", quantity_change=money(abs(adj)), reason="Physical count variance" if adj > 0 else "Damaged / expired",
                                    note=None, store_id=main["id"], status=pick(["posted", "posted", "pending"]), approved_by=ctx.super_id, created_by=actor(), updated_by=ctx.super_id,
                                    _ts=at(TODAY - timedelta(days=rng.randint(1, 60)), 16)))
            stock += adj
        item["stock_quantity"] = money(max(0, stock + max(0, sub_qty)))
        item["stock_value"] = money(float(item["stock_quantity"]) * item["_cost"])
        store_items.append(dict(store_id=main["id"], item_id=item["id"], quantity_on_hand=money(max(0, stock)), reserved_quantity=money(0), reorder_level=item["reorder_level"],
                                minimum_stock_level=item["minimum_stock_level"], maximum_stock_level=item["maximum_stock_level"], location="Rack " + pick("ABCDEFG") + str(rng.randint(1, 9))))
        if sub is not main:
            store_items.append(dict(store_id=sub["id"], item_id=item["id"], quantity_on_hand=money(max(0, sub_qty)), reserved_quantity=money(0), reorder_level=money(float(item["reorder_level"]) / 3),
                                    minimum_stock_level=money(0), maximum_stock_level=money(float(item["reorder_level"]) * 2), location="Shelf " + str(rng.randint(1, 6))))
        if float(item["stock_quantity"]) < float(item["reorder_level"]) * 1.2:
            prs.append(dict(item_id=item["id"], supplier_id=item["supplier_id"], department="Central Store", requested_quantity=money(float(item["reorder_level"]) * 2), priority=pick(["normal", "urgent"]),
                            expected_date=TODAY + timedelta(days=rng.randint(3, 15)), status=pick(["requested", "approved", "ordered"]), note="Below reorder level", requested_by=actor(),
                            created_by=actor(), updated_by=ctx.super_id))
    for _ in range(420):
        item = pick(ctx.items)
        sub = ctx.stores.get(item["_store"], main)
        d = TODAY - timedelta(days=rng.randint(0, 120))
        st = pick(["approved", "issued", "issued", "partially_approved", "rejected", "draft"]) if d < TODAY - timedelta(days=2) else pick(["draft", "submitted"])
        q = float(round(float(item["reorder_level"]) * rng.uniform(0.1, 0.4)) or 1)
        reqs.append(dict(item_id=item["id"], source_store_id=main["id"], destination_store_id=(sub if sub is not main else ctx.stores["OPD Store"])["id"], department=sub["name"].replace(" Store", ""),
                         requested_quantity=money(q), approved_quantity=money(q if st in ("approved", "issued") else q / 2 if st == "partially_approved" else 0),
                         issued_quantity=money(q if st == "issued" else 0), priority=pick(["normal", "normal", "urgent"]), required_date=d + timedelta(days=2), reason="Ward/department requirement",
                         status=st, requested_by=actor(), approved_by=actor() if st in ("approved", "issued", "partially_approved") else None, rejected_by=actor() if st == "rejected" else None,
                         issued_by=actor() if st == "issued" else None, _ts=at(d, 10)))
    for name, rows in (("stock_receivings", receivings), ("stock_batches", batches), ("inventory_stock_transactions", txns), ("stock_transfers", transfers),
                       ("stock_issues", issues), ("stock_adjustments", adjustments), ("inventory_store_items", store_items), ("purchase_requests", prs), ("inventory_requisitions", reqs)):
        db.insert(name, rows)
    db.update("update inventory_items set stock_quantity=:q, stock_value=:v where id=:i", [dict(q=i["stock_quantity"], v=i["stock_value"], i=i["id"]) for i in ctx.items])
    ctx.receivings = receivings

    # reagent usage / wastage
    usage, waste = [], []
    for r in ctx.reagents:
        batch = next(x for x in ctx.reagent_batches if x["reagent_id"] == r["id"])
        for k in range(0, 365, 2):
            d = TODAY - timedelta(days=k)
            usage.append(dict(reagent_id=r["id"], batch_id=batch["id"], analyzer_name=r["analyzer_mapping"], test_name=pick([m for m in [t[0] for t in D.LAB_TESTS if t[3].lower().startswith(r["category"][:5])]] or ["Panel"]),
                              quantity_used=money(pick([0.5, 1, 1, 2])), reagent_cost=money(r["_price"] / 100), used_at=at(d, 0), note=None, created_by=ctx.super_id, updated_by=ctx.super_id))
        if chance(0.6):
            waste.append(dict(reagent_id=r["id"], batch_id=batch["id"], wasted_quantity=money(pick([0.5, 1, 2])), reason=pick(["Expired after opening", "Spillage", "QC failure", "Calibration"]),
                              status="recorded", recorded_at=at(TODAY - timedelta(days=rng.randint(1, 200)), 0), note=None, created_by=ctx.super_id, updated_by=ctx.super_id))
    db.insert("reagent_usage", usage)
    db.insert("reagent_wastage", waste)

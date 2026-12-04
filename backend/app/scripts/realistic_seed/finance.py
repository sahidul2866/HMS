"""Accounting: chart of accounts, balanced daily/monthly journals, expenses, suppliers, bank, claims, cash control."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from datetime import date, timedelta

from . import bd_data as D
from .core import NOW, START, TODAY, Inserter, at, chance, money, pick, rng, serial, uid
from .helpers import docno

ACCOUNTS = [
    # code, name, category, normal, module_key, group, opening
    ("1001", "Cash in Hand", "assets", "debit", "cash", "Current Assets", 350000), ("1002", "Bank - Dutch-Bangla Bank PLC", "assets", "debit", "bank", "Current Assets", 4500000),
    ("1003", "Bank - BRAC Bank PLC", "assets", "debit", "bank", "Current Assets", 1800000), ("1004", "Mobile Wallet (bKash/Nagad Merchant)", "assets", "debit", "bank", "Current Assets", 0),
    ("1100", "Patient Receivable", "assets", "debit", "billing", "Current Assets", 0), ("1110", "Insurance Receivable", "assets", "debit", "insurance", "Current Assets", 0),
    ("1120", "Corporate Receivable", "assets", "debit", "corporate", "Current Assets", 0), ("1150", "Staff Meal Receivable", "assets", "debit", "catering", "Current Assets", 0),
    ("1300", "Inventory / Supplies", "assets", "debit", "inventory", "Current Assets", 2200000), ("1500", "Medical Equipment & Fixed Assets", "assets", "debit", "assets", "Fixed Assets", 0),
    ("1510", "Accumulated Depreciation", "assets", "credit", "assets", "Fixed Assets", 0),
    ("2100", "Supplier Payable", "liabilities", "credit", "supplier", "Current Liabilities", 0), ("2200", "Payroll Payable", "liabilities", "credit", "payroll", "Current Liabilities", 0),
    ("2300", "Payroll Deductions Clearing", "liabilities", "credit", "payroll", "Current Liabilities", 0), ("2400", "Goods Received Clearing", "liabilities", "credit", "inventory", "Current Liabilities", 0),
    ("2450", "Vehicle Expense Payable", "liabilities", "credit", "transport", "Current Liabilities", 0), ("2500", "Patient Advance", "liabilities", "credit", "ipd", "Current Liabilities", 0),
    ("3000", "Owner's Capital", "equity", "credit", "equity", "Equity", 8850000), ("3100", "Retained Earnings", "equity", "credit", "equity", "Equity", 0),
    ("4000", "OPD Revenue", "revenue", "credit", "opd", "Operating Revenue", 0), ("4010", "IPD Revenue", "revenue", "credit", "ipd", "Operating Revenue", 0),
    ("4020", "Emergency Revenue", "revenue", "credit", "er", "Operating Revenue", 0), ("4040", "Laboratory Revenue", "revenue", "credit", "lab", "Operating Revenue", 0),
    ("4050", "Radiology & Imaging Revenue", "revenue", "credit", "radiology", "Operating Revenue", 0), ("4060", "OT Revenue", "revenue", "credit", "ot", "Operating Revenue", 0),
    ("4200", "Pharmacy Sales", "revenue", "credit", "pharmacy", "Operating Revenue", 0), ("4300", "Catering Revenue", "revenue", "credit", "catering", "Operating Revenue", 0),
    ("4400", "Transport Revenue", "revenue", "credit", "transport", "Operating Revenue", 0), ("4100", "Refunds and Adjustments", "expenses", "debit", "billing", "Operating Expenses", 0),
    ("5010", "Cost of Medicines Sold", "expenses", "debit", "pharmacy", "Cost of Services", 0), ("5020", "Reagent & Lab Consumables", "expenses", "debit", "lab", "Cost of Services", 0),
    ("5030", "Utility Expense", "expenses", "debit", "admin", "Operating Expenses", 0), ("5040", "Repair & Maintenance", "expenses", "debit", "admin", "Operating Expenses", 0),
    ("5100", "Salary Expense", "expenses", "debit", "hr", "Operating Expenses", 0), ("5180", "General & Administrative Expense", "expenses", "debit", "admin", "Operating Expenses", 0),
    ("5200", "Kitchen Consumption", "expenses", "debit", "catering", "Operating Expenses", 0), ("5300", "Vehicle Fuel Expense", "expenses", "debit", "transport", "Operating Expenses", 0),
    ("5310", "Vehicle Maintenance Expense", "expenses", "debit", "transport", "Operating Expenses", 0), ("5400", "Depreciation Expense", "expenses", "debit", "assets", "Operating Expenses", 0),
    ("5500", "Doctor Share Expense", "expenses", "debit", "opd", "Cost of Services", 0),
]
REVENUE_ACCOUNT = {"opd": "4000", "billing": "4040", "ipd": "4010", "er": "4020"}


class Ledger:
    def __init__(self, ctx, accounts):
        self.ctx, self.acc = ctx, accounts
        self.entries, self.lines, self.keys = [], [], []
        self.balance = defaultdict(float)

    def post(self, day: date, source: str, ref: str, narration: str, lines: list[tuple[str, float, float]], status: str = "posted", actor=None) -> dict | None:
        lines = [(c, round(d, 2), round(cr, 2)) for c, d, cr in lines if round(d, 2) > 0 or round(cr, 2) > 0]
        td, tc = round(sum(l[1] for l in lines), 2), round(sum(l[2] for l in lines), 2)
        if not lines or td <= 0:
            return None
        if abs(td - tc) > 0.001:
            raise ValueError(f"unbalanced {ref}: {td} != {tc}")
        when = at(day, 23, 30) if day < TODAY else NOW
        posted = status == "posted"
        eid = uid()
        e = dict(id=eid, branch_id=self.ctx.branch_id, journal_number=f"JE-{day:%Y%m%d}-{serial('je'):06d}", journal_date=day, source_module=source, source_reference=ref,
                 narration=narration, status=status, total_debit=money(td), total_credit=money(tc), posted_at=when if posted else None, posting_applied_at=when if posted else None,
                 approved_by_user_id=(actor or self.ctx.accountant)["id"] if posted else None, voucher_type="journal", created_by=(actor or self.ctx.accountant)["id"], _ts=when)
        self.entries.append(e)
        for code, d, cr in lines:
            a = self.acc[code]
            self.lines.append(dict(journal_entry_id=eid, account_id=a["id"], account_code=code, account_name=a["name"], debit_amount=money(d), credit_amount=money(cr), _ts=when))
            if posted:
                self.balance[code] += (d - cr) if a["normal_balance"] == "debit" else (cr - d)
        if posted:
            self.keys.append(dict(branch_id=self.ctx.branch_id, source_module=source, source_reference=ref, journal_id=eid,
                                  fingerprint=hashlib.sha256(f"{ref}:{td}".encode()).hexdigest(), _ts=when))
        return e


def build(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    ctx.accountant = ctx.by_role["ACCOUNTANT"][0]
    groups = {}
    for name, cat in [("Current Assets", "assets"), ("Fixed Assets", "assets"), ("Current Liabilities", "liabilities"), ("Equity", "equity"),
                      ("Operating Revenue", "revenue"), ("Cost of Services", "expenses"), ("Operating Expenses", "expenses")]:
        groups[name] = dict(branch_id=b, name=name, category=cat, description=None)
    db.insert("account_groups", list(groups.values()))
    accs = {}
    for code, name, cat, normal, mod, grp, opening in ACCOUNTS:
        accs[code] = dict(branch_id=b, group_id=groups[grp]["id"], account_code=code, name=name, category=cat, normal_balance=normal, module_key=mod, opening_balance=money(opening),
                          current_balance=money(opening), reporting_group=grp, is_control=code in ("1100", "2100", "2200"), _ts=at(START - timedelta(days=1), 9))
    db.insert("accounts", list(accs.values()))
    L = Ledger(ctx, accs)
    opening = START - timedelta(days=1)
    L.post(opening, "opening", "opening-balance", "Opening balances carried forward", [(c, float(a["opening_balance"]), 0) for c, a in accs.items() if a["normal_balance"] == "debit" and float(a["opening_balance"])] +
           [(c, 0, float(a["opening_balance"])) for c, a in accs.items() if a["normal_balance"] == "credit" and float(a["opening_balance"])])

    pm = [("Cash", "cash", "1001", False), ("bKash Merchant", "mobile_banking", "1004", True), ("Nagad Merchant", "mobile_banking", "1004", True), ("Rocket", "mobile_banking", "1004", True),
          ("Card (POS - DBBL)", "card", "1002", True), ("Bank Transfer", "bank", "1003", True), ("Cheque", "cheque", "1003", True), ("Insurance", "insurance", "1110", True), ("Corporate Credit", "corporate", "1120", True)]
    db.insert("payment_methods", [dict(branch_id=b, name=n, method_type=t, settlement_account_id=accs[c]["id"], requires_reference=r) for n, t, c, r in pm])
    banks = [dict(branch_id=b, account_name="Dhaka Central Hospital - Collection", bank_name="Dutch-Bangla Bank PLC", account_number="1071100045821", current_balance=money(0)),
             dict(branch_id=b, account_name="Dhaka Central Hospital - Payroll", bank_name="BRAC Bank PLC", account_number="1501203398450001", current_balance=money(0)),
             dict(branch_id=b, account_name="Dhaka Central Hospital - Vendor Payments", bank_name="City Bank PLC", account_number="1781330056712", current_balance=money(0))]
    db.insert("bank_accounts", banks)

    # --- daily revenue / collection / pharmacy journals
    inv_by_day = defaultdict(lambda: defaultdict(float))
    for inv in ctx.invoices:
        day = inv["created_at"].date()
        inv_by_day[day][REVENUE_ACCOUNT.get(inv["source_module"], "4000")] += float(inv["total_amount"])
    pay_by_day = defaultdict(lambda: defaultdict(float))
    for p in ctx.payments:
        code = "1001" if p["payment_method"] == "cash" else "1004" if p["payment_method"] == "mobile_banking" else "1002" if p["payment_method"] == "card" else "1003"
        pay_by_day[p["received_at"].date()][code] += float(p["amount"])
    pharm_by_day = defaultdict(float)
    cogs_by_day = defaultdict(float)
    for s in ctx.pharmacy_sales:
        pharm_by_day[s["sale_date"]] += float(s["net_payable"])
        cogs_by_day[s["sale_date"]] += float(s["subtotal"]) * 0.8
    day = START
    while day <= TODAY:
        rev = inv_by_day.get(day)
        if rev:
            total = sum(rev.values())
            L.post(day, "billing_invoice", f"{day}:invoices", f"Patient invoices posted on {day:%d %b %Y}", [("1100", total, 0)] + [(c, 0, v) for c, v in rev.items()])
        col = pay_by_day.get(day)
        if col:
            total = sum(col.values())
            L.post(day, "billing_payment", f"{day}:collections", f"Patient collections on {day:%d %b %Y}", [(c, v, 0) for c, v in col.items()] + [("1100", 0, total)])
        if pharm_by_day.get(day):
            v = pharm_by_day[day]
            L.post(day, "pharmacy_sale", f"{day}:pharmacy", f"Pharmacy counter sales on {day:%d %b %Y}", [("1001", v, 0), ("4200", 0, v), ("5010", cogs_by_day[day], 0), ("1300", 0, cogs_by_day[day])])
        day += timedelta(days=1)

    # --- monthly: expenses, suppliers, payroll (from ctx.payroll_months), depreciation
    cats = {}
    for cname, acct, budget in [("Utilities", "5030", 650000), ("Repair & Maintenance", "5040", 150000), ("Medical Gas & Fuel", "5180", 300000),
                                ("Outsourced Services", "5180", 400000), ("Printing & Stationery", "5180", 40000), ("Laundry & Waste", "5180", 90000), ("Salary", "5100", 9500000)]:
        cats[cname] = dict(branch_id=b, name=cname, account_id=accs[acct]["id"], monthly_budget=money(budget))
    db.insert("expense_categories", list(cats.values()))
    cat_for = {"Electricity": "Utilities", "Water": "Utilities", "Gas": "Utilities", "Internet": "Utilities", "Medical Oxygen": "Medical Gas & Fuel",
               "Generator Fuel": "Medical Gas & Fuel", "Maintenance": "Repair & Maintenance", "Lift Maintenance": "Repair & Maintenance",
               "Cleaning Service": "Outsourced Services", "Security Service": "Outsourced Services", "Printing": "Printing & Stationery",
               "Laundry": "Laundry & Waste", "Waste Management": "Laundry & Waste"}
    expenses = []
    months = sorted({d.strftime("%Y-%m") for d in (START + timedelta(days=i) for i in range((TODAY - START).days + 1))})
    for m in months:
        y, mo = map(int, m.split("-"))
        for kind, vendor, acct, (lo, hi) in D.EXPENSE_VENDORS:
            eday = date(y, mo, min(28, rng.randint(5, 15)))
            if eday > TODAY or eday < START:
                continue
            amt = rng.randint(lo, hi) if hi > lo else lo
            status = "approved" if eday < TODAY - timedelta(days=5) else pick(["pending", "approved"])
            method = "bank" if amt > 30000 else "cash"
            expenses.append(dict(branch_id=b, category_id=cats[cat_for[kind]]["id"], expense_number=docno("EXP", at(eday, 12)), expense_date=eday, vendor_name=vendor,
                                 department_name="Administration", amount=money(amt), payment_method=method, recurring=True, status=status,
                                 description=f"{vendor} - {kind.lower()} bill for {eday:%B %Y}", approved_by_user_id=ctx.accountant["id"] if status == "approved" else None,
                                 expense_account_code=str(acct), cost_center="Hospital", _ts=at(eday, 12)))
            if status == "approved":
                L.post(eday, "expense", expenses[-1]["expense_number"], expenses[-1]["description"], [(str(acct), amt, 0), ("1001" if method == "cash" else "1002", 0, amt)])
        for _ in range(rng.randint(15, 30)):  # petty expenses
            eday = date(y, mo, rng.randint(1, 28))
            if eday > TODAY or eday < START:
                continue
            amt = rng.choice([450, 800, 1200, 1500, 2500, 3200, 4800, 6500])
            desc = pick(["Tea & refreshments for staff meeting", "Courier charge (Sundarban)", "Photocopy & binding", "Electrical spare parts", "Plumbing repair",
                         "Rickshaw/CNG conveyance", "Drinking water jars", "Pest control", "Flower & decoration (Victory Day)", "Bulb & tube light"])
            expenses.append(dict(branch_id=b, category_id=cats["Printing & Stationery" if "Photocopy" in desc else "Repair & Maintenance" if "repair" in desc.lower() or "spare" in desc else "Outsourced Services"]["id"],
                                 expense_number=docno("EXP", at(eday, 15)), expense_date=eday, vendor_name="Petty cash", department_name=pick(["Administration", "Nursing", "Laboratory", "Front Desk"]),
                                 amount=money(amt), payment_method="cash", recurring=False, status="approved", description=desc, approved_by_user_id=ctx.accountant["id"],
                                 expense_account_code="5180", cost_center="Petty cash", _ts=at(eday, 15)))
            L.post(eday, "expense", expenses[-1]["expense_number"], desc, [("5180", amt, 0), ("1001", 0, amt)])
    db.insert("expenses", expenses)

    # supplier invoices from pharmacy purchases + inventory receivings (aggregated monthly per supplier)
    sup_by_name = {s["name"]: s for s in ctx.suppliers}
    agg = defaultdict(float)
    for p in ctx.pharmacy_purchases:
        agg[(p["supplier_name"], p["purchase_date"].strftime("%Y-%m"), "medicine")] += float(p["total_amount"])
    for r in getattr(ctx, "receivings", []):
        sup = next((s for s in ctx.suppliers if s["id"] == r["supplier_id"]), ctx.suppliers[0])
        agg[(sup["name"], r["received_date"].strftime("%Y-%m"), "consumable" if "Lab" not in sup["name"] else "reagent")] += float(r["total_cost"])
    sinv, spay = [], []
    for (name, m, cat), amt in sorted(agg.items(), key=lambda x: x[0][1]):
        y, mo = map(int, m.split("-"))
        iday = max(START, min(TODAY, date(y, mo, 3)))
        due = iday + timedelta(days=30)
        paid = amt if due < TODAY else (round(amt * 0.5, 2) if chance(0.5) else 0)
        sid = uid()
        sinv.append(dict(id=sid, branch_id=b, supplier_id=sup_by_name[name]["id"], supplier_name=name, invoice_number=docno("SUP", at(iday, 11)), invoice_date=iday, due_date=due,
                         category=cat, gross_amount=money(amt), paid_amount=money(paid), due_amount=money(amt - paid), status="paid" if paid >= amt else ("partial" if paid else "unpaid"),
                         note=f"{cat.title()} supplies for {iday:%B %Y}", purchase_account_code="1300", _ts=at(iday, 11)))
        L.post(iday, "supplier_invoice", sinv[-1]["invoice_number"], f"Supplier bill - {name}", [("1300", amt, 0), ("2100", 0, amt)])
        if paid:
            pday = min(TODAY, due - timedelta(days=rng.randint(0, 10)))
            spay.append(dict(branch_id=b, supplier_invoice_id=sid, payment_number=docno("SPAY", at(pday, 14)), amount=money(paid), payment_method=pick(["bank", "bank", "cheque"]),
                             paid_at=at(pday, 14), status="approved", approved_by_user_id=ctx.accountant["id"], _ts=at(pday, 14)))
            L.post(pday, "supplier_payment", spay[-1]["payment_number"], f"Payment to {name}", [("2100", paid, 0), ("1002", 0, paid)])
    db.insert("supplier_invoices", sinv)
    db.insert("supplier_payments", spay)

    # payroll journals + payroll_accounting
    pa = []
    for run in getattr(ctx, "payroll_runs", []):
        m = run["payroll_month"]
        y, mo = map(int, m.split("-"))
        accr = min(TODAY, (date(y, mo, 28)))
        gross, ded, net = float(run["total_gross_salary"]), float(run["total_deductions"]), float(run["total_net_salary"])
        L.post(accr, "payroll", f"{m}-{run['id']}", f"Salary accrual for {accr:%B %Y}", [("5100", gross, 0), ("2200", 0, net), ("2300", 0, ded)])
        paid = 0.0
        if run["status"] == "finalized":
            pday = min(TODAY, accr + timedelta(days=9))
            L.post(pday, "payroll", f"{m}-{run['id']}:paid", f"Salary disbursement for {accr:%B %Y}", [("2200", net, 0), ("1003", 0, net)])
            paid = net
        pa.append(dict(branch_id=b, payroll_run_id=run["id"], payroll_month=m, gross_salary=money(gross), allowances=money(0), deductions=money(ded), net_salary_payable=money(net),
                       paid_amount=money(paid), status="paid" if paid else "payable", _ts=at(accr, 18)))
    db.insert("payroll_accounting", pa)

    # fixed assets
    assets = []
    for code, name, cat, cost, life, dept in [("FA-001", "Philips Ingenia 1.5T MRI", "Imaging Equipment", 65000000, 120, "Radiology"), ("FA-002", "Siemens Somatom 32-slice CT", "Imaging Equipment", 38000000, 120, "Radiology"),
                                              ("FA-003", "GE Logiq P9 Ultrasound", "Imaging Equipment", 4200000, 84, "Radiology"), ("FA-004", "Carestream Digital X-Ray", "Imaging Equipment", 6500000, 96, "Radiology"),
                                              ("FA-005", "Sysmex XN-550 Haematology Analyzer", "Lab Equipment", 3800000, 84, "Laboratory"), ("FA-006", "Beckman AU480 Chemistry Analyzer", "Lab Equipment", 7500000, 96, "Laboratory"),
                                              ("FA-007", "Roche Cobas e411 Immunoassay", "Lab Equipment", 5200000, 96, "Laboratory"), ("FA-008", "Drager Fabius Anaesthesia Workstation", "OT Equipment", 2800000, 96, "Operation Theatre"),
                                              ("FA-009", "Karl Storz Laparoscopy Tower", "OT Equipment", 6900000, 96, "Operation Theatre"), ("FA-010", "Mindray ICU Ventilator (x6)", "ICU Equipment", 9000000, 84, "ICU"),
                                              ("FA-011", "Patient Monitors (x24)", "ICU Equipment", 3600000, 60, "ICU"), ("FA-012", "Toyota HiAce Ambulance (x2)", "Vehicles", 9600000, 96, "Transport"),
                                              ("FA-013", "Diesel Generator 500 kVA", "Plant & Machinery", 7200000, 180, "Administration"), ("FA-014", "Hospital Beds (electric, x60)", "Furniture", 5400000, 120, "Nursing"),
                                              ("FA-015", "HMS Server & Networking", "IT Equipment", 1800000, 48, "Administration")]:
        acq = START + timedelta(days=rng.randint(0, 200))
        je = L.post(acq, "fixed_asset", code, f"Acquisition of {name}", [("1500", cost, 0), ("1002", 0, cost)])
        months_used = max(0, (TODAY.year - acq.year) * 12 + TODAY.month - acq.month)
        dep = round((cost * 0.95 / life) * months_used, 2)
        assets.append(dict(branch_id=b, asset_code=code, name=name, category=cat, department=dept, cost=money(cost), residual_value=money(cost * 0.05), useful_life_months=life,
                           acquisition_date=acq, depreciation_start=acq + timedelta(days=30), depreciation_method="straight_line", accumulated_depreciation=money(dep),
                           last_depreciation_month=(TODAY.replace(day=1) - timedelta(days=1)).strftime("%Y-%m"), acquisition_journal_id=je["id"], status="active", _ts=at(acq, 12)))
        if dep:
            L.post(min(TODAY, TODAY.replace(day=1) - timedelta(days=1)), "depreciation", f"{code}:dep", f"Accumulated depreciation - {name}", [("5400", dep, 0), ("1510", 0, dep)])

    # draft/submitted vouchers for the approval workflow
    for k in range(8):
        dday = TODAY - timedelta(days=rng.randint(0, 6))
        amt = rng.choice([12500, 18000, 45000, 7800])
        L.post(dday, "manual", f"MV-{k + 1}", pick(["Advance to staff for camp", "Generator servicing advance", "Doctor honorarium adjustment", "Prepaid insurance premium"]),
               [("5180", amt, 0), ("1001", 0, amt)], status=pick(["draft", "submitted", "approved"]))

    # write-off adjustments
    adjustments = []
    small_due = [i for i in ctx.invoices if float(i["due_amount"]) > 0 and i["created_at"].date() < TODAY - timedelta(days=60)][:40]
    for inv in small_due:
        amt = float(inv["due_amount"])
        je = L.post(inv["created_at"].date() + timedelta(days=60), "billing_adjustment", f"{inv['invoice_number']}:writeoff", f"Bad debt write-off {inv['invoice_number']}", [("4100", amt, 0), ("1100", 0, amt)])
        adjustments.append(dict(branch_id=b, invoice_id=inv["id"], kind="write_off", amount=money(amt), request_key=f"wo-{inv['id']}", fingerprint=hashlib.sha1(str(inv["id"]).encode()).hexdigest(),
                                reason="Patient untraceable after 60 days; approved by management", journal_id=je["id"], _ts=je["_ts"]))

    db.insert("journal_entries", L.entries)
    db.insert("journal_entry_lines", L.lines)
    db.insert("accounting_posting_keys", L.keys)
    db.insert("fixed_assets", assets)
    db.insert("accounting_payment_adjustments", adjustments)
    db.update("update accounts set current_balance=:v where id=:i", [dict(v=money(float(a["opening_balance"]) * 0 + L.balance.get(c, 0)), i=a["id"]) for c, a in accs.items()])
    bank_bal = {"1002": banks[0], "1003": banks[1]}
    db.update("update bank_accounts set current_balance=:v where id=:i", [dict(v=money(L.balance.get(c, 0)), i=b_["id"]) for c, b_ in bank_bal.items()] + [dict(v=money(2350000), i=banks[2]["id"])])

    periods = []
    for m in months:
        y, mo = map(int, m.split("-"))
        start = date(y, mo, 1)
        end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        periods.append(dict(branch_id=b, name=start.strftime("%B %Y"), start_date=start, end_date=end, status="closed" if end < TODAY - timedelta(days=60) else "open", _ts=at(start, 9)))
    db.insert("financial_periods", periods)
    db.insert("accounting_policies", [dict(branch_id=b, version=1, effective_from=START, approved_by=ctx.super_id, settings={
        "revenue_recognition": "on_invoice", "cash_account": "1001", "receivable_account": "1100", "pharmacy_sales_account": "4200", "inventory_account": "1300",
        "rounding": 0.01, "period_lock_days": 60, "currency": "BDT"})])
    ctx.ledger = L
    _billing_controls(db, ctx, banks)


def _billing_controls(db: Inserter, ctx, banks) -> None:
    b = ctx.branch_id
    billing = ctx.by_role["BILLING_STAFF"]
    acct = ctx.accountant
    # refunds (patient)
    brefunds, refunds = [], []
    cand = [p for p in ctx.payments if float(p["amount"]) >= 400 and p["received_at"].date() < TODAY]
    inv_by_id = {i["id"]: i for i in ctx.invoices}
    for p in rng.sample(cand, 320):
        amt = round(float(p["amount"]) * pick([0.25, 0.5, 1.0]), -1)
        when = p["received_at"] + timedelta(hours=rng.randint(1, 48))
        if when > NOW:
            continue
        reason = pick(["Test not performed - sample rejected", "Duplicate payment", "Doctor unavailable", "Patient left before service", "Overcharged item corrected"])
        brefunds.append(dict(id=uid(), invoice_id=p["invoice_id"], payment_id=p["id"], patient_id=p["patient_id"], branch_id=b, refund_number=docno("REF", when), amount=money(amt),
                             reason=reason, refunded_at=when, refunded_by_user_id=pick(billing)["id"], refund_type="payment_refund", payment_method=p["payment_method"] if p["payment_method"] in ("cash", "card", "mobile_banking") else "cash", _ts=when))
        inv = inv_by_id[p["invoice_id"]]
        inv["refunded_amount"] = money(float(inv["refunded_amount"]) + amt)
    for r in brefunds[:150]:
        refunds.append(dict(branch_id=b, invoice_id=r["invoice_id"], patient_id=r["patient_id"], refund_number=r["refund_number"].replace("REF", "RFA"), refund_type=pick(["overpayment", "service_cancelled", "duplicate"]),
                            amount=r["amount"], payment_method=r["payment_method"], reason=r["reason"], status=pick(["approved", "processed", "processed", "pending"]),
                            approved_by_user_id=acct["id"], processed_by_user_id=pick(billing)["id"], _ts=r["_ts"]))
    db.insert("billing_refunds", brefunds)
    db.insert("refunds", refunds)
    db.update("update billing_invoices set refunded_amount=:r where id=:i", [dict(r=inv_by_id[r["invoice_id"]]["refunded_amount"], i=r["invoice_id"]) for r in brefunds])

    # discounts (from invoices that have a discount)
    disc = [dict(branch_id=b, invoice_id=i["id"], patient_id=i["patient_id"], discount_type="percentage", discount_category=pick(["senior_citizen", "staff_family", "poor_patient", "freedom_fighter", "doctor_reference"]),
                 requested_amount=i["discount_amount"], approved_amount=i["discount_amount"], percentage=i["discount_percentage"], reason=i.get("discount_reason") or "Approved discount",
                 status="approved", approved_by_user_id=acct["id"], _ts=i["created_at"]) for i in ctx.invoices if float(i["discount_amount"]) > 0][:1500]
    db.insert("discounts", disc)

    # cash handovers (last 45 days) with entries
    handovers, entries = [], []
    cash_by = defaultdict(list)
    for p in ctx.payments:
        if p["payment_method"] == "cash" and p["received_at"].date() >= TODAY - timedelta(days=45):
            cash_by[(p["collected_by_user_id"], p["received_at"].date())].append(p)
    for (uid_, day), pays in cash_by.items():
        exp = sum(float(p["amount"]) for p in pays)
        var = 0 if chance(0.9) else -rng.choice([10, 20, 50, 100])
        hid = uid()
        st = "accepted" if day < TODAY else "pending"
        handovers.append(dict(id=hid, branch_id=b, number=f"HO-{day:%Y%m%d}-{serial('ho'):05d}", collector_id=uid_, receiver_id=acct["id"], expected_amount=money(exp),
                              declared_amount=money(exp + var), variance=money(var), status=st, note="End of shift cash handover", accepted_at=at(day, 22) if st == "accepted" else None,
                              acceptance_note="Counted and received" if st == "accepted" else None, _ts=at(day, 21, 30)))
        for p in pays:
            entries.append(dict(handover_id=hid, payment_id=p["id"], amount=p["amount"], _ts=at(day, 21, 30)))
    db.insert("billing_cash_handovers", handovers)
    db.insert("billing_cash_handover_entries", entries)

    # cash closing per day
    closing, opening = [], 50000.0
    cash_day = defaultdict(float)
    for p in ctx.payments:
        if p["payment_method"] == "cash":
            cash_day[p["received_at"].date()] += float(p["amount"])
    ref_day = defaultdict(float)
    for r in brefunds:
        if r["payment_method"] == "cash":
            ref_day[r["refunded_at"].date()] += float(r["amount"])
    day = START
    while day < TODAY:
        col, ref = cash_day.get(day, 0), ref_day.get(day, 0)
        exp_cash = round(rng.uniform(1500, 9000), 0)
        expected = opening + col - ref - exp_cash
        actual = expected + (0 if chance(0.85) else -rng.choice([10, 50, 100, 500]))
        closing.append(dict(branch_id=b, cashier_user_id=pick(billing)["id"], closing_date=day, opening_balance=money(opening), cash_collection=money(col), refunds=money(ref),
                            cash_expenses=money(exp_cash), expected_cash=money(expected), actual_cash=money(actual), difference_amount=money(actual - expected),
                            status="approved" if day < TODAY - timedelta(days=2) else "pending", remarks=None if actual == expected else "Shortage noted, explained by cashier",
                            approved_by_user_id=acct["id"] if day < TODAY - timedelta(days=2) else None, cash_account_code="1001", counter_name="Main Cash Counter",
                            opened_at=at(day, 8), closed_at=at(day, 22), _ts=at(day, 22)))
        opening = 50000.0
        day += timedelta(days=1)
    db.insert("cash_closing", closing)

    # bank deposits + reconciliations
    btx, recon = [], []
    for c in closing:
        dep = float(c["actual_cash"]) - 50000
        if dep > 0:
            btx.append(dict(branch_id=b, bank_account_id=banks[0]["id"], transaction_date=c["closing_date"] + timedelta(days=1), transaction_type="deposit",
                            reference_number=f"DEP{c['closing_date']:%Y%m%d}", amount=money(dep), matched_reference=f"CC-{c['closing_date']}", reconciliation_status="matched" if chance(0.95) else "unmatched",
                            ledger_account_code="1001", statement_key=f"DBBL-{c['closing_date']:%Y%m%d}-{rng.randint(100, 999)}", note="Daily cash deposit", _ts=at(c["closing_date"] + timedelta(days=1), 11)))
    for run in getattr(ctx, "payroll_runs", []):
        if run["status"] == "finalized":
            y, mo = map(int, run["payroll_month"].split("-"))
            btx.append(dict(branch_id=b, bank_account_id=banks[1]["id"], transaction_date=min(TODAY, date(y, mo, 28) + timedelta(days=9)), transaction_type="withdrawal",
                            reference_number=f"SAL-{run['payroll_month']}", amount=run["total_net_salary"], reconciliation_status="matched", ledger_account_code="2200",
                            note=f"Salary transfer {run['payroll_month']}", _ts=at(min(TODAY, date(y, mo, 28) + timedelta(days=9)), 12)))
    db.insert("bank_transactions", btx)
    for bank in banks:
        m = START.replace(day=1)
        while m < TODAY.replace(day=1):
            end = (m + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            sysb = rng.randint(1500000, 6000000)
            diff = 0 if chance(0.8) else rng.choice([-2500, 1200, -800])
            recon.append(dict(branch_id=b, bank_account_id=bank["id"], statement_date=end, system_balance=money(sysb), bank_balance=money(sysb + diff), difference_amount=money(diff),
                              status="reconciled" if diff == 0 else "draft", reconciled_by_user_id=acct["id"], _ts=at(end + timedelta(days=3), 15)))
            m = end + timedelta(days=1)
    db.insert("bank_reconciliations", recon)

    # doctor commissions (monthly from OPD consultation lines)
    doc_rev = defaultdict(float)
    for v in ctx.visits:
        if v["consultation_payment_status"] == "paid":
            doc_rev[(v["consulting_doctor_user_id"], v["visit_date"].strftime("%Y-%m"))] += float(v["consultation_total"])
    docs = {d["id"]: d for d in ctx.doctors}
    comm = []
    for (did, m), gross in doc_rev.items():
        pct = 70
        paid = m < TODAY.strftime("%Y-%m")
        comm.append(dict(branch_id=b, doctor_user_id=did, doctor_name=docs[did]["full_name"], source_module="opd", reference_number=f"DC-{m}-{docs[did]['username'][:20].upper()}",
                         gross_amount=money(gross), commission_percentage=money(pct), commission_amount=money(gross * pct / 100), status="paid" if paid else "payable",
                         paid_at=at(date(int(m[:4]), int(m[5:]), 28) + timedelta(days=10), 12) if paid else None, _ts=at(date(int(m[:4]), int(m[5:]), 28), 18)))
    db.insert("doctor_commissions", comm)

    # insurance claims & corporate bills
    claims = []
    ipd_invs = [i for i in ctx.invoices if i["source_module"] == "ipd"]
    for inv in rng.sample(ipd_invs, min(320, len(ipd_invs))):
        amt = float(inv["total_amount"])
        appr = round(amt * rng.uniform(0.6, 0.95), -1)
        st = pick(["submitted", "approved", "approved", "settled", "settled", "rejected"])
        claims.append(dict(branch_id=b, patient_id=inv["patient_id"], invoice_id=inv["id"], claim_number=docno("INS", inv["created_at"] + timedelta(days=1)), provider_name=pick(D.INSURERS),
                           claim_amount=money(amt), approved_amount=money(0 if st == "rejected" else appr), rejected_amount=money(amt if st == "rejected" else 0),
                           patient_payable_amount=money(amt - appr if st != "rejected" else amt), status=st, submitted_at=inv["created_at"] + timedelta(days=1),
                           due_date=(inv["created_at"] + timedelta(days=45)).date(), paid_amount=money(appr if st == "settled" else 0), _ts=inv["created_at"] + timedelta(days=1)))
    db.insert("insurance_claims", claims)
    corp = []
    m = START.replace(day=1)
    while m <= TODAY.replace(day=1):
        for c in D.CORPORATES:
            gross = rng.randint(80000, 650000)
            d_ = round(gross * 0.1)
            net = gross - d_
            due = (m + timedelta(days=60))
            paid = net if due < TODAY else (round(net * 0.5) if chance(0.4) else 0)
            corp.append(dict(branch_id=b, company_name=c, bill_number=f"CORP-{m:%Y%m}-{c.split()[0].upper()[:6]}", bill_month=m.strftime("%Y-%m"), gross_amount=money(gross), discount_amount=money(d_),
                             net_amount=money(net), paid_amount=money(paid), due_amount=money(net - paid), due_date=due, status="paid" if paid >= net else ("partial" if paid else "pending"), _ts=at(m + timedelta(days=31), 11)))
        m = (m + timedelta(days=32)).replace(day=1)
    db.insert("corporate_bills", corp)

    # billing allocations (doctor share), commands, policies, report snapshots, operational postings
    alloc, cmds, ops = [], [], []
    recent = {i["id"]: i for i in ctx.invoices if i["created_at"].date() >= TODAY - timedelta(days=60)}
    doctor_of_visit = {v["id"]: v["consulting_doctor_user_id"] for v in ctx.visits}
    for inv in recent.values():
        cmds.append(dict(invoice_id=inv["id"], request_key=f"req-{inv['id']}", operation="create_invoice", fingerprint=hashlib.sha256(inv["invoice_number"].encode()).hexdigest(), _ts=inv["created_at"]))
        if inv["source_module"] == "opd" and inv.get("source_opd_visit_id"):
            amt = float(inv["total_amount"]) * 0.7
            alloc.append(dict(branch_id=b, invoice_id=inv["id"], participant_key=f"doctor:{doctor_of_visit.get(inv['source_opd_visit_id'])}", component="doctor_share", amount=money(amt),
                              state="accrued" if inv["created_at"].date() >= TODAY.replace(day=1) else "settled", request_key=f"alloc-{inv['id']}", reason="Consultation fee doctor share (70%)", _ts=inv["created_at"]))
            alloc.append(dict(branch_id=b, invoice_id=inv["id"], participant_key="hospital", component="hospital_share", amount=money(float(inv["total_amount"]) - amt),
                              state="settled", request_key=f"alloc-h-{inv['id']}", reason="Hospital service share (30%)", _ts=inv["created_at"]))
    db.insert("billing_commands", cmds)
    db.insert("billing_allocations", alloc)
    db.insert("billing_policies", [
        dict(branch_id=b, scope="discount", selector="senior_citizen", effective_from=at(START, 0), reason="Board decision: 10% discount for patients aged 65+", rules={"max_percentage": 10, "age_min": 65}),
        dict(branch_id=b, scope="discount", selector="staff_family", effective_from=at(START, 0), reason="HR policy: staff and family discount", rules={"max_percentage": 25, "applies_to": ["laboratory", "radiology"]}),
        dict(branch_id=b, scope="referral", selector="external_doctor", effective_from=at(START, 0), reason="Referral commission on diagnostics", rules={"percentage": 10, "excluded": ["opd"]}),
        dict(branch_id=b, scope="follow_up", selector="opd", effective_from=at(START, 0), reason="Follow-up within validity charged at follow-up fee", rules={"validity_days": 14}),
        dict(branch_id=b, scope="due_limit", selector="ipd", effective_from=at(START + timedelta(days=120), 0), reason="Discharge allowed with max 15% due on management approval", rules={"max_due_percentage": 15})])
    snaps = []
    m = START.replace(day=1)
    while m <= TODAY.replace(day=1):
        invs = [i for i in ctx.invoices if i["created_at"].date().replace(day=1) == m]
        snaps.append(dict(branch_id=b, actor_id=acct["id"], filters={"month": m.strftime("%Y-%m")},
                          statistics={"invoices": len(invs), "gross": round(sum(float(i["total_amount"]) for i in invs), 2), "collected": round(sum(float(i["paid_amount"]) for i in invs), 2),
                                      "due": round(sum(float(i["due_amount"]) for i in invs), 2)}, _ts=at(min(TODAY, (m + timedelta(days=32)).replace(day=1)), 10)))
        m = (m + timedelta(days=32)).replace(day=1)
    db.insert("billing_report_snapshots", snaps)
    keys_by_ref = {k["source_reference"]: k for k in ctx.ledger.keys}
    for inv in list(recent.values())[:3000]:
        k = keys_by_ref.get(f"{inv['created_at'].date()}:invoices")
        ops.append(dict(branch_id=b, source_type="billing_invoice", source_id=inv["id"], event="invoice", amount=inv["total_amount"], invoice_id=inv["id"], journal_id=k["journal_id"] if k else None,
                        details={"policy": "daily_summary_v1"}, _ts=inv["created_at"]))
    db.insert("operational_postings", ops)
    db.insert("accounting_audit_logs", [dict(branch_id=b, actor_user_id=acct["id"], action="journal.post", entity_type="journal_entry", entity_id=str(e["id"]), new_value=e["journal_number"],
                                             ip_address="192.168.10.21", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)", _ts=e["_ts"]) for e in ctx.ledger.entries[-600:]])
    db.insert("accounting_journals", [dict(branch_id=b, journal_number=f"JRN-{s['filters']['month']}", reference=s["filters"]["month"], description=f"Monthly billing summary {s['filters']['month']}",
                                           debit_amount=money(s["statistics"]["gross"]), credit_amount=money(s["statistics"]["gross"]), status="posted", posted_by_user_id=acct["id"], _ts=s["_ts"]) for s in snaps])

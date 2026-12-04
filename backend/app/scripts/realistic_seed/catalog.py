"""Billing catalogue, investigation settings, pharmacy masters, inventory and reagent masters."""
from __future__ import annotations

from uuid import NAMESPACE_DNS, uuid5

from datetime import timedelta

from . import bd_data as D
from .core import START, TODAY, Inserter, at, chance, money, pick, rng
from .helpers import phone


def build(db: Inserter, ctx) -> None:
    b = ctx.branch_id
    types = [("OPD", "OPD Services", "Outpatient"), ("LAB", "Laboratory", "Laboratory"), ("RAD", "Radiology & Imaging", "Radiology"),
             ("IPD", "Indoor Services", "Inpatient"), ("ER", "Emergency", "Emergency"), ("PROC", "Procedures", "Clinical"),
             ("PHAR", "Pharmacy", "Pharmacy"), ("OT", "Operation Theatre", "Operation Theatre"), ("MISC", "Miscellaneous", "Administration")]
    trows = [dict(branch_id=b, code=c, name=n, department=d) for c, n, d in types]
    db.insert("billing_types", trows)
    ctx.btype = {r["code"]: r for r in trows}
    db.insert("billing_settings", [dict(branch_id=b, max_item_discount_percentage=money(15), max_invoice_discount_percentage=money(30),
                                        default_referral_percentage=money(10), max_item_discount_amount=money(2000), max_invoice_discount_amount=money(10000))])

    # Investigation settings (used by OPD orders, pharmacy diagnostics and billing)
    inv = []
    for name, code, area, cat, specimen, price, tat, room, analytes in D.LAB_TESTS:
        ranges = "; ".join(f"{a}: {lo}-{hi} {u}" for a, u, lo, hi in analytes if lo is not None)
        inv.append(dict(branch_id=b, category_name=cat, test_name=name, code=f"LAB-{code}", service_area=area, fee=money(price), specimen_type=specimen,
                        turnaround_time=tat, report_header=f"{name} Report", report_template=", ".join(a for a, *_ in analytes),
                        report_note_template="Please correlate clinically.", requires_report=True, normal_range=ranges or None,
                        unit=analytes[0][1] or None, description=f"{name} ({specimen})", room_number=room, _analytes=analytes))
    for name, code, modality, part, price, tat, room in D.RADIOLOGY_TESTS:
        inv.append(dict(branch_id=b, category_name={"X-ray": "Radiology", "CT": "Radiology", "MRI": "Radiology", "Ultrasound": "Ultrasonography"}.get(modality, "Cardiology"),
                        test_name=name, code=code, service_area="radiology", fee=money(price), specimen_type=None, turnaround_time=tat,
                        report_header=f"{name} Report", report_template="Findings / Impression", report_note_template="Correlate clinically.",
                        requires_report=True, description=f"{modality} of {part}", room_number=room, _modality=modality, _part=part))
    db.insert("pharmacy_investigation_settings", inv)
    ctx.tests = {r["test_name"]: r for r in inv}

    configs = []
    for d in ctx.doctors:
        if not d["_fee"]:
            continue
        for code, label, price, key in (("CONS", "OPD Consultation", d["_fee"], "consult"), ("FOLLOWUP", "OPD Follow-up", float(d["opd_follow_up_fee"]), "followup")):
            configs.append(dict(branch_id=b, source_module="opd", source_entity_id=uuid5(NAMESPACE_DNS, f"opd:{d['id']}:{key}"), service_code=f"OPD-{code}-{d['username'].upper()}",
                                service_name=f"{label} · {d['full_name']}", unit_price=money(price), room_number=d["_room"],
                                doctor_share_percentage=money(pick([60, 70, 70, 80])), billing_instruction="OPD visit consultation fee" if key == "consult" else "OPD follow-up visit fee",
                                billing_type_id=ctx.btype["OPD"]["id"], discount_allowed=True, max_discount_percentage=money(10)))
    for t in inv:
        area = t["service_area"]
        configs.append(dict(branch_id=b, source_module=area, source_entity_id=t["id"], service_code=t["code"], service_name=t["test_name"], unit_price=t["fee"],
                            room_number=t["room_number"], doctor_share_percentage=money(0), billing_instruction=f"{t['category_name']} investigation",
                            billing_type_id=ctx.btype["LAB" if area == "laboratory" else "RAD"]["id"], discount_allowed=True, max_discount_percentage=money(15)))
    from .core import uid
    for code, name, module, price, dept in D.OTHER_SERVICES:
        configs.append(dict(branch_id=b, source_module=module, source_entity_id=uid(), service_code=code, service_name=name, unit_price=money(price),
                            doctor_share_percentage=money(0), billing_instruction=f"{dept} service", discount_allowed=module != "ipd",
                            billing_type_id=ctx.btype["IPD" if module == "ipd" else "ER" if code.startswith("ER") else "PROC" if code.startswith("PROC") else "MISC"]["id"]))
    db.insert("billing_item_configs", configs)
    ctx.services = {c["service_code"]: c for c in configs}

    # Pharmacy masters
    types_ = sorted({m[5] for m in D.MEDICINES})
    trows = [dict(branch_id=b, name=t, description=f"{t} dosage form") for t in types_]
    db.insert("pharmacy_medicine_types", trows)
    tmap = {r["name"]: r["id"] for r in trows}
    gens = sorted({m[1] for m in D.MEDICINES})
    grows = [dict(branch_id=b, name=g, description=None) for g in gens]
    db.insert("pharmacy_generics", grows)
    gmap = {r["name"]: r["id"] for r in grows}
    comps = sorted({m[2] for m in D.MEDICINES})
    crows = [dict(branch_id=b, name=c, contact_person=None, phone=phone(), email=None, address="Dhaka", note="Authorised distributor") for c in comps]
    db.insert("pharmacy_companies", crows)
    cmap = {r["name"]: r["id"] for r in crows}
    meds = []
    for i, (brand, generic, company, strength, form, typ, cost, sale) in enumerate(D.MEDICINES):
        meds.append(dict(branch_id=b, medicine_type_id=tmap[typ], generic_id=gmap[generic], company_id=cmap[company], name=brand, strength=strength,
                         dosage_form=form, sku=f"MED-{i + 1:04d}", barcode=f"8941{rng.randint(10**8, 10**9 - 1)}", purchase_price=money(cost),
                         sale_price=money(sale), stock_quantity=money(0), reorder_level=money(50 if sale > 100 else 300), description=f"{generic} {strength}",
                         search_aliases=[generic.lower(), brand.lower()], _ts=at(START - timedelta(days=30), 11)))
    db.insert("pharmacy_medicines", meds)
    ctx.meds = {m["name"]: m for m in meds}

    # Inventory masters
    cats = sorted({i[2] for i in D.INVENTORY_ITEMS})
    cat_type = {i[2]: i[3] for i in D.INVENTORY_ITEMS}
    crows = [dict(branch_id=b, name=c, description=None, item_type="reagent" if "Lab" in c else cat_type[c]) for c in cats]
    crows.append(dict(branch_id=b, name="Laboratory Reagents", description="Analyzer reagents and kits", item_type="reagent"))
    db.insert("inventory_categories", crows)
    catmap = {r["name"]: r["id"] for r in crows}
    srows = [dict(branch_id=b, name=n, contact_person=c, phone=phone(), email=None, address=a, tax_number=f"BIN-{rng.randint(10**8, 10**9 - 1)}",
                  payment_terms=pick(["Cash", "15 days", "30 days", "45 days"]), rating=money(pick([3.5, 4.0, 4.5, 5.0])), note=None,
                  created_by=ctx.super_id, updated_by=ctx.super_id) for n, c, a in D.SUPPLIERS]
    db.insert("suppliers", srows)
    ctx.suppliers = srows
    store_names = sorted({i[7] for i in D.INVENTORY_ITEMS})
    main = dict(branch_id=b, department_id=ctx.depts["INV"][0], code="CS", name="Central Store", store_type="main_store", location="Basement, Block A",
                allow_sub_store_transfers=True, description="Main receiving and distribution store")
    db.insert("inventory_stores", [main])
    subs = [dict(branch_id=b, department_id=ctx.depts["INV"][0], parent_store_id=main["id"], code=n.split()[0][:3].upper() + "-S",
                 name=n, store_type="sub_store", department_name=n.replace(" Store", ""), location=pick(["Ground floor", "Level 1", "Level 2", "Level 3"]),
                 allow_sub_store_transfers=True, description=f"{n} sub-store") for n in store_names if n != "Central Store"]
    subs.append(dict(branch_id=b, department_id=ctx.depts["INV"][0], parent_store_id=main["id"], code="OPDS", name="OPD Store", store_type="sub_store",
                     department_name="OPD", location="Ground floor", allow_sub_store_transfers=True, description="OPD sub-store"))
    db.insert("inventory_stores", subs)
    ctx.stores = {s["name"]: s for s in [main] + subs}
    items = []
    for code, name, cat, typ, uom, cost, reorder, store in D.INVENTORY_ITEMS:
        sup = pick(srows)
        items.append(dict(branch_id=b, category_id=catmap[cat], supplier_id=sup["id"], item_code=code, barcode=f"BC-{code}", name=name, sub_category=cat,
                          item_type=typ, unit_of_measurement=uom, is_batch_tracked=typ in ("consumable", "implant"), reorder_level=money(reorder),
                          minimum_stock_level=money(reorder), maximum_stock_level=money(reorder * 6), storage_location=store, tax_rate=money(0),
                          description=None, stock_quantity=money(0), stock_value=money(0), created_by=ctx.super_id, updated_by=ctx.super_id,
                          _cost=cost, _store=store, _ts=at(START - timedelta(days=20), 10)))
    db.insert("inventory_items", items)
    ctx.items = items

    reagents = []
    for code, name, cat, analyzer, price in D.REAGENTS:
        reagents.append(dict(branch_id=b, reagent_code=code, name=name, category=cat, analyzer_mapping=analyzer, manufacturer=analyzer.split()[0],
                             supplier_id=pick(srows[1:4])["id"], storage_condition="2-8C", opening_date=TODAY - timedelta(days=rng.randint(5, 40)),
                             opening_balance=money(rng.randint(8, 30)), opened_balance=money(rng.randint(1, 4)), closed_balance=money(rng.randint(6, 25)),
                             stability_days=pick([30, 45, 60]), status="active", created_by=ctx.super_id, updated_by=ctx.super_id, _price=price))
    db.insert("reagents", reagents)
    ctx.reagents = reagents
    batches, maps = [], []
    for r in reagents:
        for k in range(3):
            exp = TODAY + timedelta(days=rng.randint(-20, 300))
            batches.append(dict(reagent_id=r["id"], batch_no=f"{r['reagent_code']}-B{k + 1}", lot_number=f"LOT{rng.randint(10000, 99999)}", expiry_date=exp,
                                manufacturing_date=exp - timedelta(days=540), quantity_received=money(20), quantity_available=money(rng.randint(0, 20)),
                                quantity_opened=money(rng.randint(0, 3)), stability_days=r["stability_days"], status="in_use" if k == 0 else ("expired" if exp < TODAY else "available"),
                                supplier_id=r["supplier_id"], created_by=ctx.super_id, updated_by=ctx.super_id))
        for t in [x for x in D.LAB_TESTS if x[3].lower().startswith(r["category"][:5])][:3]:
            maps.append(dict(reagent_id=r["id"], test_name=t[0], test_id=ctx.tests[t[0]]["id"], analyzer_name=r["analyzer_mapping"],
                             volume_used_per_test=money(pick([0.05, 0.1, 0.2, 1.0])), remark=None))
    db.insert("reagent_batches", batches)
    db.insert("reagent_test_mappings", maps)
    ctx.reagent_batches = batches

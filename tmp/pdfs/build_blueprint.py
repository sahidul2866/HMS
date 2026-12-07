from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(r"H:\GitHub\HMS")
OUT = ROOT / "output" / "pdf"
TMP = ROOT / "tmp" / "pdfs"
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

SOURCE = ROOT / "IHMS_Phased_Standalone_Modular_Blueprint_2026-12-02.pdf"
FINAL = OUT / "IHMS_Standalone_Modular_Blueprint_V2_2026-12-02.pdf"
MD = OUT / "IHMS_Standalone_Modular_Blueprint_V2_2026-12-02.md"
DOCX = OUT / "IHMS_Standalone_Modular_Blueprint_V2_2026-12-02.docx"

FONT = r"C:\Windows\Fonts\NotoSansBengali-Regular.ttf"
FONT_B = r"C:\Windows\Fonts\NotoSansBengali-Bold.ttf"
pdfmetrics.registerFont(TTFont("NotoBengali", FONT))
pdfmetrics.registerFont(TTFont("NotoBengali-Bold", FONT_B))

BLUE = colors.HexColor("#123B5D")
TEAL = colors.HexColor("#087E8B")
ORANGE = colors.HexColor("#F4A261")
PALE = colors.HexColor("#F2F7FA")
INK = colors.HexColor("#203040")
MUTED = colors.HexColor("#5C6B73")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="NotoBengali-Bold", fontSize=24, leading=30, textColor=BLUE, alignment=TA_CENTER, spaceAfter=14))
styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], fontName="NotoBengali", fontSize=11, leading=16, textColor=INK, alignment=TA_CENTER, spaceAfter=8))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="NotoBengali-Bold", fontSize=16, leading=21, textColor=BLUE, spaceBefore=9, spaceAfter=8, keepWithNext=True))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="NotoBengali-Bold", fontSize=11.5, leading=15, textColor=TEAL, spaceBefore=7, spaceAfter=5, keepWithNext=True))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="NotoBengali", fontSize=8.7, leading=12.2, textColor=INK, spaceAfter=5))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontName="NotoBengali", fontSize=7.1, leading=9.4, textColor=INK, spaceAfter=2))
styles.add(ParagraphStyle(name="Tinyx", parent=styles["BodyText"], fontName="NotoBengali", fontSize=6.4, leading=8, textColor=INK, spaceAfter=1))
styles.add(ParagraphStyle(name="Callout", parent=styles["BodyText"], fontName="NotoBengali-Bold", fontSize=9, leading=13, textColor=BLUE, backColor=colors.HexColor("#E8F3F5"), borderColor=TEAL, borderWidth=0.6, borderPadding=7, spaceBefore=5, spaceAfter=8))

def P(text, style="Bodyx"):
    return Paragraph(text.replace("&", "&amp;"), styles[style])

def clean(text):
    return str(text).replace("–", "-").replace("—", "-").replace("→", "->").replace("←", "<-").replace("↔", "<->")

def table(rows, widths, header=True, tiny=False):
    data = []
    for ridx, row in enumerate(rows):
        data.append([P(clean(v), "Tinyx" if tiny else "Smallx") for v in row])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("GRID", (0,0), (-1,-1), 0.25, colors.HexColor("#B8C8D2")),
        ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]
    if header:
        commands += [("BACKGROUND", (0,0), (-1,0), BLUE), ("TEXTCOLOR", (0,0), (-1,0), colors.white)]
    for r in range(1 if header else 0, len(rows)):
        if r % 2 == 0: commands.append(("BACKGROUND", (0,r), (-1,r), PALE))
    t.setStyle(TableStyle(commands))
    return t

def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D3DEE5")); canvas.setLineWidth(0.4)
    canvas.line(0.55*inch, 0.48*inch, 7.95*inch, 0.48*inch)
    canvas.setFont("NotoBengali", 6.6); canvas.setFillColor(MUTED)
    canvas.drawString(0.58*inch, 0.30*inch, "DDT IHMS Standalone V2 | Normative blueprint | Fresh application only")
    canvas.drawRightString(7.92*inch, 0.30*inch, f"পৃষ্ঠা {doc.page}")
    canvas.restoreState()

modules = [
 ("M01","Platform Settings, RBAC & Audit Logs","Org/branch/floor/room, module registry, tariffs, RBAC and immutable audit."),
 ("M02","Authentication & User Management","Identity, MFA, sessions, employee/doctor directory and branch scope."),
 ("M03","Patient Registration & Health Card","UHID, duplicate/family detection, QR health card and RFID wristband."),
 ("M04","Information Desk & Service Rating","Lookup, estimator, visitor pass and satisfaction capture."),
 ("M05","Doctor Appointment Management","Chamber slots, booking channels, leave calendar and expiry."),
 ("M06","Queue Management & Digital Signage","Payment/arrival gates, token orchestration and waiting-room display."),
 ("M07","Vitals, Triage & Nursing Station","Vitals, triage, exceptions and nurse worklist."),
 ("M08","Doctor Consultation & EMR","Encounter notes, diagnosis, orders, follow-up and signed notes."),
 ("M09","e-Prescription & Clinical Orders","Medication orders, QR e-Rx, allergy warnings and order sets."),
 ("M10","OPD & Investigation Billing","Invoices, partial diagnostic payment, discounts and refund workflow."),
 ("M11","Payment Gateway & Reconciliation","Cash/POS/MFS/gateway adapters, idempotency and cashier close."),
 ("M12","Financial Accounting - Double Entry","COA, journals, GL, trial balance, statements and bank reconciliation."),
 ("M13","Owner MIS & Analytics Dashboard","KPI cards, drill-down, cash forecast, ROI and operational insight."),
 ("M14","Integration & API Gateway","REST/FHIR/HL7/DICOM adapters, webhooks, messaging and external labs."),
 ("M15","Sample Collection & Labeling","Specimen queue, barcodes, handover, repeat and collector logs."),
 ("M16","Laboratory Information System (LIS)","Analyzer interface, ranges, QC review and pathologist sign-off."),
 ("M17","Lab Reagent & QC Management","Lot/expiry, consumption, QC charts and release controls."),
 ("M18","Radiology (RIS/PACS) & Report Delivery","DICOM worklist, PACS reference, report review and release gate."),
 ("M19","Pharmacy Management (OPD/IPD)","e-Rx dispensing, FEFO, allergies, discounts, IPD requisitions and COGS."),
 ("M20","Patient Web Portal & Mobile App","Booking, family links, e-Rx, due payment and signed reports."),
 ("M21","Telemedicine Module","Scheduled audio/video, EMR viewer, e-Rx and delivery."),
 ("M22","Casualty & Emergency Management","Fast registration, triage priority, overrides and medico-legal register."),
 ("M23","Dental Unit Management","Odontogram, chair/surgeon schedule, plans and consumables."),
 ("M24","Physiotherapy Unit Management","Packages, attendance, therapist notes and modalities."),
 ("M25","Eye Care / Ophthalmology Unit","Refraction, acuity, IOP, slit-lamp, procedures and optical stock."),
 ("M26","Home Health Care Service","Home booking, route dispatch, barcode handover and visits."),
 ("M27","Free Medical Camp Management","Camp registration, subsidy/free services and impact MIS."),
 ("M28","Marketing & Referral Commission","Referral rules, realization-gated payout and analytics."),
 ("M29","Inpatient (IPD) & Indoor Billing","OPD/ER-to-IPD, daily tariffs, consolidated bill and consultant ledger."),
 ("M30","Admission, Transfer, Discharge & Certs","Atomic bed lock, transfer, discharge summary and certificates."),
 ("M31","Cabin, Bed, ICU, CCU, HDU & NCU","Occupancy board, capabilities, isolation and availability."),
 ("M32","Ward Management Module","Census, ward status board, transfers and rounds."),
 ("M33","Nursing Management System","Nursing dashboard, MAR, care plans, handover and roster."),
 ("M34","Patient Care & Medication Safety","Medication reconciliation, safety checks, escalation and incident log."),
 ("M35","Operating Theater (OT) Management","Scheduling, WHO checklists, notes, sterilization and bill split."),
 ("M36","Blood Bank Management System","Donor/unit inventory, compatibility, issue, transfusion and traceability."),
 ("M37","Dialysis Unit Management","Stations, recurring sessions, vitals, reuse and maintenance."),
 ("M38","Dietary & Patient Catering","Therapeutic diets, meal plans, kitchen production and delivery."),
 ("M39","Canteen / Cafeteria POS","Retail POS, room-service credit, stock and margin MIS."),
 ("M40","Ambulance & Transport Fleet","Vehicle/driver, dispatch, GPS adapter, billing and fuel log."),
 ("M41","Medical Waste Management","Segregation, weight logs, manifests and DGHS/DoE audit."),
 ("M42","Purchase & Supply Chain","Demand, vendors, comparative statements, POs and approvals."),
 ("M43","General Store & Materials Department","MRN/GRN, QC, transfers, kits and stock MIS."),
 ("M44","E-Dispatch & Internal Memo","Notes, file/asset movement and approval timestamps."),
 ("M45","Fixed Assets & Maintenance","Tags, depreciation, calibration, tickets and repairs."),
 ("M46","Human Resources (HR) & Payroll","Employee lifecycle, attendance, roster, leave, payroll and ACR."),
 ("M47","Budget Management System","Cost-center budgets, variance and overspend alerts."),
 ("M48","Digital Archive & R&D Management","Encrypted vault, licenses, agreements and research cohorts."),
 ("M49","Unified Report & Analytics Center","Role-scoped clinical, diagnostic, financial, operational and statutory reports."),
]
phase = {"M01":"Phase 1 - Core Clinic", "M02":"Phase 1 - Core Clinic", "M03":"Phase 1 - Core Clinic", "M04":"Phase 1 - Core Clinic", "M05":"Phase 1 - Core Clinic", "M06":"Phase 1 - Core Clinic", "M07":"Phase 1 - Core Clinic", "M08":"Phase 1 - Core Clinic", "M09":"Phase 1 - Core Clinic", "M10":"Phase 1 - Core Clinic", "M11":"Phase 1 - Core Clinic", "M12":"Phase 1 - Core Clinic", "M13":"Phase 1 - Core Clinic", "M14":"Phase 1 - Core Clinic", "M15":"Phase 1 - Core Clinic", "M16":"Phase 1 - Core Clinic", "M17":"Phase 1 - Core Clinic", "M18":"Phase 1 - Core Clinic"}
for code,_,_ in modules:
    n=int(code[1:])
    if n<=18: phase[code]="Phase 1 - Core Clinic"
    elif n<=28: phase[code]="Phase 2 - Expanded Outpatient"
    elif n<=36: phase[code]="Phase 3 - Core Hospital"
    else: phase[code]="Phase 4 - Enterprise Tertiary"

tiers = [
 ("Tier 1 Core Clinic / Diagnostic Center (Consultancy + Diagnostic Center)", "M01-M18 selectable bundle", "Core: M01-M03, M05-M18. Optional: M04, M13, M14, M17, M18 depending on services. Unavailable by default: inpatient-only M29-M49.", "Registration/UHID, desk, appointments, queue, vitals/triage, consultation EMR-lite, OPD/investigation billing, cash/payment, specimen, LIS, reagent/QC, RIS/PACS, basic accounting and owner reports."),
 ("Tier 2 Expanded Outpatient", "Tier 1 + M19-M28", "Core: M19, M20, M22, M23-M26. Optional: M21, M27, M28. Tier 1 remains selectable.", "Pharmacy, portal, telemedicine, emergency, dental, physiotherapy, eye, home care, camps and referrals."),
 ("Tier 3 Core Hospital", "Tier 2 + M29-M36", "Core: M29-M36. Optional by facility: ICU/CCU/HDU/NCU, OT, blood bank and advanced nursing functions.", "IPD, ADT, beds, wards, nursing, medication safety, OT and blood bank."),
 ("Tier 4 Enterprise Tertiary Hospital", "Tier 3 + M37-M49", "Core enterprise controls are selectable by branch; no customer is forced to activate all modules.", "Dialysis, dietary, POS, ambulance, waste, procurement, stores, dispatch, assets, HR/payroll, budgets, archive, R&D and M49."),
]

def form_spec(code, name):
    common = [
        ("record_id", "lookup", "Required", "System UUID; default new", "Read-only; always visible", "Create/update; immutable audit"),
        ("branch_id", "lookup", "Required", "Assigned branch; tenant-scoped", "Visible to scoped admin; locked after post", "Save/activate; scope audit"),
        ("status", "select", "Required", "Draft/Active/Closed or module lifecycle", "System controlled after first transition", "Transition only; actor/reason audit"),
    ]
    archetypes = {
      "M03":[("patient_name", "text", "Required", "Bangla/English; 2-120 chars", "Registration role editable; search-safe", "Save UHID; duplicate check event"),("mobile", "text", "Required", "+8801XXXXXXXXX mask; unique warning", "Required unless approved exception", "OTP/lookup; access audit"),("identity_evidence", "select", "Optional", "NID/Birth Registration/Passport/Other", "Shown when identity verification enabled", "Consent and evidence audit"),("date_of_birth", "date", "Optional", "YYYY-MM-DD; not future", "Required if age-dependent service", "Save; correction requires reason")],
      "M05":[("patient_uhid", "lookup/barcode", "Required", "Existing UHID only", "Booking staff; patient consent", "Find patient; lookup audit"),("doctor_id", "lookup", "Required", "Active doctor/chamber only", "Branch schedule filter", "Load slots; schedule audit"),("slot_start", "date/time", "Required", "Branch timezone; no overlap", "Available slots only", "Reserve/confirm; expiry event"),("payment_state", "select", "Required", "Unpaid/Partially Paid/Fully Paid/Waived", "System from M10/M11; no direct edit", "Confirm/cancel; transition audit")],
      "M06":[("queue_type", "select", "Required", "Doctor/Sample/Pharmacy/Diagnostic", "Configured per module", "Create token; queue audit"),("arrival_verified", "checkbox", "Required", "False default", "Reception role; requires evidence", "Verify arrival; event"),("token_no", "barcode", "Required", "Branch-day sequence", "Generated; read-only", "Call/serve/no-show; status audit"),("exception_reason", "textarea", "Conditional", "Required for override", "Visible only when gate bypass requested", "Submit for approval; reason audit")],
      "M07":[("bp", "text", "Required", "Systolic/diastolic mmHg; 30-300/20-200", "Nurse editable until sign-off", "Save vitals; abnormal flag"),("pulse", "number", "Required", "bpm; 20-250", "Nurse editable", "Save; audit"),("spo2", "number", "Optional", "%; 50-100", "Shown for triage/clinical context", "Save; escalation event"),("triage_level", "select", "Required", "Routine/Urgent/Emergency", "Nurse; emergency role override", "Complete triage; queue event")],
      "M08":[("chief_complaint", "textarea", "Required", "10-4000 chars", "Doctor editable; lock on sign-off", "Save draft/sign; version audit"),("diagnosis", "lookup/multi-select", "Optional", "ICD-10 or configured terminology", "Doctor only", "Add diagnosis; coding audit"),("clinical_note", "textarea", "Required", "Plain text/structured sections", "Doctor editable until sign-off", "Sign encounter; final version"),("follow_up", "date", "Optional", "Not before encounter date", "Doctor only", "Order follow-up; event")],
      "M09":[("medication", "lookup", "Required", "Formulary/strength/route", "Doctor; pharmacist can clarify, not prescribe", "Add e-Rx; audit"),("dose_frequency", "text/select", "Required", "Configured frequency; unit-aware", "Doctor editable until signed", "Sign/send; QR artifact"),("allergy_check", "toggle", "Required", "Default ON; cannot disable silently", "System calculated; pharmacist review", "Acknowledge/hold; safety audit"),("duration", "number", "Required", "Days; 1-365", "Doctor", "Sign; transition")],
      "M10":[("invoice_items", "multi-select/lookup", "Required", "Tariff master; BDT", "Cashier; price override permission only", "Calculate/post; ledger link"),("discount", "number", "Optional", "BDT or percent; >=0 and <=policy", "Shown after approval threshold", "Request/approve; audit"),("payment_method", "select", "Required", "Cash/Card/bKash/Nagad/Rocket/Gateway", "Configured methods", "Collect; receipt/idempotency"),("refund_reason", "textarea", "Conditional", "Required for refund", "Visible in refund workflow", "Request/approve/pay; audit")],
      "M11":[("provider_reference", "text", "Conditional", "Gateway/MFS reference; 6-80 chars", "Required for non-cash", "Reconcile; webhook audit"),("amount_bdt", "number", "Required", "BDT >=0; 2 decimal", "Cashier", "Capture/reverse; ledger event"),("idempotency_key", "text", "Required", "UUID; unique per tenant", "System generated/read-only", "Retry safely; technical audit"),("shift_id", "lookup", "Required", "Open cashier shift", "Cashier scoped", "Close shift; reconciliation")],
      "M15":[("order_id", "lookup/barcode", "Required", "Open diagnostic order", "Collector; payment gate shown", "Load tests; audit"),("specimen_type", "select", "Required", "Serum/EDTA/Fluoride/Urine/Stool/Other", "Configured by test", "Print label; event"),("collector_id", "lookup", "Required", "Active phlebotomist", "Auto current user with override", "Collect/handover; audit"),("repeat_reason", "select", "Conditional", "Hemolysed/Insufficient/Contaminated/Missing", "Shown for redraw", "Request repeat; event")],
      "M16":[("result_value", "number/text", "Conditional", "Test-specific precision and units", "Technician draft; pathologist review", "Save/submit; version audit"),("reference_range", "text", "Required", "Age/sex/config-based", "System calculated; reviewer can annotate", "QC/review; audit"),("qc_status", "select", "Required", "Pass/Fail/Not Applicable", "Technician; reviewer override with reason", "Release gate"),("signatory", "signature/lookup", "Required", "Authorized pathologist", "Sign-off only", "Approve/release; immutable version")],
      "M18":[("modality", "select", "Required", "X-Ray/CT/MRI/USG/Other", "Configured by branch", "Create order; DICOM event"),("clinical_indication", "textarea", "Required", "10-1000 chars", "Doctor/referral role", "Send worklist; audit"),("report_text", "textarea", "Required", "Structured report sections", "Radiologist until signed", "Sign/release; payment gate"),("image_reference", "lookup", "Optional", "PACS study UID; checksum", "Read-only reference", "Attach/open; access audit")],
      "M19":[("prescription_id", "lookup/barcode", "Required", "Signed e-Rx only", "Pharmacist", "Verify; safety audit"),("lot_id", "lookup/barcode", "Required", "FEFO eligible; not expired", "System suggests; pharmacist confirms", "Dispense; stock/COGS event"),("quantity", "number", "Required", "Positive; <= available", "Pharmacist", "Issue/partial; audit"),("counselling", "checkbox", "Required", "Default false", "Pharmacist", "Complete dispense; event")],
      "M30":[("patient_uhid", "lookup", "Required", "Active patient", "ADT role", "Create admission; audit"),("bed_id", "lookup", "Required", "Available compatible bed", "Atomic reservation", "Reserve/admit; bed event"),("transfer_reason", "textarea", "Conditional", "Required for transfer", "Ward/doctor role", "Transfer; tariff event"),("discharge_date", "date/time", "Conditional", "Not before admission", "Shown when discharge initiated", "Discharge/close; audit")],
      "M33":[("mar_item", "lookup", "Required", "Medication order", "Nurse; pharmacist review", "Record MAR; safety audit"),("admin_time", "date/time", "Required", "Branch timezone", "Nurse; back-entry reason if late", "Administer/hold; audit"),("dose_given", "number/text", "Required", "Order unit and range", "Nurse", "Sign MAR; event"),("hold_reason", "select", "Conditional", "Refused/NPO/Contraindicated/Missing", "Shown when held", "Escalate; incident link")],
      "M35":[("procedure_id", "lookup", "Required", "Scheduled procedure", "OT coordinator", "Open case; audit"),("who_checklist", "checkbox", "Required", "Sign-in/Time-out/Sign-out all true", "Role-specific signers", "Start/close case; safety audit"),("implant_lot", "barcode", "Optional", "Lot/serial required when implant", "OT nurse", "Record implant; traceability"),("surgeon_signature", "signature", "Required", "Authorized surgeon", "Sign-off only", "Complete note; billing event")],
      "M36":[("unit_id", "barcode/lookup", "Required", "Tested available unit", "Blood-bank officer", "Reserve/issue; traceability"),("abo_rh", "select", "Required", "A+/A-/B+/B-/AB+/AB-/O+/O-", "System from unit record", "Compatibility check"),("crossmatch", "select", "Required", "Compatible/Incompatible/Pending", "Lab/blood bank", "Issue only compatible"),("transfusion_observation", "textarea", "Conditional", "Required during/after transfusion", "Nurse/doctor", "Complete/incident; audit")],
      "M42":[("vendor_id", "lookup", "Required", "Approved vendor", "Procurement", "Create PO; audit"),("line_items", "multi-select/lookup", "Required", "Item, quantity, unit price BDT", "Buyer; approval thresholds", "Submit/approve; event"),("comparison", "file/textarea", "Optional", "Quotes/justification", "Required above threshold configurable", "Attach; document audit"),("approval", "signature/lookup", "Required", "Role ladder by amount", "Approver only", "Approve/reject; audit")],
      "M46":[("employee_id", "lookup", "Required", "Employee registry", "HR", "Open payroll record"),("pay_period", "select", "Required", "Month/year; open period", "Payroll role", "Calculate/lock; audit"),("gross_bdt", "number", "Required", "BDT >=0; 2 decimal", "System calculated; override reason", "Approve/post; ledger event"),("attendance_source", "select", "Optional", "Biometric/Manual/Imported", "Manual needs reason", "Validate payroll; audit")],
      "M49":[("report_type", "select", "Required", "Clinical/Diagnostic/Financial/Operational/Statutory/Executive", "Permission-filtered", "Run/export; audit"),("date_range", "date", "Required", "Start <= end; policy max", "User scoped", "Run; freshness shown"),("filters", "multi-select", "Optional", "Branch/department/provider/status", "Scope limited", "Save view; audit"),("export_format", "select", "Required", "PDF/CSV/XLSX/JSON", "Configured formats", "Export; download audit")],
    }
    extra = archetypes.get(code, [])
    if not extra:
        extra = [("name_or_reference", "text/lookup", "Required", "Module-specific identifier; 1-120 chars", "Role-scoped; editable until posted", "Save/search; audit"),("effective_date", "date", "Required", "YYYY-MM-DD; policy bounded", "Visible for dated records", "Activate; transition audit"),("notes_or_reason", "textarea", "Optional", "0-2000 chars; required on override", "Conditional on exception", "Save/approve; audit")]
    return common + extra

def module_rows():
    rows=[]
    for code,name,scope in modules:
        own = f"{name}: canonical records, status history, configuration and worklist" 
        api = f"GET /api/v1/{code.lower()}; commands/{code}/create, /transition; events {code}.created, {code}.status_changed"
        perms = "view, create, update, approve, export; branch and tenant scoped; break-glass only with reason"
        reports = f"{code} operational worklist, throughput, exceptions, audit and M49 export"
        config = "module enabled flag, branch scope, tariff/rule parameters, retention and notification policy"
        accept = "AI-off core workflow completes; unauthorized cross-branch access is denied; every mutation is audited; retry is idempotent"
        rows.append([code, name, scope, own, api, perms, reports, config, accept])
    return rows

def markdown():
    lines=[]
    lines += ["# DDT IHMS Standalone Modular Blueprint V2", "", "**Status:** Normative product and engineering blueprint for a fresh standalone application. **Date:** 2026-12-02. **Language:** English + বাংলা. **Source basis:** the supplied 110-page visual/functional blueprint PDF; source file is preserved unchanged.", "", "## Reading rules", "- **MUST / আবশ্যক:** normative requirement.", "- **ASSUMPTION / অনুমান:** a planning assumption that remains configurable.", "- **TBD / সিদ্ধান্ত বাকি:** requires product, legal, clinical or deployment decision; not an implementation claim.", "- This document describes target behavior only. It does not claim a live integration, deployed service, production database, or implemented feature.", ""]
    lines += ["## 1. Vision and scope / ভিশন ও পরিধি", "A local-first integrated hospital platform for clinics, diagnostics, pharmacies, inpatient wards and enterprise operations. The core system MUST run without mandatory external AI or SaaS subscriptions. AI is optional, replaceable, budget-capped, metered, disableable and never on the critical path. বাংলা: মূল workflow subscription-independent হবে; AI কেবল সহায়ক।", "", "### Design principles", "1. Standalone boundaries, explicit contracts and module registry activation.", "2. Deterministic rules and human authority for clinical, financial, safety and compliance decisions.", "3. Double-entry integrity in BDT, branch/tenant isolation, least privilege and immutable audit.", "4. Local/self-hosted first; cloud adapters are opt-in with residency, spend and disable controls.", "5. Interoperability through replaceable adapters, not vendor lock-in.", ""]
    lines += ["## 2. Actors, tenancy and branch model", "Tenant = legal/customer boundary; organization = operating group; branch = physical care site; department/unit = service boundary; location = room/bed/station. A user may hold roles at tenant, organization, branch or department scope. Every business record carries tenant_id, branch_id where applicable, actor_id, source_channel, created_at, updated_at, and version. Cross-tenant reads are impossible by policy and database enforcement. Cross-branch operations require explicit role grant and reason.", "", "Actors: patient/guardian, receptionist, cashier, nurse, doctor, pathologist, radiologist, pharmacist, technician, ward manager, surgeon/anesthetist, blood-bank officer, store/procurement officer, HR/payroll, accountant, auditor, tenant admin, platform operator, integration service, AI reviewer.", ""]
    lines += ["## 3. Four deployable product tiers and upgrade paths", "The four tiers are deployable product packages for different Bangladesh facility types, not a mandatory buy-all roadmap. A customer may select a subset of modules within a tier; licensing and maintenance are based on activated modules, branches, users, storage and support tier. Core automation remains subscription-independent. Local hosting has infrastructure, power, maintenance and staffing cost; it avoids mandatory per-use AI/SaaS fees. Cloud adapters and AI are opt-in.", "", "| Tier | Bundle | Status model | Facility fit |", "|---|---|---|---|"]
    lines += [f"| {t} | {b} | {s} | {f} |" for t,b,s,f in tiers]
    lines += ["", "Tier upgrade MUST preserve tenant, patient, UHID, encounter, invoice, ledger and document identifiers. New modules activate through registry approval, compatibility checks, expand/backfill/contract migrations, contract tests and a reversible feature flag. No tier forces activation of all 49 modules. Deactivation stops new work while preserving read-only records and audit; posted financial history is never deleted.", "", "## 4. Four-phase rollout", "| Phase | Modules | Release intent |", "|---|---|---|", "| 1 - Core Clinic | M01-M18 | registration, OPD, queues, billing, accounting, LIS/RIS |", "| 2 - Expanded Outpatient | M19-M28 | pharmacy, portal, telemedicine, emergency, specialty, home/camp/referral |", "| 3 - Core Hospital | M29-M36 | IPD, ADT, beds, nursing, medication safety, OT, blood bank |", "| 4 - Enterprise Tertiary | M37-M49 | dialysis, dietary, POS, fleet, waste, supply, assets, HR, budget, archive, reports |", "", "Each phase is independently deployable only after its registry contracts, data migrations, audit controls, AI-off acceptance tests and rollback plan pass.", ""]
    lines += ["## 4. M01-M49 catalog", "| Code | Module | Responsibility | Phase |", "|---|---|---|---|"]
    lines += [f"| {c} | {n} | {s} | {phase[c]} |" for c,n,s in modules]
    lines += ["", "## 5. Standalone boundary and dependency matrix", "A disabled module is not imported into runtime routes, jobs, event consumers, reports or navigation. Shared kernel services are limited to identity, tenant context, module registry, identifiers, audit, policy evaluation, workflow, event envelope, document storage, notification, accounting posting and observability. No module reads another module's tables directly; it uses a versioned API/event contract.", "", "| Consumer | Allowed provider contracts | Hard dependency | Degrade behavior |", "|---|---|---|---|", "| M06 Queue | M03 identity, M05 appointment, M10 payment, M01 policy | payment + arrival rules | manual counter token with audit; no AI required |", "| M08/M09 Clinical | M03 patient, M07 vitals, M01 identity | patient + encounter | paper/manual capture then back-entry; no AI required |", "| M16/M18 Diagnostics | M10 order/payment, M15 specimen, M14 adapters | order and QC/review | manual analyzer/image import; report remains gated |", "| M19 Pharmacy | M09 orders, M03 allergies, M43 stock, M12 COGS | valid prescription/stock | manual dispensing with second check |", "| M29-M36 IPD | M03, M12, M30/M31 bed contract | admission/bed atomicity | supervised manual bed board; no unsafe auto-allocation |", "| M49 Reports | published read models from all enabled modules | report permission | last successful snapshot plus freshness banner |", ""]
    lines += ["## 6. Module registry rules", "Registry fields MUST include module_code, version, enabled, phase, tenant_scope, branch_scope, route_manifest, event_manifest, permission_manifest, report_manifest, config_schema, ai_capabilities, data_classification, migration_version, compatibility_range and owner. Activation is two-person approved, logged, reversible and tested in a staging tenant. AI capabilities are separate feature flags; module enablement MUST NOT imply AI enablement.", ""]
    lines += ["## 7. Per-module contract", "For each module, the normative contract includes: responsibility; owned data; APIs and events; permissions; reports; configuration; and acceptance criteria. The compact contract table is reproduced in the PDF and below.", ""]
    lines += ["| Code | Responsibility / owned data | APIs and events | Permissions / reports / configuration | Acceptance |", "|---|---|---|---|---|"]
    for row in module_rows(): lines.append("| " + " | ".join(x.replace("|","/") for x in row) + " |")
    lines += ["", "## 8. Representative production form specifications", "Every module has at least one production form with field label, control type, required/optional status, values/units, default, validation/masking, conditional visibility, role editability, audit behavior and primary actions. The following compact catalogue is the editable source of truth for the detailed PDF and DOCX tables.", "", "| Module | Representative form | Field examples and rules | Primary actions / transitions |", "|---|---|---|---|"]
    for code,name,scope in modules:
        fs = form_spec(code,name)
        compact = "; ".join(f"{f[0]} [{f[1]}, {f[2]}] - {f[3]}" for f in fs[3:])
        actions = fs[3][5]
        lines.append(f"| {code} {name} | {name} form | {compact} | {actions} |")
    lines += ["", "Form design standards: labels are bilingual where user-facing; required is explicit; units are visible; masks are locale-aware; keyboard order follows workflow; focus/error text is accessible; color is never the only status cue; confirmation is required for destructive or irreversible actions; signatures are role-bound; attachments have type/size/virus rules; every save, edit, approval, export and transition is audited.", "", "## 9. Canonical domain model and identifiers", "Canonical aggregates: Tenant, Organization, Branch, Person, Patient, UHID, User, Role, Encounter, Appointment, QueueToken, Order, Specimen, Result, Report, MedicationOrder, Dispense, Admission, BedStay, Procedure, Consent, Invoice, Receipt, Payment, Refund, Journal, Account, StockItem, Lot, PurchaseOrder, GoodsReceipt, Asset, WorkShift, Employee, Budget, Document, AuditEvent, AIArtifact. IDs are opaque UUIDv7 or equivalent sortable IDs; UHID is non-secret display identifier. External IDs are namespaced by adapter. No NID is used as a primary key. PII/PHI fields are classified and encrypted at rest.", "", "## 10. State machines", "Appointment: Provisional -> Pending Payment -> Confirmed -> Arrived -> Fulfilled; alternate Cancelled/No Show/Expired. Payment: Unpaid -> Partially Paid -> Fully Paid -> Waived -> Refunded. Encounter: Planned -> Waiting -> In Consultation -> Completed -> Closed. Queue token: Not Eligible -> Arrival Pending -> Active Queue -> Called -> Served. Diagnostic order: Ordered -> Collected/Scheduled -> Processing -> QC/Review -> Approved -> Released. Admission: Requested -> Reserved -> Admitted -> Transferred -> Discharged -> Closed. Medication: Ordered -> Verified -> Dispensed -> Administered -> Held/Cancelled. Blood unit: Received -> Tested -> Available -> Reserved -> Issued -> Transfused/Returned/Discarded. Every transition is atomic, authorized, timestamped, reason-coded and auditable.", ""]
    lines += ["## 10. BDT double-entry controls", "Every posted business event creates balanced debit and credit lines in one transaction, with source event, tenant, branch, actor, currency=BDT, exchange rate=1 unless configured, tax/discount reason and reversal link. Period close is immutable; corrections are reversals. Cashier close reconciles counted cash, POS, MFS and gateway settlement. No report may compute revenue by summing operational rows without ledger linkage. Examples: consultation receipt Dr Cash/Bank/MFS Clearing, Cr Consultation Revenue; pharmacy issue Dr COGS, Cr Inventory; approved refund Dr Revenue Reversal/Refund Liability, Cr Cash; supplier receipt Dr Inventory/Expense, Cr Payable/Cash.", ""]
    lines += ["## 11. Security, privacy, RBAC, audit, consent and break-glass", "MUST enforce tenant/branch policy at API and query layers, MFA for privileged roles, short-lived sessions, CSRF protection, parameterized queries, rate limits, secure headers, TLS in transit, AES-256-equivalent encryption at rest for sensitive fields, secrets outside source control, malware-safe uploads and OWASP Top 10 controls. Audit events are append-only, hash-chained or WORM-backed, time-synchronized and include before/after references without leaking secrets. Consent is purpose, scope, subject, grantor, timestamp, expiry and revocation aware. Break-glass access requires emergency reason, minimum necessary scope, time limit, notification and post-event review.", ""]
    lines += ["## 12. Bangladesh assumptions and configurable controls", "Assumptions: BDT is default currency; Bangladesh Standard Time is default; Bangla/English labels are supported; mobile numbers may follow +880 formats; NID/Birth Registration/Mobile are optional identity evidence with consent; DGHS/DoE/City Corporation/VAT/Trade License outputs are configurable and not claimed as live. Tariffs, VAT, withholding, discount, waiver, refund, statutory templates, holidays, SMS providers, MFS gateways and retention periods are tenant-configurable and versioned. TBD: final legal retention periods, exact DGHS submission interfaces, VAT regime mapping, certificate layouts and data residency jurisdiction.", ""]
    lines += ["## 13. Integrations and adapter failure rules", "Adapters are ports with versioned contracts and an outbox/inbox pattern. Each external call has timeout, retry with jitter, idempotency key, circuit breaker, dead-letter queue, replay tool and operator-visible status. A failed payment callback never posts twice; a failed analyzer feed never silently releases a result; a failed DICOM transfer leaves a visible pending state; failed SMS/email does not block clinical or billing completion. Manual import/export is an approved fallback with checksum and audit. No external adapter is mandatory for core workflow completion.", ""]
    lines += ["## 14. AI and automation architecture", "AI is an optional assistive plane, never an authority plane. Safe use cases include registration assistance, queue forecasting, clinical documentation assistance, coding suggestions, lab/radiology quality flags, pharmacy safety alerts, revenue leakage/anomaly detection, inventory demand forecasting, staffing/roster optimization, executive insights and voice/chat assistance. AI MUST NOT autonomously diagnose, prescribe, finalize clinical decisions, release reports, approve refunds/waivers, post final ledger entries, or override safety gates.", "", "Local-first: deterministic rules and manual workflows are complete in AI-off mode. Preferred model path is local/self-hosted open-source inference; cloud provider adapters are opt-in, replaceable, budget-capped, metered, cache-aware and batchable. Tenant-level AI opt-out and a global AI disabled mode remove AI UI actions, stop inference jobs, retain only configured audit metadata, and keep core parity. Every suggestion records model/provider/version, prompt template version, input classification, confidence, explanation/evidence, human disposition and timestamp. PHI/PII is minimized, consented, redacted or tokenized before inference; tenant isolation is mandatory.", "", "AI governance MUST include evaluation datasets by module, representative Bangladesh language and workflow samples, bias/safety monitoring, drift checks, red-team tests, fallback rules, p95 latency and cost budgets, per-tenant quotas, spend alerts, model approval, rollback and deletion/retention policy. Local hosting still incurs infrastructure, power, maintenance and staffing cost; it removes mandatory per-use subscription, not total cost of ownership. TBD: model families, GPU/CPU sizing, residency choice, maximum monthly cloud spend and local support SLA.", ""]
    lines += ["## 15. Measurable NFRs", "Availability target 99.5% monthly per enabled tenant; RPO <= 15 minutes and RTO <= 4 hours for standard tier; p95 authenticated read <= 2s and command <= 3s under agreed load; queue token issuance <= 2s; no duplicate financial post under retry; audit event durability >= 99.99%; accessibility WCAG 2.2 AA target; Bangla/English UI coverage >= 95% of user-facing strings; export reproducibility with report version and data-as-of timestamp. Load, soak, failover and restore evidence is required before release.", ""]
    lines += ["## 16. Retention, backup, DR and observability", "Retention is policy-driven by tenant, record class and law; legal hold suspends deletion. PHI/PII deletion is tombstone/redaction aware and preserves required audit evidence. Encrypted backups are daily full plus frequent incremental, with off-site or alternate-zone copy, restore drills and checksum verification. Observe request latency, queue depth, event lag, adapter status, ledger imbalance, failed transitions, report freshness, storage, backup age, AI spend/latency and security alerts. Alert thresholds are deterministic and acknowledged by an owner.", ""]
    lines += ["## 17. Topology, activation, migrations, versioning and rollback", "Target topology: local/on-prem or private cloud app/API, PostgreSQL/PostGIS where spatial data is used, object storage for documents/images, optional local inference node, optional adapter gateway and separate observability. A tenant may run one or more branches. Migrations are expand -> backfill -> contract, resumable, checksum-verified, tenant-scoped and reversible where feasible. API/event contracts use semantic versioning. Release rollback uses immutable artifacts, feature flags, migration checkpoints, ledger-safe reversal and documented data compatibility; never destructive rollback of posted financial history.", ""]
    lines += ["## 18. Testing, UAT and acceptance gates", "Unit and contract tests cover permissions, state transitions, idempotency, ledger balance, tenant isolation, audit, consent, adapter failures and AI-off parity. Integration tests cover each enabled dependency edge; security tests include authorization bypass, injection, upload abuse, session fixation and secrets scanning. UAT scripts use synthetic patients and BDT examples. Release gates: zero critical security findings, zero unbalanced journals, all core journeys pass with AI disabled, restore drill passes, branch/tenant isolation passes, accessibility smoke passes, report totals reconcile, and rollback rehearsal is evidenced.", ""]
    lines += ["## 19. Reports and analytics", "M49 provides role-scoped clinical, LIS/RIS, pharmacy, IPD, finance, inventory, HR, statutory and executive reports. Each report declares owner, grain, filters, source contracts, freshness SLA, calculation version, permissions, export format and data-as-of time. KPI drill-down must land on auditable detail rows. Predictive/AI insight is visibly labeled as assistive and never replaces the deterministic report total.", ""]
    lines += ["## 20. Roadmap and release gates", "R0 kernel/contracts: identity, tenant, registry, audit, IDs, policy, events. R1 Phase 1: M01-M18 and financial/queue gates. R2 Phase 2: M19-M28 with portal and pharmacy safety. R3 Phase 3: M29-M36 with bed/ADT/nursing/OT/blood controls. R4 Phase 4: M37-M49 and enterprise reporting. R5 hardening: performance, DR, security, interoperability, AI governance and operational readiness. Each release requires signed requirements, threat model, migration plan, UAT evidence, runbook, rollback plan and owner acceptance.", ""]
    lines += ["## 21. TBD register", "| ID | Decision needed | Owner | Exit evidence |", "|---|---|---|---|", "| TBD-01 | Final statutory retention and deletion schedule | Legal/clinical governance | approved policy matrix |", "| TBD-02 | DGHS/DoE/City Corporation/VAT exact interface and templates | Compliance | signed interface pack |", "| TBD-03 | Data residency and backup geography | Tenant executive | residency decision |", "| TBD-04 | Local model families, hardware sizing and support SLA | Architecture/Finance | TCO and capacity test |", "| TBD-05 | Cloud AI provider allow-list, spend cap and quota | Security/Finance | approved adapter policy |", "| TBD-06 | Final tariffs, waivers, refunds, tax and payroll rules | Finance/Operations | versioned rule catalogue |", "| TBD-07 | Clinical terminology licensing and mapping scope | Clinical informatics | terminology decision |", "| TBD-08 | SLA tiers and branch offline operating procedure | Operations | signed runbook |", "", "## Appendix A - Source and non-claim note", "The supplied source PDF is preserved unchanged. This V2 is a fresh-application blueprint, not an audit or comparison of any existing HMS/MediProfit application. It does not claim live integrations or implementation. All normative requirements, assumptions and TBDs are labeled in this document."]
    return "\n".join(lines)

def story():
    s=[]
    s += [Spacer(1, 0.55*inch), P("DDT INTEGRATED HOSPITAL MANAGEMENT SYSTEM", "CoverSub"), P("Standalone Modular Blueprint V2", "CoverTitle"), P("49 Modules | 4 Phases | Local-first | AI-optional | Bilingual English + বাংলা", "CoverSub"), Spacer(1, 0.12*inch), P("Fresh application blueprint for a deployable hospital platform. Core workflows remain complete with AI disabled and without mandatory external SaaS subscriptions.", "Callout")]
    meta=[["Field","Value"],["Document status","Normative product + engineering blueprint"],["Date","2026-12-02"],["Scope","M01-M49 across four phases"],["Source basis","Supplied 110-page visual/functional blueprint PDF; preserved unchanged"],["Implementation claim","None - target behavior only; live integrations not claimed"]]
    s += [table(meta,[1.65*inch,5.65*inch]), Spacer(1,0.18*inch), P("বাংলা সারাংশ: এটি একটি নতুন standalone IHMS-এর নকশা। Core workflow, accounting, queue, safety gate ও reporting AI বা cloud subscription ছাড়াই চলবে। AI কেবল explainable সহায়ক হিসেবে opt-in থাকবে।", "Bodyx"), PageBreak()]
    s += [P("Master outline", "H1x"), table([["Section","Coverage"],["1-4","Vision, principles, actors, tenancy, four-phase catalog"],["5-7","Standalone boundaries, dependency matrix, registry and module contracts"],["8-11","Domain model, state machines, BDT accounting, security/privacy"],["12-14","Bangladesh controls, integrations, AI/local-first and non-AI mode"],["15-21","NFRs, DR, topology, testing, reports, roadmap and TBD register"]],[1.2*inch,6.1*inch]), Spacer(1,0.12*inch), P("Normative reading convention", "H2x"), P("MUST / আবশ্যক is a binding requirement. ASSUMPTION / অনুমান is configurable planning context. TBD / সিদ্ধান্ত বাকি is intentionally unresolved and must not be presented as implemented. This report is standalone and fresh-application-only.", "Bodyx"), PageBreak()]
    s += [P("1. Vision, scope and principles / ভিশন, পরিধি ও নীতি", "H1x"), P("A local-first integrated hospital platform for clinics, diagnostics, pharmacy, inpatient wards and enterprise operations. The core system MUST run without mandatory external AI or SaaS subscriptions. AI is optional, replaceable, budget-capped, metered, disableable and never on the critical path.", "Bodyx"), P("বাংলা: মূল workflow subscription-independent হবে; AI কেবল সহায়ক। Deterministic rules, human approvals এবং manual fallback সবসময় authoritative থাকবে।", "Callout"), P("Principles", "H2x"), table([["Principle","Normative interpretation"],["Standalone modules","A disabled module is absent from routes, jobs, consumers and navigation."],["Safety and authority","No AI can diagnose, prescribe, release a report, approve a refund or override a safety gate."],["Financial integrity","Every posted event is balanced Dr/Cr in BDT with reversal and audit linkage."],["Bangladesh readiness","Bangla/English, BDT, configurable statutory controls, mobile/identity evidence options."],["Replaceability","External providers and models are adapters behind versioned ports."],["Auditability","Every state transition, consent, export, approval and AI disposition is traceable."]],[1.55*inch,5.75*inch]), P("Not claimed", "H2x"), P("This document does not claim a live integration, deployed service, production database, or implemented feature. It is a target blueprint for a fresh application.", "Bodyx"), PageBreak()]
    s += [P("2. Actors, tenancy and branch isolation", "H1x"), P("Tenant = legal/customer boundary; organization = operating group; branch = physical care site; department/unit = service boundary; location = room, bed or station. Users may hold roles at tenant, organization, branch or department scope. Every business record carries tenant_id, branch_id where applicable, actor_id, source_channel, timestamps and version. Cross-tenant reads are impossible by policy and database enforcement.", "Bodyx"), table([["Actor","Typical permissions"],["Patient/guardian","Self-service booking, consent, own records and payment."],["Reception/cashier","Registration, arrival, billing and cashier close within assigned branch."],["Nurse/doctor/clinical","Vitals, encounters, orders, care plans and sign-off by role."],["Diagnostics/pharmacy","Specimen, QC, report review, dispensing and safety checks."],["Finance/procurement/HR","Ledger, reconciliation, purchase, store, payroll and budget within scope."],["Tenant/platform admin","Configuration, registry activation, support and audited break-glass."],["Auditor/AI reviewer","Read-only evidence, model disposition and compliance review."]],[1.65*inch,5.65*inch]), P("Branch transfer, cross-branch reporting and break-glass are explicit permissions, time-bound where possible, reason-coded and audited.", "Callout"), PageBreak()]
    s += [P("3. Four deployable product tiers", "H1x"), P("The four tiers are selectable product packages for different Bangladesh facility types. Customers are never forced to activate all 49 modules. Licensing and maintenance scale by activated modules, branches, users, storage and support tier; core automation remains subscription-independent.", "Bodyx"), table([["Tier","Bundle","Status model","Facility fit"]]+[[t,b,s,f] for t,b,s,f in tiers],[1.45*inch,1.25*inch,2.55*inch,2.05*inch],tiny=True), P("Upgrade preserves tenant, patient, UHID, encounter, invoice, ledger and document IDs through expand/backfill/contract migrations and registry activation. Deactivation stops new work while preserving read-only records and audit.", "Callout"), PageBreak()]
    s += [P("4. Four-phase rollout and 49-module catalog", "H1x")]
    for ph in ["Phase 1 - Core Clinic","Phase 2 - Expanded Outpatient","Phase 3 - Core Hospital","Phase 4 - Enterprise Tertiary"]:
        s += [P(ph, "H2x"), table([["Code","Module","Core scope"]]+[[c,n,sc] for c,n,sc in modules if phase[c]==ph],[0.55*inch,2.1*inch,4.65*inch], tiny=True), Spacer(1,0.06*inch)]
    s += [PageBreak()]
    s += [P("5. Standalone boundary, dependency matrix and registry", "H1x"), P("The modular monolith is a deployment option, not a coupling excuse. Shared kernel services are limited to identity, tenant context, module registry, identifiers, audit, policy evaluation, workflow, event envelope, document storage, notification, accounting posting and observability. No module reads another module's tables directly; it uses a versioned API/event contract.", "Bodyx"), table([["Consumer","Allowed provider contracts","Hard dependency","Degrade behavior"],["M06 Queue","M03 identity, M05 appointment, M10 payment, M01 policy","payment + arrival rules","manual counter token with audit; no AI required"],["M08/M09 Clinical","M03 patient, M07 vitals, M01 identity","patient + encounter","paper/manual capture then back-entry"],["M16/M18 Diagnostics","M10 order/payment, M15 specimen, M14 adapters","order and QC/review","manual analyzer/image import; report remains gated"],["M19 Pharmacy","M09 orders, M03 allergies, M43 stock, M12 COGS","valid prescription/stock","manual dispensing with second check"],["M29-M36 IPD","M03, M12, M30/M31 bed contract","admission/bed atomicity","supervised manual bed board"],["M49 Reports","published read models from enabled modules","report permission","last successful snapshot + freshness banner"]],[1.1*inch,2.25*inch,1.45*inch,2.5*inch], tiny=True), P("Registry fields MUST include module_code, version, enabled, phase, tenant_scope, branch_scope, route/event/permission/report manifests, config schema, AI capabilities, data classification, migration version, compatibility range and owner. AI flags are separate from module enablement.", "Callout"), PageBreak()]
    s += [P("6. Per-module engineering contract", "H1x"), P("Each module owns its canonical records, status history, configuration and worklist. The contract below is intentionally compact but complete: responsibility, owned data, APIs/events, permissions, reports, configuration and acceptance criteria. All APIs are tenant/branch scoped and all mutations are audited.", "Bodyx")]
    hdr=["Code","Responsibility and owned data","APIs/events","Permissions, reports, configuration","Acceptance"]
    for start in range(0,len(modules),8):
        rows=[hdr]
        for row in module_rows()[start:start+8]:
            rows.append([row[0],row[1]+"\n"+row[2]+"\n"+row[3],row[4],row[5]+"\n"+row[6]+"\n"+row[7],row[8]])
        s += [table(rows,[0.43*inch,1.75*inch,1.65*inch,1.8*inch,1.67*inch],tiny=True)]
        if start+8 < len(modules): s += [PageBreak(), P("6. Per-module engineering contract (continued)", "H1x")]
    s += [PageBreak()]
    s += [P("7. Representative production form specifications", "H1x"), P("Each module has a representative form with field label, control type, required/optional status, values/units, default, validation or masking, conditional visibility, role editability, audit behavior and primary actions. The detailed editable DOCX contains one form table per module; the PDF includes the complete compact catalogue.", "Bodyx")]
    for start in range(0,len(modules),7):
        rows=[["Module","Representative fields","Actions / transitions"]]
        for code,name,scope in modules[start:start+7]:
            fs=form_spec(code,name)
            rows.append([code+" "+name, "\n".join(f"{f[0]} ({f[1]}, {f[2]}) - {f[3]}" for f in fs[3:]), "\n".join(set(f[5] for f in fs[3:]))])
        s += [table(rows,[1.45*inch,4.35*inch,1.5*inch],tiny=True)]
        if start+7 < len(modules): s += [PageBreak(), P("7. Representative production form specifications (continued)", "H1x")]
    s += [PageBreak()]
    s += [P("8. Canonical domain model and state machines", "H1x"), P("Canonical aggregates include Tenant, Organization, Branch, Person, Patient, UHID, User, Role, Encounter, Appointment, QueueToken, Order, Specimen, Result, Report, MedicationOrder, Dispense, Admission, BedStay, Procedure, Consent, Invoice, Receipt, Payment, Refund, Journal, Account, StockItem, Lot, PurchaseOrder, GoodsReceipt, Asset, WorkShift, Employee, Budget, Document, AuditEvent and AIArtifact. IDs are opaque UUIDv7 or equivalent sortable IDs; UHID is a non-secret display identifier; external IDs are adapter-namespaced.", "Bodyx"), table([["State machine","Canonical transitions","Control"],["Appointment","Provisional -> Pending Payment -> Confirmed -> Arrived -> Fulfilled; Cancelled/No Show/Expired","Unpaid slots expire; schedule is not an active queue."],["Payment","Unpaid -> Partially Paid -> Fully Paid -> Waived -> Refunded","Doctor queue needs fully paid/waived; diagnostic sample may allow partial; report requires full."],["Encounter","Planned -> Waiting -> In Consultation -> Completed -> Closed","Created after verified arrival; clinical sign-off is explicit."],["Queue token","Not Eligible -> Arrival Pending -> Active Queue -> Called -> Served","No active token without configured payment + arrival rules."],["Diagnostic order","Ordered -> Collected/Scheduled -> Processing -> QC/Review -> Approved -> Released","Release respects payment and reviewer gate."],["Admission","Requested -> Reserved -> Admitted -> Transferred -> Discharged -> Closed","Bed reservation is atomic."],["Medication","Ordered -> Verified -> Dispensed -> Administered -> Held/Cancelled","Human verification and MAR remain authoritative."],["Blood unit","Received -> Tested -> Available -> Reserved -> Issued -> Transfused/Returned/Discarded","Traceability and compatibility are mandatory."]],[1.1*inch,3.1*inch,3.1*inch],tiny=True), P("Every transition is atomic, authorized, timestamped, reason-coded and auditable. There is no silent status mutation.", "Callout"), PageBreak()]
    s += [P("9. BDT double-entry, security and privacy", "H1x"), table([["Event","Debit","Credit","Required link"],["Consultation receipt","Cash/Bank/MFS clearing","Consultation revenue","Receipt, encounter, doctor"],["Diagnostic billed/paid","Cash/Bank/Patient receivable","Pathology/Radiology revenue","Invoice, order"],["Pharmacy issue","COGS","Inventory asset","Issue, lot/batch"],["Discount/waiver","Discount/charity allowance","Receivable/revenue adjustment","Approver, reason"],["Approved refund","Revenue reversal/refund liability","Cash","Original receipt, approver, cashier"],["Supplier purchase","Inventory/expense","Payable/cash","GRN, voucher, vendor"]],[1.3*inch,1.7*inch,1.7*inch,2.6*inch],tiny=True), P("Accounting controls", "H2x"), P("Every business event posts balanced debit/credit lines in one transaction with tenant, branch, actor, currency=BDT, source event, reason and reversal link. Period close is immutable; corrections are reversals. Cashier close reconciles cash, POS, MFS and gateway settlement. Report totals require ledger linkage.", "Bodyx"), P("Security baseline", "H2x"), P("MUST enforce tenant/branch policy at API and query layers, MFA for privileged roles, short-lived sessions, CSRF protection, rate limits, secure headers, TLS in transit, AES-256-equivalent encryption at rest for sensitive fields, secrets outside source control, safe uploads and OWASP Top 10 controls. Audit is append-only/hash-chained or WORM-backed. Consent captures purpose, scope, subject, grantor, expiry and revocation. Break-glass requires reason, minimum scope, time limit, notification and review.", "Bodyx"), PageBreak()]
    s += [P("8. Bangladesh controls, integrations and failure rules", "H1x"), P("BDT and Bangladesh Standard Time are defaults. Bangla/English labels, +880 mobile formats, NID/Birth Registration/Mobile evidence, DGHS/DoE/City Corporation/VAT/Trade License templates, tariffs, tax, waiver, refund, SMS/MFS, holidays and retention are configurable and versioned. No statutory live submission is claimed.", "Bodyx"), table([["Adapter","Contract and guardrail","Failure rule"],["Payment/MFS/gateway","idempotency key, signed webhook, settlement record","no duplicate post; pending status + reconciliation queue"],["HL7/FHIR/analyzer","versioned message, validation, ACK/NACK","dead-letter + replay; no silent result release"],["DICOM/PACS","worklist, transfer status, checksum/reference","visible pending; manual image/report import fallback"],["SMS/email","template, consent, delivery status","retry/dead-letter; never blocks clinical/billing core"],["GPS/biometric/external lab","adapter-specific external ID and freshness","stale banner; manual entry with audit"]],[1.3*inch,3.35*inch,2.65*inch],tiny=True), P("Adapters are ports behind versioned contracts. Every call has timeout, retry with jitter, circuit breaker, dead-letter, replay and operator-visible status. Core workflow completion never requires an external provider.", "Callout"), PageBreak()]
    s += [P("9. AI and automation architecture - local-first and non-AI mode", "H1x"), P("AI is an optional assistive plane, never an authority plane. Safe use cases include registration assistance, queue forecasting, clinical documentation assistance, coding suggestions, lab/radiology quality flags, pharmacy safety alerts, revenue anomaly detection, inventory demand forecasting, staffing/roster optimization, executive insights and voice/chat assistance.", "Bodyx"), table([["Boundary","Requirement"],["Human approval","No autonomous diagnosis, prescribing, final clinical decision, report release, refund/waiver approval, ledger post or safety override."],["AI-off mode","All modules provide deterministic rules/manual fallback; UI hides or labels AI actions; jobs stop; core parity tests pass."],["Local-first","Self-hosted open-source model path is preferred; infrastructure and maintenance cost remain explicit TCO."],["Cloud opt-in","Provider adapters are replaceable, budget-capped, metered, quota-controlled, cache-aware, batchable and disableable."],["Evidence","Record model/provider/version, prompt version, input class, confidence, explanation, human disposition and timestamp."],["Privacy","Minimize, redact/tokenize and consent PHI/PII; tenant isolation; configurable artifact deletion/retention."],["Governance","Evaluation datasets, Bangladesh-language coverage, bias/safety/drift checks, red-team tests, rollback and owner approval."],["Performance/cost","Per-tenant quotas, p95 latency budget, spend alerts, cache and batch policies, graceful degradation."]],[1.25*inch,6.05*inch],tiny=True), P("Feature flags: ai_enabled_global, ai_enabled_tenant, ai_enabled_module, provider_mode, local_model_id, cloud_allowlist, monthly_spend_cap, per-tenant quota and artifact_retention_days. Disabling AI must not disable queue, billing, clinical record, approvals, reports, alerts or safety gates.", "Callout"), PageBreak()]
    s += [P("10. NFRs, DR, observability, topology and release", "H1x"), table([["Area","Measurable target"],["Availability","99.5% monthly per enabled tenant"],["Recovery","RPO <= 15 min; RTO <= 4 hours standard tier"],["Performance","p95 authenticated read <= 2s; command <= 3s; token <= 2s under agreed load"],["Integrity","No duplicate financial post under retry; audit durability >= 99.99%"],["Accessibility/localization","WCAG 2.2 AA target; >=95% user-facing strings in Bangla/English"],["Reports","Freshness SLA, calculation version, data-as-of timestamp and reproducible export"]],[1.65*inch,5.65*inch],tiny=True), P("Topology", "H2x"), P("Local/on-prem or private cloud app/API, PostgreSQL/PostGIS where spatial data is used, object storage for documents/images, optional local inference node, optional adapter gateway and separate observability. A tenant may run one or more branches. Core continues in AI-off and adapter-off modes.", "Bodyx"), P("Migrations and rollback", "H2x"), P("Use expand -> backfill -> contract, resumable tenant-scoped migrations, checksums, semantic API/event versioning, immutable artifacts, feature flags, ledger-safe reversal and compatibility checks. Never destructively roll back posted financial history.", "Bodyx"), PageBreak()]
    s += [P("11. Testing, reports, roadmap and TBD register", "H1x"), P("Tests cover permissions, state transitions, idempotency, ledger balance, tenant isolation, audit, consent, adapter failure, restore and AI-off parity. UAT uses synthetic patients and BDT examples. Release gates require zero critical security findings, zero unbalanced journals, core journeys passing with AI disabled, restore drill, isolation proof, accessibility smoke, reconciled report totals and rollback rehearsal.", "Bodyx"), P("M49 report contract", "H2x"), P("Every report declares owner, grain, filters, source contracts, freshness SLA, calculation version, permissions, export format and data-as-of time. KPI drill-down lands on auditable detail rows. AI insight is visibly assistive and never changes deterministic totals.", "Bodyx"), table([["Release","Scope","Gate"],["R0","Kernel/contracts: identity, tenant, registry, audit, IDs, policy, events","threat model, contracts, migration and AI-off skeleton"],["R1","M01-M18","queue/payment/ledger/LIS/RIS acceptance"],["R2","M19-M28","portal, pharmacy safety, emergency and specialty UAT"],["R3","M29-M36","bed/ADT/nursing/OT/blood safety controls"],["R4","M37-M49","enterprise operations and report reconciliation"],["R5","Hardening","performance, DR, security, interoperability, AI governance"]],[1.0*inch,3.0*inch,3.3*inch],tiny=True), P("TBD register", "H2x"), table([["ID","Decision needed","Owner / exit evidence"],["TBD-01","statutory retention and deletion","legal/clinical policy matrix"],["TBD-02","DGHS/DoE/City Corp/VAT interfaces","approved interface pack"],["TBD-03","residency and backup geography","tenant executive decision"],["TBD-04","local model families, hardware, support SLA","TCO and capacity test"],["TBD-05","cloud provider allow-list, spend and quotas","security/finance policy"],["TBD-06","tariff, waiver, refund, tax, payroll rules","versioned rule catalogue"],["TBD-07","terminology licensing and mapping","clinical informatics decision"],["TBD-08","offline SOP and SLA tiers","signed operations runbook"]],[1.0*inch,3.7*inch,2.6*inch],tiny=True), PageBreak()]
    s += [P("Appendix - Source preservation and non-claim statement", "H1x"), P("The supplied source PDF remains unchanged at its original path. This V2 is a fresh-application blueprint and does not compare with, audit, or reference any existing HMS/MediProfit application. It describes target requirements only and does not claim live integrations or implementation.", "Bodyx"), P("বাংলা: মূল source অপরিবর্তিত রাখা হয়েছে। এই report নতুন application-এর blueprint; existing system audit বা comparison নয়। Live integration বা implementation দাবি করা হয়নি।", "Callout")]
    return s

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd'); tcPr.append(shd)
    shd.set(qn('w:fill'), fill)

def set_cell_text(cell, text, bold=False, color=None, size=7.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(clean(text))
    r.font.name = "Noto Sans Bengali"; r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Noto Sans Bengali')
    r.font.size = Pt(size); r.bold = bold
    if color: r.font.color.rgb = RGBColor(*color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP

def add_docx_table(doc, headers, rows, widths=None, size=7.2):
    t=doc.add_table(rows=1, cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,h in enumerate(headers):
        set_cell_text(t.rows[0].cells[i], h, True, (255,255,255), size)
        set_cell_shading(t.rows[0].cells[i], '123B5D')
    for ridx,row in enumerate(rows):
        cells=t.add_row().cells
        for i,v in enumerate(row):
            set_cell_text(cells[i], v, False, None, size)
            if ridx%2==1: set_cell_shading(cells[i], 'F2F7FA')
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def add_docx_heading(doc, text, level=1):
    p=doc.add_heading(clean(text), level=level)
    p.paragraph_format.keep_with_next=True
    return p

def add_docx_body(doc, text, bold=False):
    p=doc.add_paragraph()
    p.paragraph_format.space_after=Pt(5); p.paragraph_format.line_spacing=1.05
    r=p.add_run(clean(text)); r.font.name="Noto Sans Bengali"; r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Noto Sans Bengali'); r.font.size=Pt(9); r.bold=bold
    return p

def build_docx():
    doc=Document()
    sec=doc.sections[0]; sec.top_margin=Inches(0.65); sec.bottom_margin=Inches(0.65); sec.left_margin=Inches(0.65); sec.right_margin=Inches(0.65)
    normal=doc.styles['Normal']; normal.font.name='Noto Sans Bengali'; normal._element.rPr.rFonts.set(qn('w:eastAsia'),'Noto Sans Bengali'); normal.font.size=Pt(9)
    for styname,size,color in [('Title',22,'123B5D'),('Heading 1',15,'123B5D'),('Heading 2',11,'087E8B')]:
        st=doc.styles[styname]; st.font.name='Noto Sans Bengali'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'Noto Sans Bengali'); st.font.size=Pt(size); st.font.color.rgb=RGBColor.from_string(color)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('DDT Integrated Hospital Management System\nStandalone Modular Blueprint V2'); r.bold=True; r.font.name='Noto Sans Bengali'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'Noto Sans Bengali'); r.font.size=Pt(22); r.font.color.rgb=RGBColor(18,59,93)
    p=doc.add_paragraph('49 Modules | 4 Deployable Tiers | 4 Phases | Local-first | AI-optional | English + বাংলা'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].font.size=Pt(11)
    add_docx_body(doc,'Fresh-application blueprint. Core workflows, compliance controls, billing, clinical records, approvals, reports and safety gates remain usable with AI disabled and without mandatory external SaaS subscriptions.',True)
    add_docx_table(doc,['Field','Value'],[['Status','Normative product and engineering blueprint'],['Date','2026-12-02'],['Scope','M01-M49 across four deployable tiers and four implementation phases'],['Source basis','Supplied 110-page visual/functional blueprint PDF, preserved unchanged'],['Non-claim','No live integrations or implementation are claimed']], [1.7,5.5],8)
    doc.add_page_break()
    add_docx_heading(doc,'Reading rules',1); add_docx_body(doc,'MUST / আবশ্যক is normative. ASSUMPTION / অনুমান is configurable planning context. TBD / সিদ্ধান্ত বাকি is unresolved and requires an owner decision. This is standalone and fresh-application-only; it is not an audit or comparison of any existing system.')
    add_docx_heading(doc,'Four deployable product tiers',1)
    add_docx_body(doc,'The tiers are selectable facility packages, not a forced buy-all roadmap. Customers may activate only the modules they need. Licensing and maintenance scale by activated modules, branches, users, storage and support tier. Core automation is subscription-independent. Local hosting still carries infrastructure and maintenance TCO.')
    add_docx_table(doc,['Tier','Bundle','Status model','Facility fit'],[[t,b,s,f] for t,b,s,f in tiers],[1.35,1.2,2.55,2.1],7)
    add_docx_body(doc,'Upgrade without data loss: preserve tenant, patient, UHID, encounter, invoice, ledger and document identifiers; use registry approval, compatibility checks, expand/backfill/contract migrations, contract tests and reversible feature flags. Deactivation stops new work while preserving read-only history and audit.')
    add_docx_heading(doc,'Four-phase rollout',1)
    add_docx_table(doc,['Phase','Modules','Release intent'],[['Phase 1 - Core Clinic','M01-M18','Registration, OPD, queues, billing, accounting, LIS/RIS'],['Phase 2 - Expanded Outpatient','M19-M28','Pharmacy, portal, telemedicine, emergency, specialty, home/camp/referral'],['Phase 3 - Core Hospital','M29-M36','IPD, ADT, beds, nursing, medication safety, OT, blood bank'],['Phase 4 - Enterprise Tertiary','M37-M49','Dialysis, dietary, POS, fleet, waste, supply, assets, HR, budget, archive, reports']],[1.65,1.1,4.45],8)
    doc.add_page_break()
    add_docx_heading(doc,'M01-M49 catalog and module contract',1)
    add_docx_table(doc,['Code','Module','Core responsibility','Phase'],[[c,n,s,phase[c]] for c,n,s in modules],[0.45,2.0,3.55,1.1],7)
    add_docx_heading(doc,'Per-module forms and field specifications',1)
    add_docx_body(doc,'Each form below is representative production scope, not a vague wireframe. Field specifications include label, control type, required/optional state, values or units, default, validation/masking, conditional visibility, role/editability, audit behavior and primary actions/status transitions. User-facing labels MUST support English and বাংলা; color is never the only status cue; keyboard order and error focus are required.')
    for idx,(code,name,scope) in enumerate(modules):
        add_docx_heading(doc,f'{code} {name}',2)
        add_docx_body(doc,scope)
        rows=[]
        for field,typ,req,rule,vis,act in form_spec(code,name):
            rows.append([field,typ,req,rule,'Default/values: '+rule,vis,act])
        add_docx_table(doc,['Field label','Type','Required?','Validation, mask, units and limits','Defaults / dropdown values','Visibility and editability','Actions and audit'],rows,[1.0,0.8,0.65,1.45,1.35,1.3,1.45],6.2)
        add_docx_body(doc,'Primary actions: '+'; '.join(sorted(set(r[5] for r in form_spec(code,name)[3:]))),True)
    doc.add_page_break()
    add_docx_heading(doc,'Canonical domain model and identifiers',1); add_docx_body(doc,'Canonical aggregates include Tenant, Organization, Branch, Person, Patient, UHID, User, Role, Encounter, Appointment, QueueToken, Order, Specimen, Result, Report, MedicationOrder, Dispense, Admission, BedStay, Procedure, Consent, Invoice, Receipt, Payment, Refund, Journal, Account, StockItem, Lot, PurchaseOrder, GoodsReceipt, Asset, WorkShift, Employee, Budget, Document, AuditEvent and AIArtifact. IDs are opaque UUIDv7 or equivalent sortable IDs; UHID is a non-secret display identifier; external IDs are adapter-namespaced; NID is never a primary key.')
    add_docx_heading(doc,'Canonical state machines',1)
    add_docx_table(doc,['State domain','Lifecycle','Control'],[['Appointment','Provisional -> Pending Payment -> Confirmed -> Arrived -> Fulfilled; Cancelled/No Show/Expired','Unpaid booking is not an active queue'],['Payment','Unpaid -> Partially Paid -> Fully Paid -> Waived -> Refunded','Queue/report release gates are explicit'],['Encounter','Planned -> Waiting -> In Consultation -> Completed -> Closed','Created after verified arrival'],['Queue token','Not Eligible -> Arrival Pending -> Active Queue -> Called -> Served','No active token without configured gates'],['Diagnostic order','Ordered -> Collected/Scheduled -> Processing -> QC/Review -> Approved -> Released','Payment and reviewer gate'],['Admission','Requested -> Reserved -> Admitted -> Transferred -> Discharged -> Closed','Bed reservation atomic'],['Medication','Ordered -> Verified -> Dispensed -> Administered -> Held/Cancelled','Human verification and MAR'],['Blood unit','Received -> Tested -> Available -> Reserved -> Issued -> Transfused/Returned/Discarded','Compatibility and traceability']], [1.25,3.35,2.4],7)
    add_docx_heading(doc,'BDT double-entry and security',1); add_docx_body(doc,'Every business event posts balanced debit and credit lines in one transaction with tenant, branch, actor, source event, currency=BDT, reason and reversal link. Period close is immutable; corrections are reversals. Enforce tenant/branch policy, MFA, short-lived sessions, CSRF protection, rate limits, secure headers, TLS, AES-256-equivalent encryption at rest, safe uploads, OWASP Top 10 controls, append-only or WORM-backed audit, consent and break-glass review.')
    add_docx_heading(doc,'AI, automation and first-class Non-AI Operating Mode',1); add_docx_body(doc,'AI may assist registration, queue forecasting, clinical documentation, coding suggestions, lab/radiology quality flags, pharmacy safety alerts, revenue anomaly detection, inventory forecasting, roster optimization, executive insights and voice/chat. It MUST NOT autonomously diagnose, prescribe, finalize clinical decisions, release reports, approve refunds/waivers, post final ledger entries or override safety gates. Local/self-hosted open-source inference is preferred. Cloud providers are opt-in adapters with budgets, quotas, caching, batch inference, residency choice and disable controls. Tenant opt-out and global AI-off mode stop inference and remove AI dependencies while deterministic rules/manual workflows continue with core parity.')
    add_docx_table(doc,['AI control','Requirement'],[['Feature flags','ai_enabled_global, ai_enabled_tenant, ai_enabled_module, provider_mode, local_model_id, cloud_allowlist, spend cap, quota, artifact retention'],['Evidence','Model/provider/version, prompt version, input class, confidence, explanation, human disposition and timestamp'],['Privacy','Minimize, redact/tokenize and consent PHI/PII; tenant isolation; deletion/retention policy'],['Governance','Evaluation datasets, Bangladesh-language coverage, bias/safety/drift checks, red-team, rollback and owner approval'],['TCO','Local hosting cost is infrastructure and maintenance; no mandatory per-use subscription; cloud spend is capped and metered']], [1.4,5.9],7)
    add_docx_heading(doc,'NFRs, DR, integrations, reports, testing and TBDs',1)
    add_docx_table(doc,['Area','Target / rule'],[['Availability','99.5% monthly per enabled tenant'],['Recovery','RPO <= 15 min; RTO <= 4 hours standard tier'],['Performance','p95 read <= 2s; command <= 3s; token <= 2s under agreed load'],['Adapters','Timeout, retry, circuit breaker, dead-letter, replay and manual fallback; no silent release'],['Backups','Encrypted full/incremental backups, alternate copy, restore drills and checksums'],['Testing','Permissions, state, idempotency, ledger, isolation, audit, consent, AI-off parity, security and UAT'],['Reports','M49 role-scoped reports with owner, grain, freshness, calculation version and data-as-of'],['TBDs','Retention/statutory interfaces, residency, local model sizing, cloud allow-list/spend, tariffs/tax/payroll, terminology licensing and offline SOP']], [1.4,5.9],7)
    add_docx_body(doc,'The supplied source PDF remains unchanged. This V2 is a fresh-application blueprint only and does not claim live integrations or implementation.',True)
    # header/footer
    for section in doc.sections:
        hp=section.header.paragraphs[0]; hp.text='DDT IHMS Standalone Modular Blueprint V2'; hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        fp=section.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        run=fp.add_run('Normative blueprint | Fresh application only | Page '); run.font.size=Pt(7)
        fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); fp._p.append(fld)
    doc.core_properties.title='DDT IHMS Standalone Modular Blueprint V2'
    doc.core_properties.author='Digi Drive Technology'
    doc.core_properties.subject='49-module local-first hospital management blueprint'
    doc.save(str(DOCX))
    return DOCX

def main():
    MD.write_text(markdown(), encoding="utf-8")
    doc = SimpleDocTemplate(str(FINAL), pagesize=letter, rightMargin=0.55*inch, leftMargin=0.55*inch, topMargin=0.55*inch, bottomMargin=0.62*inch, title="DDT IHMS Standalone Modular Blueprint V2", author="Digi Drive Technology")
    doc.build(story(), onFirstPage=footer, onLaterPages=footer)
    build_docx()
    print(f"created={FINAL}")
    print(f"editable={MD}")
    print(f"editable_docx={DOCX}")
    print(f"source_pages={len(PdfReader(str(SOURCE)).pages)}")
    print(f"final_pages={len(PdfReader(str(FINAL)).pages)}")

if __name__ == "__main__":
    main()

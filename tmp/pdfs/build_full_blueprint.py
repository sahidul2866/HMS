from pathlib import Path
import re
import shutil
import subprocess
import sys

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pdfplumber

ROOT = Path(r"H:\GitHub\HMS")
SOURCE = ROOT / "IHMS_Phased_Standalone_Modular_Blueprint_2026-12-02.pdf"
OUT = ROOT / "output" / "pdf"
TMP = ROOT / "tmp" / "pdfs"
RENDER = TMP / "source_pages_150dpi"
FINAL = OUT / "IHMS_Standalone_Modular_Blueprint_V2_FULL_2026-12-02.docx"
COMPANION = OUT / "IHMS_Standalone_Modular_Blueprint_V2_FULL_2026-12-02_editable_inserts.md"

sys.path.insert(0, str(TMP))
import build_blueprint as base


def render_source():
    RENDER.mkdir(parents=True, exist_ok=True)
    for old in RENDER.glob("page-*.png"):
        old.unlink()
    subprocess.run([
        "pdftoppm", "-png", "-r", "150", str(SOURCE), str(RENDER / "page")
    ], check=True)
    pages = sorted(RENDER.glob("page-*.png"))
    if len(pages) != 110:
        raise RuntimeError(f"Expected 110 rendered source pages, found {len(pages)}")
    return pages


def set_cell(cell, text, header=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(str(text))
    r.font.name = "Aptos"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
    r.font.size = Pt(8 if not header else 8.2)
    r.font.bold = header
    if header:
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "123B5D")
        cell._tc.get_or_add_tcPr().append(shd)
        r.font.color.rgb = RGBColor(255, 255, 255)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for c, value in zip(table.rows[0].cells, headers):
        set_cell(c, value, True)
    for row in rows:
        cells = table.add_row().cells
        for c, value in zip(cells, row):
            set_cell(c, value)
    return table


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    return p


def add_body(doc, text, bold=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    r.font.name = "Aptos"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
    r.font.size = Pt(9)
    r.bold = bold
    return p


def add_insert(doc, title, body, rows=None, headers=None):
    add_heading(doc, "V2 EDITABLE INLINE UPGRADE - " + title, 1)
    add_body(doc, body)
    if headers and rows:
        add_table(doc, headers, rows)
    add_body(doc, "This insert is editable Word content placed at the corresponding source boundary. It supplements the preserved visual specification; it does not replace or reinterpret the source page.", True)
    doc.add_page_break()


def module_insert(doc, code, name, scope):
    specs = base.form_spec(code, name)
    rows = []
    for field, typ, req, rule, visible, action in specs:
        rows.append([field, typ, req, rule, visible, action])
    add_insert(
        doc,
        f"{code} {name}",
        f"Editable implementation detail for {code} {name}. Preserve the source module's workflows and wireframes. The form must support English and বাংলা labels, keyboard navigation, visible error focus, non-colour status cues, and role-scoped editing. Core behavior remains deterministic and available in Non-AI Operating Mode.",
        rows,
        ["Field / control", "Type", "Required", "Validation, units or limits", "Conditional visibility / edit role", "Primary action and audit"],
    )
    add_table(doc, ["Control area", "Normative rule"], [
        ["Permissions", "Reception/clinical/finance/technical actions are limited by tenant, branch, department and least privilege; overrides require reason and approval."],
        ["Audit", "Create, view, edit, submit, approve, release, cancel, export and break-glass events record actor, scope, timestamp, before/after reference and reason."],
        ["Offline/manual fallback", "If an adapter or AI service is unavailable, the module continues with supervised manual capture and later reconciliation; no safety or financial gate is silently bypassed."],
        ["Acceptance", "State transitions, idempotency, tenant isolation, permission denial, audit completeness, bilingual labels and AI-off parity are tested before activation."],
    ])
    doc.add_page_break()


def cross_cutting(doc, page_no):
    if page_no == 1:
        add_insert(doc, "vision, tiers and no-data-loss upgrades", "The deployable product is selectable by facility need. Tier names are normative: Tier 1 Core Clinic/Diagnostic Center for Consultancy + Diagnostic Center; Tier 2 Expanded Outpatient; Tier 3 Core Hospital; Tier 4 Enterprise Tertiary. Each tier is a bundle of independently activatable modules. Upgrade preserves tenant, patient, UHID, encounter, invoice, ledger and document identifiers; registry approval, compatibility checks, expand/backfill/contract migrations, contract tests and reversible flags are required.", [["Tier", "Core bundle", "Optional/selectable examples"], ["Tier 1 Core Clinic/Diagnostic Center", "M01-M03, M05-M12, M15-M18", "M04, M13, M14, M17, M18 by service profile"], ["Tier 2 Expanded Outpatient", "Tier 1 plus M19, M20, M22-M26", "M21, M27, M28 and retained Tier 1 choices"], ["Tier 3 Core Hospital", "Tier 2 plus M29-M36", "ICU/CCU/HDU/NCU, OT and blood-bank depth by facility"], ["Tier 4 Enterprise Tertiary", "Tier 3 plus M37-M49", "Enterprise controls selectable by branch; no forced buy-all activation"]], ["Tier", "Core bundle", "Optional/selectable examples"])
    elif page_no == 2:
        add_insert(doc, "standalone boundaries, registry and contracts", "A disabled module is absent from runtime routes, jobs, event consumers, reports and navigation. Shared kernel services are limited to identity, tenant context, module registry, identifiers, audit, policy, workflow, event envelope, document storage, notification, accounting posting and observability. Modules communicate through versioned APIs/events, never direct table reads. Activation is two-person approved, logged, reversible and tested in a staging tenant.", [["Contract", "Required evidence"], ["Registry", "module_code, version, enabled, phase, tenant/branch scope, route/event/permission/report manifests, config schema, data classification, migration version, compatibility range and owner"], ["Dependency", "Provider contract, hard dependency, degrade behavior, timeout/retry/circuit-breaker/dead-letter policy"], ["Release", "AI-off acceptance, migration rehearsal, rollback plan, audit verification and UAT sign-off"]], ["Contract", "Required evidence"])
    elif page_no == 3:
        add_insert(doc, "core forms, payment gates and Bangladesh configuration", "Core workflows must work without external AI or SaaS subscriptions. Queue eligibility, arrival verification, consultation payment/waiver, report release and refund controls are deterministic rules with human authority. BDT is the default currency; Bangla/English labels, Bangladesh Standard Time, mobile formats, configurable VAT/withholding, DGHS/DoE/statutory templates and consent-based identity evidence are supported without claiming live interfaces.", [["Workflow", "Required rule"], ["Registration", "UHID is stable and non-secret; duplicate/family suggestions are assistive only; final merge requires authorized review."], ["Queue", "Appointment arrival and configured payment/waiver gates are checked before token activation; exceptions require reason and audit."], ["Diagnostics", "Order, specimen, QC/reviewer and release states are explicit; manual analyzer/image import is allowed with traceability."], ["Finance", "Every posted event creates balanced BDT debit/credit lines; corrections are reversals, not edits to closed history."]], ["Workflow", "Required rule"])
    elif page_no == 8:
        add_insert(doc, "security, financial controls, AI and Non-AI Operating Mode", "Security is defense in depth: tenant/branch enforcement at API and query layers, MFA for privileged roles, short-lived sessions, CSRF protection, rate limits, secure headers, TLS, AES-256-equivalent encryption at rest for sensitive fields, safe uploads, parameterized queries, OWASP controls and append-only/hash-chained or WORM-backed audit. AI is an optional assistive plane and never diagnoses, prescribes, releases reports, approves refunds, posts final ledger entries or overrides safety gates. Tenant opt-out and global AI-off mode remove AI dependencies while preserving deterministic workflow parity.", [["Area", "Acceptance requirement"], ["Privacy", "Minimize, redact/tokenize and consent PHI/PII before optional inference; retain deletion and residency policy."], ["AI evidence", "Provider/model/version, prompt version, input class, confidence, explanation, human disposition, timestamp and spend/quota event."], ["Accounting", "Atomic balanced journal, source event, tenant/branch/actor, BDT currency, period close and reversal link."], ["Operations", "RPO <= 15 minutes, RTO <= 4 hours standard tier, encrypted backups, restore drills, observability and manual fallback." ]], ["Area", "Acceptance requirement"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    images = render_source()
    page_text = []
    with pdfplumber.open(str(SOURCE)) as pdf:
        for page in pdf.pages:
            page_text.append((page.extract_text() or "").replace("\x00", " "))
    module_starts = {}
    for i, text in enumerate(page_text):
        match = re.search(r"MODULE\s+(M\d{2})\s*:", text, re.I)
        if match and match.group(1) not in module_starts:
            module_starts[match.group(1)] = i
    modules_by_code = {code: (name, scope) for code, name, scope in base.modules}
    next_start = {code: sorted(module_starts.values())[j + 1] if j + 1 < len(module_starts) else len(images) for j, (code, _) in enumerate(sorted(module_starts.items(), key=lambda x: x[1]))}
    insert_after_page = {end - 1: code for code, end in next_start.items()}
    companion = ["# Editable inline inserts", "", "These inserts are placed after the preserved source pages for the matching chapter or module. The source PDF remains unchanged.", ""]

    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0)
    section.bottom_margin = Inches(0)
    section.left_margin = Inches(0)
    section.right_margin = Inches(0)
    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
    normal.font.size = Pt(9)

    for idx, image in enumerate(images):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1
        p.add_run().add_picture(str(image), width=Inches(8.5), height=Inches(11))
        if idx < len(images) - 1 or idx in insert_after_page or (idx + 1) in (1, 2, 3, 8):
            doc.add_page_break()
        page_no = idx + 1
        if page_no in (1, 2, 3, 8):
            cross_cutting(doc, page_no)
            companion.append(f"- After preserved source page {page_no}: cross-cutting tier/contract/control insert.")
        if idx in insert_after_page:
            code = insert_after_page[idx]
            name, scope = modules_by_code.get(code, (code, "Module detail"))
            module_insert(doc, code, name, scope)
            companion.append(f"- After preserved source pages ending before {code}: {code} {name} form, roles, audit, fallback and acceptance insert.")
    if "M49" in modules_by_code and "M49" not in insert_after_page.values():
        module_insert(doc, "M49", *modules_by_code["M49"])
        companion.append("- After source page 110: M49 final module insert.")

    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11)
    doc.core_properties.title = "DDT IHMS Standalone Modular Blueprint V2 FULL"
    doc.core_properties.subject = "110-page source-preserving blueprint with editable inline upgrades"
    doc.core_properties.author = "Digi Drive Technology"
    doc.save(str(FINAL))
    COMPANION.write_text("\n".join(companion), encoding="utf-8")
    print(f"source_pages={len(images)}")
    print(f"module_boundaries={len(module_starts)}")
    print(f"full_docx={FINAL}")
    print(f"companion={COMPANION}")


if __name__ == "__main__":
    main()

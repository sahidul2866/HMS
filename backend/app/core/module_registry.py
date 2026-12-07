from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleDefinition:
    code: str
    name: str
    phase: str
    dependencies: tuple[str, ...] = ()
    default_enabled: bool = False


_PHASES = {
    **{f"M{i:02d}": "Phase 1 - Core Clinic" for i in range(1, 19)},
    **{f"M{i:02d}": "Phase 2 - Expanded Outpatient" for i in range(19, 29)},
    **{f"M{i:02d}": "Phase 3 - Core Hospital" for i in range(29, 37)},
    **{f"M{i:02d}": "Phase 4 - Enterprise Tertiary" for i in range(37, 50)},
}

_NAMES = {
    "M01": "Platform Settings, RBAC & Audit Logs",
    "M02": "Authentication & User Management",
    "M03": "Patient Registration & Health Card",
    "M04": "Information Desk & Service Rating",
    "M05": "Doctor Appointment Management",
    "M06": "Queue Management & Digital Signage",
    "M07": "Vitals, Triage & Nursing Station",
    "M08": "Doctor Consultation & EMR",
    "M09": "e-Prescription & Clinical Orders",
    "M10": "OPD & Investigation Billing",
    "M11": "Payment Gateway & Reconciliation",
    "M12": "Financial Accounting - Double Entry",
    "M13": "Owner MIS & Analytics Dashboard",
    "M14": "Integration & API Gateway",
    "M15": "Sample Collection & Labeling",
    "M16": "Laboratory Information System (LIS)",
    "M17": "Lab Reagent & QC Management",
    "M18": "Radiology (RIS/PACS) & Report Delivery",
    "M19": "Pharmacy Management (OPD/IPD)",
    "M20": "Patient Web Portal & Mobile App",
    "M21": "Telemedicine Module",
    "M22": "Casualty & Emergency Management",
    "M23": "Dental Unit Management",
    "M24": "Physiotherapy Unit Management",
    "M25": "Eye Care / Ophthalmology Unit",
    "M26": "Home Health Care Service",
    "M27": "Free Medical Camp Management",
    "M28": "Marketing & Referral Commission",
    "M29": "Inpatient (IPD) & Indoor Billing",
    "M30": "Admission, Transfer, Discharge & Certificates",
    "M31": "Cabin, Bed, ICU, CCU, HDU & NCU",
    "M32": "Ward Management Module",
    "M33": "Nursing Management System",
    "M34": "Patient Care & Medication Safety",
    "M35": "Operating Theater (OT) Management",
    "M36": "Blood Bank Management System",
    "M37": "Dialysis Unit Management",
    "M38": "Dietary & Patient Catering",
    "M39": "Canteen / Cafeteria POS",
    "M40": "Ambulance & Transport Fleet",
    "M41": "Medical Waste Management",
    "M42": "Purchase & Supply Chain",
    "M43": "General Store & Materials Department",
    "M44": "E-Dispatch & Internal Memo",
    "M45": "Fixed Assets & Maintenance",
    "M46": "Human Resources (HR) & Payroll",
    "M47": "Budget Management System",
    "M48": "Digital Archive & R&D Management",
    "M49": "Unified Report & Analytics Center",
}

# Existing routes remain enabled until an administrator explicitly requests a
# change. Optional blueprint modules start disabled and can be activated after
# dependency and approval checks.
_CURRENTLY_REGISTERED = {
    "M01", "M02", "M03", "M05", "M06", "M07", "M08", "M09", "M10", "M11",
    "M12", "M13", "M14", "M15", "M16", "M17", "M18", "M19", "M20", "M21",
    "M22", "M28", "M29", "M33", "M35", "M36", "M38", "M40", "M43", "M46", "M49",
}

_DEPENDENCIES = {
    "M05": ("M01", "M02", "M03"),
    "M06": ("M01", "M03", "M05", "M10"),
    "M07": ("M01", "M03", "M05"),
    "M08": ("M01", "M03", "M07"),
    "M09": ("M01", "M03", "M08"),
    "M10": ("M01", "M03", "M08"),
    "M11": ("M01", "M10"),
    "M12": ("M01", "M10", "M11"),
    "M15": ("M01", "M03", "M10"),
    "M16": ("M01", "M03", "M10", "M15"),
    "M18": ("M01", "M03", "M10", "M14"),
    "M19": ("M01", "M03", "M09", "M12"),
    "M20": ("M01", "M02", "M03"),
    "M21": ("M01", "M02", "M03", "M08", "M09", "M10"),
    "M22": ("M01", "M03", "M06", "M07"),
    "M28": ("M01", "M03", "M10"),
    "M29": ("M01", "M03", "M10"),
    "M30": ("M01", "M03", "M29"),
    "M31": ("M01", "M29", "M30"),
    "M33": ("M01", "M03", "M29", "M31"),
    "M34": ("M01", "M03", "M09", "M33"),
    "M35": ("M01", "M03", "M10"),
    "M36": ("M01", "M03", "M10", "M14"),
    "M38": ("M01", "M03", "M29"),
    "M40": ("M01", "M03", "M10"),
    "M43": ("M01", "M12"),
    "M46": ("M01", "M02", "M12"),
    "M49": ("M01",),
}


MODULE_CATALOG = tuple(
    ModuleDefinition(
        code=code,
        name=name,
        phase=_PHASES[code],
        dependencies=_DEPENDENCIES.get(code, ()),
        default_enabled=code in _CURRENTLY_REGISTERED,
    )
    for code, name in _NAMES.items()
)


def get_module_definition(module_code: str) -> ModuleDefinition | None:
    return next((item for item in MODULE_CATALOG if item.code == module_code.upper()), None)

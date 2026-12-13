from sqlalchemy.orm import Session

from app.models.user import User
from app.modules.reporting.repository import ReportingRepository
from app.schemas.reporting import (
    AppointmentSummaryRead,
    ClinicalOperationsSummaryRead,
    FinancialSummaryRead,
    LabRadiologySummaryRead,
    PharmacySummaryRead,
    RevenueSummaryRead,
    DashboardAnalyticsRead,
    ReportCatalogRead,
)


class ReportingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ReportingRepository(db)

    def get_clinical_summary(self, actor: User) -> ClinicalOperationsSummaryRead:
        data = self.repository.get_clinical_summary(actor.branch_id)
        self._filter_summary(data)
        return ClinicalOperationsSummaryRead(**data)

    def get_financial_summary(self, actor: User) -> FinancialSummaryRead:
        data = self.repository.get_financial_summary(actor.branch_id)
        return FinancialSummaryRead(**data)

    def get_appointment_summary(self, actor: User) -> AppointmentSummaryRead:
        data = self.repository.get_appointment_summary(actor.branch_id)
        return AppointmentSummaryRead(**data)

    def get_lab_radiology_summary(self, actor: User) -> LabRadiologySummaryRead:
        data = self.repository.get_lab_radiology_summary(actor.branch_id)
        self._filter_summary(data)
        return LabRadiologySummaryRead(**data)

    def get_pharmacy_summary(self, actor: User) -> PharmacySummaryRead:
        data = self.repository.get_pharmacy_summary(actor.branch_id)
        return PharmacySummaryRead(**data)

    def get_revenue_summary(self, actor: User) -> RevenueSummaryRead:
        data = self.repository.get_revenue_summary(actor.branch_id)
        return RevenueSummaryRead(**data)

    def get_dashboard_analytics(
        self,
        actor: User,
        *,
        date_from=None,
        date_to=None,
        department: str | None = None,
        doctor_id: str | None = None,
        patient_type: str | None = None,
        payment_status: str | None = None,
        module_type: str | None = None,
    ) -> DashboardAnalyticsRead:
        data = self.repository.get_dashboard_analytics(
            actor.branch_id,
            date_from=date_from,
            date_to=date_to,
            department=department,
            doctor_id=doctor_id,
            patient_type=patient_type,
            payment_status=payment_status,
            module_type=module_type,
        )
        self._apply_dashboard_permissions(actor, data)
        self._filter_licensed_dashboard(data)
        return DashboardAnalyticsRead(**data)

    def _effective_permissions(self, actor: User) -> set[str]:
        from app.modules.auth.service import AuthService
        return set(AuthService(self.db).get_effective_permissions(actor))

    def _apply_dashboard_permissions(self, actor: User, data: dict) -> None:
        permissions = self._effective_permissions(actor)

        def has_any(*codes: str) -> bool:
            return any(code in permissions for code in codes)

        if not has_any("billing.view", "accounting.view", "reporting.financial.view"):
            data["revenue_analytics"] = {
                "daily_revenue": [],
                "payment_breakdown": [],
                "paid_vs_pending": [],
                "module_breakdown": [],
                "outstanding_due": 0,
            }
            data["finance_line"] = self._blank_finance_line()
            data["kpis"] = [kpi for kpi in data.get("kpis", []) if "revenue" not in kpi.get("title", "").lower() and "bill" not in kpi.get("title", "").lower()]

        if not has_any("hr.view", "payroll.view"):
            data["hr_analytics"] = {
                "total_staff": 0,
                "present": 0,
                "absent": 0,
                "on_leave": 0,
                "attendance_pct": 0,
                "department_staff": [],
                "payroll_summary": 0,
                "pending_leave": 0,
            }
            data["kpis"] = [kpi for kpi in data.get("kpis", []) if "staff" not in kpi.get("title", "").lower()]

        if not has_any("laboratory.view", "radiology.view"):
            data["lab_radiology_analytics"] = {
                "lab_today": 0,
                "radiology_today": 0,
                "status": [],
                "test_volume": [],
                "average_turnaround_minutes": 0,
            }

        if not has_any("pharmacy.view", "inventory.view"):
            data["pharmacy_inventory_analytics"] = {
                "sales_today": 0,
                "top_medicines": [],
                "low_stock_medicines": 0,
                "low_stock_items": 0,
                "near_expiry": 0,
                "inventory_value": 0,
                "stock_consumption_trend": [],
            }

        if not has_any("ot.view"):
            data["ot_analytics"] = {
                "today_surgeries": 0,
                "upcoming": 0,
                "completed": 0,
                "cancelled": 0,
                "room_utilization": [],
                "surgeon_count": [],
                "timeline": [],
                "status": "Restricted",
            }

        if not has_any("reporting.view", "admin.manage_users"):
            data["activity_feed"] = []
            data["report_shortcuts"] = []

    def _filter_summary(self, data):
        from app.core.licensing import domain_allowed
        for key in data:
            domain = ('ipd' if key.startswith('ipd_') else 'opd' if key.startswith('opd_') else
                      'laboratory' if 'laboratory' in key else 'radiology' if 'radiology' in key else
                      'pharmacy' if key == 'pharmacy_dispenses' else 'appointments' if 'appointment' in key else
                      'billing' if key in {'unpaid_invoices','partial_invoices','paid_invoices','payment_receipts','collected_amount','outstanding_due_amount','refunded_amount'} else None)
            if domain and not domain_allowed(self.db, domain):
                data[key] = 0

    def _filter_licensed_dashboard(self, data):
        from app.modules.licensing.service import LicenseService
        from app.core.licensing import domain_allowed
        if not LicenseService(self.db).enforced:
            return
        sections = {'bed_analytics': 'ipd', 'emergency_analytics': 'er', 'appointment_analytics': 'appointments',
                    'ot_analytics': 'ot', 'hr_analytics': 'hr', 'revenue_analytics': 'billing'}
        for section, domain in sections.items():
            if not domain_allowed(self.db, domain): data[section] = {}
        if not domain_allowed(self.db, 'accounting'): data['finance_line'] = self._blank_finance_line()
        patient = data.get('patient_analytics', {})
        patient['opd_vs_ipd'] = [row for row in patient.get('opd_vs_ipd', []) if domain_allowed(self.db, str(row.get('label', '')).lower())]
        if not domain_allowed(self.db, 'opd'):
            for key in ['daily_visits', 'department_counts', 'doctor_load']: patient[key] = []
        if not (domain_allowed(self.db, 'laboratory') and domain_allowed(self.db, 'radiology')):
            data['lab_radiology_analytics'] = {}
        if not (domain_allowed(self.db, 'pharmacy') and domain_allowed(self.db, 'inventory')):
            data['pharmacy_inventory_analytics'] = {}
        labels = {'admitted': 'ipd', 'discharged': 'ipd', 'bed': 'ipd', 'emergency': 'er', 'lab': 'laboratory',
                  'pharmacy': 'pharmacy', 'ot ': 'ot', 'stock': 'inventory', 'staff': 'hr', 'appointment': 'appointments',
                  'revenue': 'billing', 'bill': 'billing'}
        def allowed(item):
            title = str(item.get('title', '')).lower()
            return all(domain_allowed(self.db, domain) for label, domain in labels.items() if label in title)
        data['kpis'] = [item for item in data.get('kpis', []) if allowed(item)]
        data['alerts'] = [item for item in data.get('alerts', []) if allowed(item)]
        # Cross-module audit feeds and enterprise report shortcuts are offered
        # through their licensed workspaces, not the included overview.
        data['activity_feed'] = []
        data['report_shortcuts'] = []

    def _blank_finance_line(self) -> dict:
        empty_range = {
            "revenue_current": [],
            "cost_current": [],
            "revenue_goal": [],
            "cost_goal": [],
        }
        return {
            "goals": {
                "revenue": {"daily": 0, "monthly": 0, "yearly": 0},
                "cost": {"daily": 0, "monthly": 0, "yearly": 0},
            },
            "daily": empty_range,
            "monthly": empty_range,
            "yearly": empty_range,
        }

    def get_report_catalog(self, actor: User) -> ReportCatalogRead:
        categories: dict[str, list[str]] = {
            "Accounting & Finance": ["Daily Collection", "Monthly Collection", "Revenue", "Expense", "Profit & Loss", "Cash Flow", "Balance Sheet", "Department Revenue", "Service Revenue", "Doctor Revenue", "Patient Due", "Due Aging", "Insurance Receivable", "Corporate Receivable", "Supplier Payable", "Supplier Aging", "Refund", "Discount", "Cashier Collection", "Cash Closing", "Bank Reconciliation", "Payment Method", "Payroll Cost", "Doctor Commission", "Tax/VAT"],
            "Patient": ["Total Patient", "New Patient", "Returning Patient", "OPD Patient", "IPD Patient", "Emergency Patient", "Department Patient", "Doctor Patient", "Visit History", "Demographic", "Registration Trend"],
            "Appointment": ["Daily Appointment", "Doctor Appointment", "Department Appointment", "Completed Appointment", "Cancelled Appointment", "No-show", "Appointment Trend"],
            "Admission & Bed": ["Admission", "Discharge", "Current Admitted", "Bed Occupancy", "Ward Bed", "ICU/CCU/NICU Bed", "Average Length of Stay", "Bed Utilization"],
            "Emergency": ["Daily Emergency", "Case Type", "Triage Priority", "Critical Patient", "Waiting Time", "Admission vs Discharge", "Ambulance Arrival"],
            "OT / Surgery": ["Daily Surgery", "Monthly Surgery", "Surgeon Surgery", "Department Surgery", "OT Room Utilization", "Surgery Cancellation", "Surgery Delay", "OT Revenue", "OT Consumable Usage", "Anesthesia"],
            "Lab & Radiology": ["Lab Test", "Pending Lab", "Completed Lab", "Test Volume", "Department Lab Order", "Lab Revenue", "Radiology Order", "Radiology Revenue", "Turnaround Time"],
            "Pharmacy": ["Pharmacy Sales", "Medicine Sales", "Top Selling Medicine", "Medicine Return", "Expired Medicine", "Low Stock Medicine", "Pharmacy Profit", "Prescription Sale"],
            "Inventory": ["Current Stock", "Low Stock", "Out of Stock", "Near Expiry", "Expired Stock", "Stock Movement", "Stock Receive", "Stock Issue", "Department Consumption", "Supplier Purchase", "Inventory Valuation", "Reagent Stock", "Reagent Usage", "Reagent Wastage", "Reagent Expiry"],
            "HR & Payroll": ["Employee List", "Department Employee", "Attendance", "Late Attendance", "Absence", "Leave", "Shift Roster", "Payroll Summary", "Payslip", "Overtime", "Loan/Advance", "Resigned Employee", "Staff Duty"],
            "Management Summary": ["Executive Dashboard", "Daily Hospital Summary", "Monthly Hospital Summary", "Revenue vs Expense", "Department Performance", "Doctor Performance", "Operational Efficiency", "Top Services", "High Due Patients", "High Revenue Patients", "Hospital Growth Trend"],
        }
        reports = []
        for category, names in categories.items():
            for name in names:
                slug = name.lower().replace("/", "").replace(" ", "-")
                reports.append({"category": category, "name": f"{name} Report", "route": "/reporting", "description": f"{category} report with filters, summary cards, print and export actions.", "permission": "reporting.view"})
        return ReportCatalogRead(categories=list(categories), reports=reports)

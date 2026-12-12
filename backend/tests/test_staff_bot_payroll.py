from types import SimpleNamespace
from uuid import uuid4

from app.models.hr import HRPayrollItem, HRPayrollRun
from app.modules.staff_bot.service import StaffBotService


class _ScalarResult:
    def __init__(self, rows):
        self.rows = rows

    def __iter__(self):
        return iter(self.rows)


class _PayrollDb:
    def __init__(self, runs, items):
        self.runs = runs
        self.items = items

    def scalars(self, statement):
        entity = statement.column_descriptions[0]["entity"]
        return _ScalarResult(self.runs if entity is HRPayrollRun else self.items)


def test_staff_bot_reports_payroll_exceptions_from_latest_run():
    branch_id = uuid4()
    run = HRPayrollRun(
        id=uuid4(),
        branch_id=branch_id,
        payroll_month="2026-12",
        status="calculated",
    )
    item = HRPayrollItem(
        id=uuid4(),
        payroll_run_id=run.id,
        payroll_month="2026-12",
        gross_salary=100,
        total_deductions=120,
        net_salary=-20,
        payment_status="unpaid",
    )
    service = StaffBotService.__new__(StaffBotService)
    service.db = _PayrollDb([run], [item])

    response = service._payroll_exception_summary(
        SimpleNamespace(branch_id=branch_id),
        SimpleNamespace(id=uuid4(), context={"filters": {"payroll_month": "2026-12"}}),
    )

    assert response.intent == "payroll_exceptions"
    assert response.used_database is True
    assert "3 exception(s)" in response.message
    assert {row.label: row.value for row in response.details}["Negative net salary"] == "1"
    assert {row.label: row.value for row in response.details}["Deductions above gross"] == "1"

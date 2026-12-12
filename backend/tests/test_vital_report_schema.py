import pytest
from pydantic import ValidationError

from app.schemas.appointment import VitalReportRequest
from app.modules.appointments.router import NursingAssessmentRequest


def test_m07_vital_report_formats_recorded_fields():
    report = VitalReportRequest(
        bp=" 120 / 80 ",
        pulse=72,
        spo2=98,
        triage_level="routine",
        temperature=36.8,
        respiratory_rate=16,
        weight=65.5,
        height=170,
        pain_score=2,
    )

    assert report.bp == "120/80"
    assert "BP: 120/80 mmHg" in report.as_text()
    assert "Triage: Routine" in report.as_text()
    assert "Abnormal flag: No" in report.as_text()


def test_m07_vital_report_allows_partial_or_empty_observations():
    assert VitalReportRequest().as_text() == "No vital values recorded | Abnormal flag: No"
    assert VitalReportRequest(pulse=72).as_text() == "Pulse: 72 bpm | Abnormal flag: No"


def test_m07_vital_report_flags_urgent_values():
    report = VitalReportRequest(bp="190/125", pulse=130, spo2=88, triage_level="urgent")

    assert report.abnormal_flag() is True
    assert "Abnormal flag: Yes" in report.as_text()


@pytest.mark.parametrize(
    "payload",
    [
        {"bp": "120-80", "pulse": 72, "triage_level": "routine"},
        {"bp": "500", "pulse": 72},
        {"bp": "120/80", "pulse": 10},
        {"bp": "120/80", "spo2": 101},
        {"bp": "120/80", "triage_level": "invalid"},
    ],
)
def test_m07_vital_report_rejects_invalid_ranges(payload):
    with pytest.raises(ValidationError):
        VitalReportRequest(**payload)


def test_nursing_assessment_keeps_legacy_text_payload_compatible():
    request = NursingAssessmentRequest(vital_signs="BP 120/80; pulse 72")

    assert request.vital_signs == "BP 120/80; pulse 72"

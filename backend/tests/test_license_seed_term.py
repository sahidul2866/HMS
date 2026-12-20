from datetime import UTC, datetime
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('hospital_license_tool', Path(__file__).resolve().parents[1] / 'scripts/hospital_license.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def test_seed_term_is_one_calendar_year():
    start = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
    assert tool.one_year_expiry(start) == datetime(2027, 12, 20, 12, 0, tzinfo=UTC)


def test_leap_day_seed_term_ends_february_28():
    assert tool.one_year_expiry(datetime(2028, 2, 29, tzinfo=UTC)) == datetime(2029, 2, 28, tzinfo=UTC)

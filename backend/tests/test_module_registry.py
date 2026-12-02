from app.core.module_registry import MODULE_CATALOG, get_module_definition
from app.modules.telemedicine.service import TelemedicineService


def test_blueprint_module_catalog_contains_all_49_modules():
    assert len(MODULE_CATALOG) == 49
    assert get_module_definition("M01").name.startswith("Platform Settings")
    assert get_module_definition("M21").dependencies == ("M01", "M02", "M03", "M08", "M09", "M10")


def test_telemedicine_uses_an_opaque_jitsi_room_url():
    patient_url, doctor_url = TelemedicineService._video_urls("ROOM-opaque-test")
    assert patient_url == doctor_url
    assert patient_url.startswith("https://meet.jit.si/ddt-hms-ROOM-opaque-test")

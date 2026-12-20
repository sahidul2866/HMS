import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.dependencies.diagnostic_integrations import require_pacs, require_lis_integration
from app.modules.radiology.pacs_service import OrthancPACSService


@pytest.mark.parametrize('flag,guard', [('pacs_enabled', require_pacs), ('lis_integration_enabled', require_lis_integration)])
def test_disabled_integrations_fail_before_handler(monkeypatch, flag, guard):
    monkeypatch.setattr(get_settings(), flag, False)
    app = FastAPI()
    @app.get('/integration', dependencies=[Depends(guard)])
    def integration():
        pytest.fail('Disabled integration handler executed')
    with TestClient(app) as client:
        with pytest.raises(AppException) as error:
            client.get('/integration')
    assert error.value.status_code == 503


def test_disabled_pacs_never_constructs_network_client(monkeypatch):
    monkeypatch.setattr(get_settings(), 'pacs_enabled', False)
    with pytest.raises(AppException):
        OrthancPACSService()


def test_manual_radiology_routes_have_no_pacs_dependency():
    from app.modules.radiology.router import router
    for route in router.routes:
        guards = [dependency.call for dependency in route.dependant.dependencies]
        if any(key in route.path for key in ['pacs/link', 'upload-dicom', '/viewer', '/simulator/', 'simulate-machine', '/integration/']):
            assert require_pacs in guards
        else:
            assert require_pacs not in guards

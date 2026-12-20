"""Hospital subscriptions: signature boundary, API coverage and real workflows."""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import Mock

import pytest
from route_helpers import api_routes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException, install_exception_handlers
from app.core.licensing import api_module, included_modules, SELLABLE_MODULES
from app.dependencies.licensing import enforce_request_license
from app.models.hospital_license import HospitalLicense
from app.modules.licensing.service import LicenseClaims, LicenseService


@pytest.fixture(scope='module')
def signing_keys():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return (
        key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode(),
        key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode(),
    )


@pytest.fixture
def licensed_settings(signing_keys):
    return SimpleNamespace(app_env='production', license_enforcement=False, hospital_id=str(uuid4()),
                           hospital_name='Test Hospital', license_public_key=signing_keys[1])


def signed_token(keys, settings, **changes):
    now = int(datetime.now(UTC).timestamp())
    data = dict(iss='mediprofit-licensing', aud='mediprofit-hospital', version=1,
                jti=str(uuid4()), hospital_id=settings.hospital_id, hospital_name='Test Hospital',
                modules=['M10', 'M08'], iat=now-10, nbf=now-10, exp=now+3600)
    data.update(changes)
    return jwt.encode(data, keys[0], algorithm='RS256')


def test_billing_opd_includes_essentials_but_no_unpurchased_departments():
    modules = included_modules(['M10', 'M08'])
    assert {'M01', 'M02', 'M03', 'M05', 'M06', 'M07', 'M08', 'M09', 'M10', 'M11'} <= modules
    assert not {'M12', 'M16', 'M18', 'M19', 'M29', 'M35', 'M46'} & modules
    assert 'M08' not in included_modules(['M10'])


@pytest.mark.parametrize('changes', [
    {'hospital_id': str(uuid4())}, {'exp': 1},
    {'nbf': int(datetime.now(UTC).timestamp())+3600},
    {'iat': int(datetime.now(UTC).timestamp())+3600},
    {'modules': ['M99']}, {'modules': ['M23']}, {'modules': []},
    {'modules': ['M10', 'M10']}, {'version': 2}, {'aud': 'other'}, {'iss': 'other'},
])
def test_invalid_claims_rejected(signing_keys, licensed_settings, changes):
    with pytest.raises(AppException):
        LicenseService(Mock(), licensed_settings).decode(signed_token(signing_keys, licensed_settings, **changes))


def test_signature_and_algorithm_cannot_be_forged(signing_keys, licensed_settings):
    service = LicenseService(Mock(), licensed_settings)
    token = signed_token(signing_keys, licensed_settings)
    header, payload, signature = token.split('.')
    with pytest.raises(AppException): service.decode(header+'.'+payload+'.'+signature[::-1])
    claims = jwt.decode(token, options={"verify_signature": False})
    with pytest.raises(AppException): service.decode(jwt.encode(claims, 'fake-secret', algorithm='HS256'))
    assert service.decode(token).modules == ['M08', 'M10']


def test_production_always_enforces_and_missing_license_denies(licensed_settings):
    db = Mock(); db.get.return_value = None
    service = LicenseService(db, licensed_settings)
    assert service.enforced
    with pytest.raises(AppException): service.assert_module('M10')
    assert service.status()['status'] == 'missing'
    licensed_settings.license_public_key = None
    assert service.status()['status'] == 'not_configured'


def test_database_tampering_fails_closed(signing_keys, licensed_settings):
    db = Mock(); db.get.return_value = SimpleNamespace(token='edited-license')
    service = LicenseService(db, licensed_settings)
    assert service.entitlement() == set()
    assert service.status()['status'] == 'invalid'


def test_expired_status_keeps_recovery_details_without_entitlements(signing_keys, licensed_settings):
    now = int(datetime.now(UTC).timestamp())
    db = Mock(); db.get.return_value = SimpleNamespace(
        token=signed_token(signing_keys, licensed_settings, iat=now-100, nbf=now-100, exp=now-1), activated_at=datetime.now(UTC))
    service = LicenseService(db, licensed_settings)
    assert service.status()['status'] == 'expired'
    assert service.status()['included_modules'] == []
    assert service.entitlement() == set()


def test_permissions_filter_does_not_bypass_for_superadmin(signing_keys, licensed_settings):
    db = Mock(); db.get.return_value = SimpleNamespace(token=signed_token(signing_keys, licensed_settings))
    permissions = {'billing.view', 'opd.view', 'pharmacy.view', 'ipd.view', 'settings.configuration.manage', 'patient.portal.view'}
    assert set(LicenseService(db, licensed_settings).filter_permissions(permissions)) == {'billing.view', 'opd.view', 'settings.configuration.manage'}


def test_all_existing_api_routes_have_a_module_or_recovery_assignment():
    from app.main import app
    prefix = get_settings().api_v1_prefix
    for route in api_routes(app):
        if not route.path.startswith(prefix+'/'): continue
        path = route.path[len(prefix):]
        if path.startswith(('/auth/', '/licensing/')): continue
        assert api_module(path) is not None, path
        assert enforce_request_license in [dependency.call for dependency in route.dependant.dependencies], path


def test_real_activation_renewal_and_stale_replacement(signing_keys, licensed_settings, monkeypatch):
    engine = create_engine('sqlite://')
    HospitalLicense.__table__.create(engine)
    monkeypatch.setattr('app.modules.audit.service.AuditService.log', lambda *a, **kw: None)
    with Session(engine) as db:
        service = LicenseService(db, licensed_settings)
        token = signed_token(signing_keys, licensed_settings)
        actor = SimpleNamespace(id=uuid4())
        assert service.activate(token, actor, {})['status'] == 'active'
        assert service.activate(token, actor, {})['status'] == 'active'
        with pytest.raises(AppException, match='newly issued'):
            service.activate(signed_token(signing_keys, licensed_settings, iat=jwt.decode(token, options={"verify_signature": False})["iat"]-1), actor, {})
        new = signed_token(signing_keys, licensed_settings, modules=['M19'], iat=int(datetime.now(UTC).timestamp())-1)
        assert service.activate(new, actor, {})['purchased_modules'] == ['M19']
        assert 'M10' not in service.entitlement()
    engine.dispose()


# PostgreSQL integration fixtures create a temporary schema in a dedicated test
# database; no hospital data is read or modified.
from test_opd_workflow_integration import database, db, seed


@pytest.fixture
def subscription(db, signing_keys, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, 'license_enforcement', True)
    monkeypatch.setattr(settings, 'hospital_id', str(uuid4()))
    monkeypatch.setattr(settings, 'license_public_key', signing_keys[1])
    actor, doctors, patient, slot = seed(db)
    LicenseService(db).activate(signed_token(signing_keys, settings), actor, {})
    return actor, doctors, patient, slot


def test_postgres_billing_opd_full_receipt_workflow(db, subscription):
    from app.models.billing import BillingItemConfig
    from app.modules.billing.service import BillingServiceManager
    from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate, BillingPaymentCreate
    from app.modules.opd.service import OPDService
    from app.schemas.encounter import OPDVisitCreate
    actor, doctors, patient, slot = subscription
    manager = BillingServiceManager(db)
    config = BillingItemConfig(branch_id=actor.branch_id, source_module='custom', source_entity_id=uuid4(),
                               service_code='LICENSED-BILL', service_name='Licensed consultation', unit_price=500)
    db.add(config); db.flush()
    invoice = manager.create_invoice(BillingInvoiceCreate(patient_id=patient.id, items=[BillingInvoiceItemCreate(billing_service_id=config.id, quantity=1)]), actor, {})
    result = manager.create_payment(invoice.id, BillingPaymentCreate(amount=500, payment_method='cash'), actor, {})
    assert result.paid_amount == 500 and result.due_amount == 0
    from test_opd_workflow_integration import visit
    current = visit(db, actor, doctors[0], patient, slot)
    assert current.patient_id == patient.id
    assert {'M08', 'M10'} <= LicenseService(db).entitlement()


def test_postgres_api_denial_and_recovery(db, subscription, monkeypatch):
    from app.main import app
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    actor, *_ = subscription
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: actor
    try:
        with TestClient(app, raise_server_exceptions=True) as client:
            for path in ['/pharmacy/medicines', '/ipd/admissions', '/laboratory/worklist', '/radiology/worklist',
                         '/accounting/accounts', '/hr/employees', '/lis/machines', '/portal/overview']:
                response = client.get('/api/v1'+path)
                assert response.status_code == 403, (path, response.text)
                assert response.json()['error']['code'] == 'module_not_licensed'
            assert client.get('/api/v1/licensing/status').status_code == 200
            availability = client.get('/api/v1/configuration/modules/availability').json()
            enabled = {m['module_code'] for m in availability if m['enabled']}
            assert {'M08', 'M10'} <= enabled
            assert 'M19' not in enabled
            response = client.post('/api/v1/configuration/modules/M19/request', json={'enabled': True, 'reason': 'Try to bypass purchase'})
            assert response.status_code == 403
            assert client.get('/api/v1/billing/settings').status_code == 200
            assert client.get('/api/v1/opd/visits').status_code == 200
            db.delete(db.get(HospitalLicense, 1)); db.commit()
            assert client.get('/api/v1/billing/settings').status_code == 403
            assert client.get('/api/v1/licensing/status').status_code == 200
            assert client.get('/api/v1/licensing/access').json() == {'modules': []}
    finally:
        app.dependency_overrides.clear(); app.dependency_overrides.update(original)


def test_postgres_every_unpurchased_route_rejects_before_handler(db, subscription):
    from app.main import app
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    actor, *_ = subscription
    allowed = LicenseService(db).entitlement()
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: actor
    checked = 0
    try:
        with TestClient(app) as client:
            for route in api_routes(app):
                prefix = get_settings().api_v1_prefix
                if not route.path.startswith(prefix+'/'): continue
                module = api_module(route.path[len(prefix):])
                required = (module,) if isinstance(module, str) else module
                if not required or any(code in allowed for code in required): continue
                import re
                url = re.sub(r'\{[^}]+\}', str(uuid4()), route.path)
                for method in route.methods - {'HEAD','OPTIONS'}:
                    response = client.request(method, url, json={})
                    assert response.status_code == 403, (method, url, response.text)
                    assert response.json()['error']['code'] == 'module_not_licensed', (method,url)
                    checked += 1
        assert checked > 150
    finally:
        app.dependency_overrides.clear(); app.dependency_overrides.update(original)


def test_postgres_queue_and_history_do_not_leak_unlicensed_data(db, subscription):
    from app.modules.queue.service import QueueService
    from app.modules.patients.service import PatientsService
    from app.models.notification import Notification
    from app.modules.notifications.service import NotificationsService
    actor, doctors, patient, slot = subscription
    queue = QueueService(db)
    assert 'pharmacy' not in queue.viewable_scopes(actor)
    assert 'opd' in queue.viewable_scopes(actor)
    with pytest.raises(AppException, match='subscription'):
        queue._assert_scope(actor, 'pharmacy', view_only=True)
    db.add(Notification(branch_id=actor.branch_id, recipient_user_id=actor.id, source_key='old-pharmacy', title='Old pharmacy task',
                        message='Old pharmacy details', category='pharmacy', module='pharmacy', priority='medium', status='unread', notification_type='task_assignment'))
    db.flush()
    from sqlalchemy import select
    assert not list(db.scalars(select(Notification).where(*NotificationsService(db)._base_query(actor))))
    history = PatientsService(db).get_clinical_history(patient.id, actor)
    assert history.ipd_admissions == [] and history.pharmacy_dispenses == []


def test_postgres_admin_activation_endpoint_rejects_forgery(db, subscription):
    from app.main import app
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    actor, *_ = subscription
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: actor
    old = LicenseService(db).current().token
    try:
        with TestClient(app) as client:
            assert client.post('/api/v1/licensing/activate', json={'token': 'forged' * 30}).status_code == 403
            assert LicenseService(db).current().token == old
            actor.direct_permissions = []; actor.roles = []
            assert client.post('/api/v1/licensing/activate', json={'token': old}).status_code == 403
    finally:
        app.dependency_overrides.clear(); app.dependency_overrides.update(original)


def test_migrated_postgres_license_and_receipt_with_database_triggers(signing_keys, monkeypatch):
    import os
    from sqlalchemy import text
    from sqlalchemy.engine import make_url
    from app.models.billing import BillingItemConfig
    from app.modules.billing.service import BillingServiceManager
    from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate, BillingPaymentCreate
    url = os.getenv('HMS_TEST_DATABASE_URL')
    if not url: pytest.skip('Requires an isolated migrated PostgreSQL test database')
    parsed = make_url(url)
    assert parsed.host in {'localhost', '127.0.0.1'} and 'test' in parsed.database
    engine = create_engine(url)
    settings = get_settings()
    monkeypatch.setattr(settings, 'license_enforcement', True)
    monkeypatch.setattr(settings, 'hospital_id', str(uuid4()))
    monkeypatch.setattr(settings, 'license_public_key', signing_keys[1])
    with engine.connect() as connection:
        from pathlib import Path
        from alembic.config import Config
        from alembic.script import ScriptDirectory
        config = Config()
        config.set_main_option('script_location', str(Path(__file__).resolve().parents[1]/'alembic'))
        assert connection.scalar(text('SELECT version_num FROM alembic_version')) == ScriptDirectory.from_config(config).get_current_head()
        transaction = connection.begin_nested()
        with Session(connection, expire_on_commit=False, join_transaction_mode='create_savepoint') as session:
            from app.models.branch import Branch
            from app.models.user import User
            from app.models.patient import Patient
            from app.models.permission import Permission
            from sqlalchemy import select
            branch = Branch(code='MIGRATION-' + uuid4().hex[:8], name='Migration Hospital')
            session.add(branch); session.flush()
            actor = User(branch_id=branch.id, username='migrated_' + uuid4().hex[:8], email=uuid4().hex+'@example.test', full_name='Migration admin', hashed_password='unused', direct_permissions=list(session.scalars(select(Permission))))
            from app.utils.seed_data import PERMISSION_CATALOG
            existing = {p.code for p in actor.direct_permissions}
            for code, module, action, description in PERMISSION_CATALOG:
                if code not in existing:
                    actor.direct_permissions.append(Permission(code=code, module=module, action=action))
            session.add(actor)
            session.add(Patient(branch_id=branch.id, patient_number='MIGRATION-'+uuid4().hex[:8], first_name='Test', last_name='Patient'))
            session.flush()
            LicenseService(session).activate(signed_token(signing_keys, settings), actor, {})
            from app.models.patient import Patient
            patient = session.scalar(__import__('sqlalchemy').select(Patient).where(Patient.branch_id == actor.branch_id))
            config = BillingItemConfig(branch_id=actor.branch_id, source_module='custom', source_entity_id=uuid4(), service_code='MIGRATED-LICENSE', service_name='Subscription workflow', unit_price=500)
            session.add(config); session.flush()
            manager = BillingServiceManager(session)
            invoice = manager.create_invoice(BillingInvoiceCreate(patient_id=patient.id, items=[BillingInvoiceItemCreate(billing_service_id=config.id, quantity=1)]), actor, {})
            result = manager.create_payment(invoice.id, BillingPaymentCreate(amount=500, payment_method='cash'), actor, {})
            assert result.paid_amount == 500 and result.due_amount == 0
        transaction.rollback()
        connection.rollback()
    engine.dispose()


def test_invalid_verification_key_fails_closed(signing_keys, licensed_settings):
    token = signed_token(signing_keys, licensed_settings)
    licensed_settings.license_public_key = 'misconfigured-key'
    db = Mock(); db.get.return_value = SimpleNamespace(token=token)
    assert LicenseService(db, licensed_settings).entitlement() == set()


def test_postgres_prescribing_catalogs_are_included_without_pharmacy(db, subscription):
    from app.main import app
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    actor, *_ = subscription
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: actor
    try:
        with TestClient(app) as client:
            for url in ['/pharmacy/prescribing-catalog','/pharmacy/prescribing-investigations','/diagnostics/settings']:
                response = client.get('/api/v1'+url)
                assert response.status_code == 200, (url,response.text)
            assert client.get('/api/v1/pharmacy/medicines').status_code == 403
            assert client.get('/api/v1/licensing/access').headers['cache-control'] == 'no-store'
            assert client.get('/api/v1/configuration/modules/availability').headers['cache-control'] == 'no-store'
    finally:
        app.dependency_overrides.clear(); app.dependency_overrides.update(original)


def test_postgres_opd_prescription_does_not_open_unpurchased_worklists(db, subscription):
    from app.modules.opd.service import OPDService
    from app.schemas.encounter import OPDVisitOrderCreate, OPDVisitConsultationUpdate
    from app.models.encounter import OPDVisitOrder
    from app.models.laboratory import LabOrder
    from app.models.radiology import RadiologyOrder
    from app.models.queue import QueueToken
    from sqlalchemy import select, func
    from test_opd_workflow_integration import visit
    actor, doctors, patient, slot = subscription
    current = visit(db, actor, doctors[0], patient, slot)
    service = OPDService(db)
    for name, area in [('External CBC', 'laboratory'), ('External Xray', 'radiology')]:
        service.create_order(current.id, OPDVisitOrderCreate(order_type='investigation', service_area=area, item_name=name, quantity=1), actor, {})
    service.create_order(current.id, OPDVisitOrderCreate(order_type='prescription', item_name='External medicine', quantity=1), actor, {})
    current.status = 'in_consultation'; db.flush()
    signed = service.finalize_prescription(current.id, OPDVisitConsultationUpdate(final_diagnosis='Test diagnosis'), doctors[0], {})
    assert signed.status == 'prescribed'
    assert db.scalar(select(func.count()).select_from(LabOrder)) == 0
    assert db.scalar(select(func.count()).select_from(RadiologyOrder)) == 0
    assert db.scalar(select(func.count()).select_from(QueueToken).where(QueueToken.queue_scope == 'pharmacy')) == 0
    assert db.scalar(select(func.count()).select_from(OPDVisitOrder).where(OPDVisitOrder.visit_id == current.id)) == 3


def test_postgres_configuration_is_limited_to_purchased_modules(db, subscription):
    from app.modules.configuration.service import ConfigurationService
    from app.schemas.configuration import ConfigurationProfileCreate
    actor, *_ = subscription
    configuration = ConfigurationService(db)
    assert 'invoice_layout' in configuration._allowed_profile_types(actor)
    assert 'prescription_layout' in configuration._allowed_profile_types(actor)
    with pytest.raises(AppException):
        configuration.create_profile(ConfigurationProfileCreate(profile_type='patient_portal_settings', code='NOT-LICENSED', name='Not licensed'), actor)


def test_postgres_overview_does_not_leak_unlicensed_department_totals(db, subscription):
    from app.modules.reporting.service import ReportingService
    actor, *_ = subscription
    data = {'kpis': [{'title': 'Lab Tests Today', 'value': 777}, {'title': 'Pending Bills', 'value': 12}, {'title': 'Admitted Patients', 'value': 888}],
            'alerts': [{'title': 'Emergency load', 'message': 'Private old ER activity'}],
            'patient_analytics': {'opd_vs_ipd': [{'label': 'OPD', 'value': 3}, {'label': 'IPD', 'value': 888}]},
            'bed_analytics': {'occupied': 888}, 'hr_analytics': {'payroll': 999}, 'emergency_analytics': {'today': 777},
            'lab_radiology_analytics': {'lab_today': 777}, 'pharmacy_inventory_analytics': {'inventory_value': 999},
            'activity_feed': [{'text': 'Old restricted activity'}], 'report_shortcuts': [{'route': '/pharmacy'}]}
    ReportingService(db)._filter_licensed_dashboard(data)
    assert data['kpis'] == [{'title': 'Pending Bills', 'value': 12}]
    assert data['patient_analytics']['opd_vs_ipd'] == [{'label': 'OPD', 'value': 3}]
    assert data['bed_analytics'] == data['hr_analytics'] == data['emergency_analytics'] == {}
    assert data['alerts'] == data['activity_feed'] == data['report_shortcuts'] == []


def test_vendor_grants_are_signed_bound_revisioned_and_revocable(db, subscription, signing_keys):
    from app.main import app
    from app.core.database import get_db
    from app.models.hospital_license import HospitalLicense
    actor, *_ = subscription
    settings=get_settings()
    original=app.dependency_overrides.copy()
    app.dependency_overrides[get_db]=lambda:db
    existing=LicenseService(db).current()
    prior=jwt.decode(existing.token, options={"verify_signature": False})
    issued=int(datetime.now(UTC).timestamp())
    first=signed_token(signing_keys,settings,iat=issued,revision=20,modules=['M16','M18'])
    second=signed_token(signing_keys,settings,iat=issued,revision=21,modules=['M10'])
    suspended=signed_token(signing_keys,settings,iat=issued,revision=22,modules=[],status='suspended')
    try:
        with TestClient(app) as client:
            assert client.post('/api/v1/licensing/vendor/activate',json={'token':'forged'*30}).status_code == 403
            assert client.post('/api/v1/licensing/vendor/activate',json={'token':first}).status_code == 200
            assert 'M16' in LicenseService(db).entitlement() and 'M08' not in LicenseService(db).entitlement()
            assert client.post('/api/v1/licensing/vendor/activate',json={'token':second}).status_code == 200
            assert 'M10' in LicenseService(db).entitlement() and 'M16' not in LicenseService(db).entitlement()
            assert client.post('/api/v1/licensing/vendor/activate',json={'token':first}).status_code == 409
            assert client.post('/api/v1/licensing/vendor/activate',json={'token':suspended}).status_code == 200
            assert LicenseService(db).status()['status'] == 'suspended'
            assert LicenseService(db).entitlement() == set()
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(original)


@pytest.mark.parametrize('selected', [['M10'],['M08'],['M16'],['M18'],['M16','M18'],['M19'],['M08','M10'],['M10','M16','M18'],['M08','M10','M16','M18']])
def test_supported_module_combinations_have_required_infrastructure(selected):
    from app.core.licensing import MODULE_INCLUSIONS
    modules=included_modules(selected)
    assert set(selected)<=modules
    assert {'M01','M02','M03'}<=modules
    assert all(MODULE_INCLUSIONS.get(code,set())<=modules for code in modules)
    if 'M08' not in selected and not set(selected)&{'M09','M21'}:
        assert 'M08' not in modules
    if not set(selected)&{'M10','M12','M21','M29','M35','M36','M38','M40'}:
        assert 'M10' not in modules

import json
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import select, func

from app.core.config import get_settings
from app.core.security import verify_password
from app.models.branch import Branch
from app.models.user import User
from app.models.patient import Patient
from app.models.pharmacy import PharmacyInvestigationSetting
from app.models.doctor_room import DoctorRoom
from app.models.billing import BillingInvoice, BillingItemConfig
from app.models.configuration import ConfigurationProfile
from app.scripts.provision_hospital import provision
from test_opd_workflow_integration import database, db


@pytest.fixture
def profile(monkeypatch):
    data = json.loads((Path(__file__).resolve().parents[2]/'deployment/hospitals/saveon.json').read_text())
    monkeypatch.setattr(get_settings(), 'hospital_id', data['hospital_id'])
    monkeypatch.setattr(get_settings(), 'license_enforcement', False)
    return data


def test_saveon_seed_is_idempotent_and_has_no_demo_transactions(db, profile):
    first = provision(db, profile, admin_email='admin@saveon.example', admin_password='Setup-Test-Password-123')
    actor = db.scalar(select(User).where(User.username == 'saveon_admin'))
    assert verify_password('Setup-Test-Password-123', actor.hashed_password)
    assert actor.must_reset_password
    original_hash = actor.hashed_password
    second = provision(db, profile, admin_email='admin@saveon.example', admin_password='Another-Password-123')
    assert first == second
    assert actor.hashed_password == original_hash
    assert db.scalar(select(func.count()).select_from(Branch)) == 1
    assert db.scalar(select(func.count()).select_from(User)) == 1
    assert db.scalar(select(func.count()).select_from(Patient)) == 0
    assert db.scalar(select(func.count()).select_from(BillingInvoice)) == 0
    assert db.scalar(select(func.count()).select_from(BillingItemConfig)) == 44
    assert db.scalar(select(func.count()).select_from(PharmacyInvestigationSetting)) == 336
    assert db.scalar(select(func.count()).select_from(DoctorRoom)) == 3
    profiles = {row.profile_type: row for row in db.scalars(select(ConfigurationProfile))}
    assert len(profiles['hospital_directory'].payload['doctors']) == 17
    for kind in ('invoice_layout', 'prescription_layout'):
        assert profiles[kind].payload['hospital_address'] == profile['branding']['address']


def test_existing_saveon_install_gets_catalog_once(db, profile):
    old_profile = {k: v for k, v in profile.items() if k != 'directory_import'}
    provision(db, old_profile, admin_email='admin@saveon.example', admin_password='Setup-Test-Password-123')
    assert db.scalar(select(func.count()).select_from(BillingItemConfig)) == 0
    provision(db, profile, admin_email='admin@saveon.example')
    item = db.scalar(select(PharmacyInvestigationSetting).where(PharmacyInvestigationSetting.code == 'SO-LAB-CBC'))
    assert not item.is_active
    item.code, item.test_name, item.fee = 'LOCAL-CBC', 'Hospital CBC', 525
    db.commit()
    provision(db, profile, admin_email='admin@saveon.example')
    assert db.scalar(select(func.count()).select_from(PharmacyInvestigationSetting)) == 336
    assert item.fee == 525 and item.code == 'LOCAL-CBC'


def test_saveon_seed_requires_confirmed_password_and_hospital_identity(db, profile, monkeypatch):
    with pytest.raises(ValueError, match='password'):
        provision(db, profile, admin_email='admin@saveon.example')
    db.rollback()
    monkeypatch.setattr(get_settings(), 'hospital_id', str(uuid4()))
    with pytest.raises(ValueError, match='HOSPITAL_ID'):
        provision(db, profile, admin_email='admin@saveon.example', admin_password='Setup-Test-Password-123')


def test_saveon_production_seed_requires_license(db, profile, monkeypatch):
    monkeypatch.setattr(get_settings(), 'license_enforcement', True)
    with pytest.raises(ValueError, match='license'):
        provision(db, profile, admin_email='admin@saveon.example', admin_password='Setup-Test-Password-123')
    assert db.scalar(select(func.count()).select_from(User)) == 0


from test_hospital_licensing import signing_keys, signed_token


def test_expired_existing_license_allows_restart_for_recovery(db, profile, monkeypatch, signing_keys):
    import jwt
    from datetime import UTC, datetime
    from app.modules.licensing.service import LicenseService
    settings = get_settings()
    monkeypatch.setattr(settings, 'license_enforcement', True)
    monkeypatch.setattr(settings, 'license_public_key', signing_keys[1])
    token = signed_token(signing_keys, settings, modules=profile['purchased_modules'])
    provision(db, profile, admin_email='admin@saveon.example', admin_password='Setup-Test-Password-123', license_token=token)
    claims = jwt.decode(token, options={"verify_signature": False})
    now = int(datetime.now(UTC).timestamp())
    claims.update(iat=now-100, nbf=now-100, exp=now-1)
    expired = jwt.encode(claims, signing_keys[0], algorithm='RS256')
    LicenseService(db).current().token = expired; db.commit()
    result = provision(db, profile, admin_email='admin@saveon.example', license_token=expired)
    assert result['modules'] == sorted(profile['purchased_modules'])
    assert LicenseService(db).status()['status'] == 'expired'
    assert LicenseService(db).entitlement() == set()


def test_vendor_changes_survive_redeploy_with_original_environment_token(db, profile, monkeypatch, signing_keys):
    from app.modules.licensing.service import LicenseService
    settings = get_settings()
    monkeypatch.setattr(settings, 'license_enforcement', True)
    monkeypatch.setattr(settings, 'license_public_key', signing_keys[1])
    original = signed_token(signing_keys, settings, modules=profile['purchased_modules'])
    provision(db, profile, admin_email='admin@saveon.example', admin_password='Setup-Test-Password-123', license_token=original)
    import jwt
    issued = jwt.decode(original, options={"verify_signature": False})['iat']
    revoked = signed_token(signing_keys, settings, modules=['M16'], iat=issued, revision=2)
    LicenseService(db).activate(revoked, None, {})
    provision(db, profile, admin_email='admin@saveon.example', license_token=original)
    assert LicenseService(db).current().token == revoked
    assert 'M10' not in LicenseService(db).entitlement()
    suspended = signed_token(signing_keys, settings, modules=[], status='suspended', iat=issued, revision=3)
    LicenseService(db).activate(suspended, None, {})
    provision(db, profile, admin_email='admin@saveon.example', license_token=original)
    assert LicenseService(db).status()['status'] == 'suspended'
    assert LicenseService(db).entitlement() == set()

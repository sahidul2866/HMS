"""Idempotent production hospital setup. Never creates demo clinical/financial rows."""
import argparse
import json
import os
from pathlib import Path
from uuid import UUID, NAMESPACE_DNS, uuid5
from decimal import Decimal

from sqlalchemy import select, text

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.security import get_password_hash
from app.models.branch import Branch
from app.models.department import Department
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.models.configuration import ConfigurationProfile
from app.models.billing import BillingItemConfig, BillingType
from app.modules.licensing.service import LicenseService
from app.utils.seed_data import PERMISSION_CATALOG, ROLE_CATALOG, ROLE_FLAGS

# Role definitions are shared metadata; licensed permissions still determine
# actual access. Visiting physician accounts are imported from the hospital directory.
ROLE_CODES = tuple(ROLE_CATALOG)


def provision(db, profile, *, admin_email, admin_username='saveon_admin', admin_password=None, license_token=None):
    settings = get_settings()
    hospital_id = UUID(profile['hospital_id'])
    if not settings.hospital_id or UUID(settings.hospital_id) != hospital_id:
        raise ValueError('HOSPITAL_ID must match the selected hospital profile')
    from app.core.licensing import SELLABLE_MODULES
    selected_modules = set(profile['purchased_modules'])
    if not selected_modules or selected_modules - SELLABLE_MODULES:
        raise ValueError('Hospital profile must select implemented modules')
    if db.bind.dialect.name == 'postgresql':
        db.execute(text('SELECT pg_advisory_xact_lock(720191284252)'))
    licensing = LicenseService(db)
    activate_token = False
    current = licensing.current() if licensing.enforced or license_token else None
    if current:
        # The installed vendor grant is authoritative across redeployments.
        installed = licensing.decode(current.token, check_dates=False)
        if license_token:
            supplied = licensing.decode(license_token, check_dates=False)
            if (supplied.iat, supplied.revision) > (installed.iat, installed.revision):
                licensing.decode(license_token)  # replacements must be active now
                activate_token = True
    elif license_token:
        claims = licensing.decode(license_token)
        if set(claims.modules) != selected_modules:
            raise ValueError('Vendor license must match the selected hospital package')
        activate_token = True
    elif licensing.enforced:
        raise ValueError('Provide a valid hospital package license before production provisioning')

    branding = profile['branding']
    if not branding.get('name') or not branding.get('address'):
        raise ValueError('Hospital name and address are required')
    branch = db.scalar(select(Branch).where(Branch.code == profile['branch_code']))
    if not branch:
        if db.scalar(select(Branch.id).limit(1)):
            raise ValueError('Hospital setup requires a dedicated database; another branch already exists')
        branch = Branch(code=profile['branch_code'], name=branding['name'], address=branding['address'])
        db.add(branch); db.flush()

    actor = db.scalar(select(User).where(User.username == admin_username))
    if actor and (actor.branch_id != branch.id or actor.email.lower() != admin_email.lower()):
        raise ValueError('The administrator username already belongs to a different account')
    if not actor and (not admin_password or len(admin_password) < 12):
        raise ValueError('Initial administrator password must contain at least 12 characters')

    permissions = {item.code: item for item in db.scalars(select(Permission))}
    for code, module, action, description in PERMISSION_CATALOG:
        if code not in permissions:
            item = Permission(code=code, module=module, action=action, description=description)
            db.add(item); permissions[code] = item
    db.flush()
    roles = {}
    for code in ROLE_CODES:
        if code not in ROLE_CATALOG: continue
        role = db.scalar(select(Role).where(Role.code == code))
        if not role:
            role = Role(code=code, name=code.replace('_', ' ').title(),
                        permissions=[permissions[p] for p in ROLE_CATALOG[code] if p in permissions],
                        is_doctor_role=ROLE_FLAGS.get(code, {}).get('is_doctor_role', False),
                        is_referral_role=ROLE_FLAGS.get(code, {}).get('is_referral_role', False))
            db.add(role)
        roles[code] = role
    departments = {}
    for item in profile['departments']:
        department = db.scalar(select(Department).where(Department.code == item['code']))
        if department and department.branch_id != branch.id:
            raise ValueError('Department code belongs to another branch')
        if not department:
            department = Department(branch_id=branch.id, code=item['code'], name=item['name'])
            db.add(department)
        departments[item['code']] = department
    db.flush()
    if not actor:
        actor = User(branch_id=branch.id, username=admin_username, email=admin_email,
                     full_name=branding['name']+' Administrator', hashed_password=get_password_hash(admin_password),
                     must_reset_password=True, roles=[roles['SUPER_ADMIN']])
        db.add(actor); db.flush()
    # Never reset an existing administrator password, roles, catalog prices or
    # operator-edited branding during a deployment retry.
    for kind in ('invoice_layout', 'prescription_layout'):
        code = 'SAVEON-'+kind.upper()
        if not db.scalar(select(ConfigurationProfile.id).where(ConfigurationProfile.branch_id == branch.id, ConfigurationProfile.code == code)):
            db.add(ConfigurationProfile(branch_id=branch.id, profile_type=kind, code=code,
                       name=branding['name']+' '+kind.replace('_',' '), scope='hospital', is_default=True,
                       payload={'hospital_name':branding['name'], 'hospital_name_bn':branding.get('nameBn',''),
                                'hospital_address':branding['address'], 'hospital_phone':', '.join(branding.get('phones',[])),
                                'logo_url':branding.get('logoUrl'), 'hospital_directions':branding.get('directions','')},
                       created_by=actor.id, updated_by=actor.id))
    billing_type = db.scalar(select(BillingType).where(BillingType.branch_id == branch.id, BillingType.name == 'OPD & Consultation'))
    if not billing_type:
        billing_type = BillingType(branch_id=branch.id, code='SAVEON-OPD', name='OPD & Consultation', department='OPD', created_by=actor.id, updated_by=actor.id)
        db.add(billing_type); db.flush()
    if profile.get('doctors'):
        raise ValueError('Doctor onboarding requires confirmed credentials and schedules; use the approved staff onboarding workflow')
    for item in profile.get('billing_services', []):
        amount = Decimal(str(item['unit_price']))
        if not amount.is_finite() or amount <= 0:
            raise ValueError('Confirmed billing services must have a positive price')
        if not db.scalar(select(BillingItemConfig.id).where(BillingItemConfig.branch_id == branch.id, BillingItemConfig.service_code == item['code'])):
            db.add(BillingItemConfig(branch_id=branch.id, billing_type_id=billing_type.id, source_module='custom',
                       source_entity_id=uuid5(NAMESPACE_DNS,str(hospital_id)+':service:'+item['code']),
                       service_code=item['code'], service_name=item['name'], unit_price=amount,
                       doctor_share_percentage=Decimal(str(item.get('doctor_share_percentage',0))),
                       created_by=actor.id, updated_by=actor.id))
    db.flush()
    # Install this branch's reference data once, in the same transaction as setup.
    # A later restart must never recreate renamed tests or undo a staff edit.
    if profile.get('directory_import') == 'saveon-2026-12':
        from app.scripts.import_saveon_directory import DATA, import_directory, sync_directory_doctors, supplement_photo_data
        from app.schemas.configuration import HospitalDirectory
        source = json.loads((DATA / 'saveon.json').read_text(encoding='utf-8'))
        if str(hospital_id) != source['hospital_id'] or branch.code != source['branch_code']:
            raise ValueError('Directory does not match the selected hospital and branch')
        if not db.scalar(select(ConfigurationProfile.id).where(
            ConfigurationProfile.branch_id == branch.id,
            ConfigurationProfile.profile_type == 'hospital_directory',
        )):
            import_directory(db, branch)
        # Older deployments already have a directory but no operational doctors.
        directory = db.scalar(select(ConfigurationProfile).where(
            ConfigurationProfile.branch_id == branch.id,
            ConfigurationProfile.profile_type == 'hospital_directory',
        ))
        sync_directory_doctors(db, branch, HospitalDirectory.model_validate(directory.payload))
        supplement_photo_data(db, branch)
    if activate_token:
        licensing.activate(license_token, actor, {})  # commits setup and activation atomically
    else:
        db.commit()
    return {'hospital_id':str(hospital_id), 'branch_id':str(branch.id), 'administrator':admin_username,
            'modules':sorted(selected_modules), 'billing_services':len(profile.get('billing_services',[]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, required=True)
    args = parser.parse_args()
    email = os.environ.get('HMS_ADMIN_EMAIL','').strip()
    if not email: parser.error('HMS_ADMIN_EMAIL is required')
    token = os.environ.get('HMS_LICENSE_TOKEN')
    if os.environ.get('HMS_LICENSE_FILE'):
        token = Path(os.environ['HMS_LICENSE_FILE']).read_text().strip()
    from app.core.database import SessionLocal
    with SessionLocal() as db:
        try:
            result = provision(db, json.loads(args.profile.read_text()), admin_email=email,
                         admin_username=os.environ.get('HMS_ADMIN_USERNAME','saveon_admin'),
                         admin_password=os.environ.get('HMS_ADMIN_PASSWORD'), license_token=token)
            print(json.dumps(result))
        except Exception:
            db.rollback()
            raise


if __name__ == '__main__':
    main()

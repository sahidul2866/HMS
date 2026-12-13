from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from jose import JOSEError, jwt
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from sqlalchemy import select, text

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.licensing import SELLABLE_MODULES, included_modules, permission_module
from app.models.hospital_license import HospitalLicense


class LicenseClaims(BaseModel):
    model_config = ConfigDict(extra='forbid')
    iss: str = 'mediprofit-licensing'
    aud: str = 'mediprofit-hospital'
    version: int = 1
    jti: UUID
    hospital_id: UUID
    hospital_name: str = Field(min_length=1, max_length=150)
    modules: list[str] = Field(default_factory=list, max_length=49)
    status: Literal['active', 'suspended'] = 'active'
    revision: int = Field(default=1, ge=1)
    iat: int = Field(gt=0)
    nbf: int = Field(gt=0)
    exp: int = Field(gt=0)

    @field_validator('modules')
    @classmethod
    def modules_valid(cls, value):
        if len(set(value)) != len(value) or set(value) - SELLABLE_MODULES:
            raise ValueError('Unknown, duplicate or unimplemented modules')
        return sorted(value)

    @model_validator(mode='after')
    def dates_valid(self):
        if self.version != 1 or self.iss != 'mediprofit-licensing' or self.aud != 'mediprofit-hospital':
            raise ValueError('Unsupported license format')
        if self.status == 'active' and not self.modules:
            raise ValueError('An active subscription must select at least one module')
        if self.exp <= self.nbf or self.iat > self.exp:
            raise ValueError('Invalid license validity interval')
        return self


class LicenseService:
    def __init__(self, db, settings=None):
        self.db = db
        self.settings = settings or get_settings()

    @property
    def enforced(self):
        # A development switch can never disable enforcement in production.
        return self.settings.app_env == 'production' or self.settings.license_enforcement

    def decode(self, token, *, check_dates=True):
        if not self.settings.hospital_id or not self.settings.license_public_key:
            raise AppException(403, 'license_not_configured', 'Hospital ID and vendor verification key must be configured')
        try:
            key = self.settings.license_public_key.replace('\\n', '\n')
            data = jwt.decode(token, key, algorithms=['RS256'], audience='mediprofit-hospital',
                              issuer='mediprofit-licensing', options={
                                  'verify_exp': check_dates, 'verify_nbf': check_dates,
                                  'require_exp': check_dates, 'require_iat': True, 'require_nbf': check_dates,
                                  'require_aud': True, 'require_iss': True, 'require_jti': True,
                              })
            claims = LicenseClaims.model_validate(data)
            if claims.hospital_id != UUID(self.settings.hospital_id):
                raise AppException(403, 'license_hospital_mismatch', 'This license was issued to another hospital')
            now = int(datetime.now(UTC).timestamp())
            if check_dates and (claims.iat > now or not claims.nbf <= now < claims.exp):
                raise ValueError('License is outside its validity interval')
            return claims
        except AppException:
            raise
        except (JOSEError, ValidationError, ValueError, TypeError) as exc:
            raise AppException(403, 'license_invalid', 'License signature, contents or validity dates are invalid') from exc

    def current(self):
        return self.db.get(HospitalLicense, 1)

    def entitlement(self):
        if not self.enforced:
            return set(SELLABLE_MODULES)
        row = self.current()
        if not row:
            return set()
        try:
            claims = self.decode(row.token)
            return included_modules(claims.modules) if claims.status == 'active' else set()
        except AppException:
            return set()

    def assert_module(self, module):
        if not self.enforced:
            return
        allowed = self.entitlement()
        required = (module,) if isinstance(module, str) else module
        if not any(code in allowed for code in required):
            raise AppException(403, 'module_not_licensed', 'This module is not included in an active hospital subscription')

    def filter_permissions(self, permissions):
        if not self.enforced:
            return sorted(permissions)
        allowed = self.entitlement()
        def permitted(permission):
            module = permission_module(permission)
            if module is None: return True
            required = (module,) if isinstance(module, str) else module
            return any(code in allowed for code in required)
        return sorted(p for p in permissions if permitted(p))

    def status(self):
        result = dict(enforced=self.enforced, hospital_id=self.settings.hospital_id,
                      hospital_name=self.settings.hospital_name, status='missing',
                      license_id=None, purchased_modules=[], included_modules=[],
                      starts_at=None, expires_at=None, activated_at=None)
        if not self.enforced:
            result.update(status='development', included_modules=sorted(SELLABLE_MODULES))
            return result
        if not self.settings.hospital_id or not self.settings.license_public_key:
            result['status'] = 'not_configured'
            return result
        row = self.current()
        if not row:
            return result
        try:
            claims = self.decode(row.token, check_dates=False)
            now = int(datetime.now(UTC).timestamp())
            state = 'expired' if claims.exp <= now else 'scheduled' if claims.nbf > now or claims.iat > now else claims.status
            result.update(status=state, license_id=str(claims.jti), hospital_name=claims.hospital_name,
                          purchased_modules=claims.modules, included_modules=sorted(included_modules(claims.modules)) if state == 'active' else [],
                          starts_at=datetime.fromtimestamp(claims.nbf, UTC), expires_at=datetime.fromtimestamp(claims.exp, UTC), activated_at=row.activated_at)
        except AppException:
            result['status'] = 'invalid'
        return result

    def activate(self, token, actor, context):
        claims = self.decode(token)
        # Serialize initial INSERT as well as renewals; row locks alone cannot
        # protect the first activation when the singleton does not exist yet.
        if self.db.bind.dialect.name == 'postgresql':
            self.db.execute(text('SELECT pg_advisory_xact_lock(720191284251)'))
        row = self.db.scalar(select(HospitalLicense).where(HospitalLicense.id == 1).with_for_update())
        issued = datetime.fromtimestamp(claims.iat, UTC)
        if row:
            prior = row.issued_at.replace(tzinfo=UTC) if row.issued_at.tzinfo is None else row.issued_at
            if row.token == token:
                return self.status()
            try:
                previous_revision = self.decode(row.token, check_dates=False).revision
            except AppException:
                previous_revision = 0
            if issued < prior or (issued == prior and claims.revision <= previous_revision):
                raise AppException(409, 'license_stale', 'Use a newly issued license; older licenses cannot replace the current subscription')
        else:
            row = HospitalLicense(id=1)
            self.db.add(row)
        row.token = token
        row.issued_at = issued
        row.activated_at = datetime.now(UTC)
        row.activated_by = actor.id if actor is not None else UUID(int=0)
        from app.modules.audit.service import AuditService
        AuditService(self.db).log(actor.id if actor is not None else None, 'license.activated', 'licensing', 'hospital_license', str(claims.jti),
                                  {'hospital_id': str(claims.hospital_id), 'modules': claims.modules, 'expires_at': claims.exp, 'status': claims.status, 'revision': claims.revision, 'authority': 'vendor_signature' if actor is None else 'hospital_admin'}, context)
        self.db.commit()
        return self.status()

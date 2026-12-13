from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.module_registry import MODULE_CATALOG
from app.core.licensing import SELLABLE_MODULES, included_modules
from app.dependencies.auth import get_current_user, get_request_context
from app.dependencies.permissions import require_permissions
from app.modules.licensing.service import LicenseService

def no_license_cache(response: Response):
    response.headers['Cache-Control'] = 'no-store'


router = APIRouter(prefix='/licensing', tags=['Hospital subscription'], dependencies=[Depends(no_license_cache)])


class LicenseActivation(BaseModel):
    token: str = Field(min_length=100, max_length=20000)


@router.get('/status')
def license_status(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return LicenseService(db).status()


@router.get('/catalog')
def license_catalog(user=Depends(get_current_user)):
    return [{'code': m.code, 'name': m.name, 'included_modules': sorted(included_modules([m.code])),
             'available': m.code in SELLABLE_MODULES} for m in MODULE_CATALOG]


@router.post('/activate', dependencies=[Depends(require_permissions('settings.configuration.manage'))])
def activate_license(payload: LicenseActivation, user=Depends(get_current_user), context=Depends(get_request_context), db: Session = Depends(get_db)):
    return LicenseService(db).activate(payload.token.strip(), user, context)


@router.get('/access')
def license_access(db: Session = Depends(get_db)):
    # Public portal clients need the same entitlement decision before login.
    # This response contains no license token, hospital identity or patient data.
    return {'modules': sorted(LicenseService(db).entitlement())}


@router.post('/vendor/activate')
def vendor_activate_license(payload: LicenseActivation, context=Depends(get_request_context), db: Session = Depends(get_db)):
    # The vendor's RS256 signature is the authority. No hospital role or API
    # flag can mint a grant. Hospital binding and replay checks still apply.
    return LicenseService(db).activate(payload.token.strip(), None, context)

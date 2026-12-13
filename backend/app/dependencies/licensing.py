from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppException
from app.core.licensing import api_module
from app.modules.licensing.service import LicenseService


RECOVERY_PATHS = {'/configuration/modules/availability'}


def enforce_request_license(request: Request, db: Session = Depends(get_db)):
    path = request.url.path.removeprefix(get_settings().api_v1_prefix).rstrip('/') or '/'
    # Authentication and recovery remain usable after expiry. Hospital admins
    # cannot grant entitlements: activation only accepts vendor-signed tokens.
    if path == '/auth' or path.startswith('/auth/') or path == '/licensing' or path.startswith('/licensing/') or path in RECOVERY_PATHS:
        return
    service = LicenseService(db)
    if not service.enforced:
        return
    module = api_module(path, request.method)
    if module is None:
        raise AppException(403, 'license_route_unassigned', 'This feature has no licensed module assignment')
    service.assert_module(module)

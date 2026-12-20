"""Deployment capabilities, independent of purchased manual diagnostics modules."""
from app.core.config import get_settings
from app.core.exceptions import AppException


def require_pacs():
    if not get_settings().pacs_enabled:
        raise AppException(503, 'pacs_disabled', 'PACS integration is disabled for this deployment')


def require_lis_integration():
    if not get_settings().lis_integration_enabled:
        raise AppException(503, 'lis_integration_disabled', 'LIS machine integration is disabled for this deployment')

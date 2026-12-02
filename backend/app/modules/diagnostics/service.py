"""Diagnostics service boundary.

Investigation settings and orders currently share the pharmacy investigation
tables and business rules.  Keeping that compatibility behind a diagnostics
facade prevents the diagnostics router from importing a pharmacy service
directly, while allowing the storage model to be separated later without an
API change.
"""

from app.modules.pharmacy.service import PharmacyService


class DiagnosticsService(PharmacyService):
    """Compatibility facade for diagnostic investigation workflows."""


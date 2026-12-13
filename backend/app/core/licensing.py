"""Commercial entitlements for one isolated hospital deployment."""

# Essentials are included with every subscription. Selling a module must not
# accidentally sell every optional department it can integrate with.
ESSENTIAL_MODULES = frozenset({'M01', 'M02', 'M03', 'M04', 'M13', 'M14'})
MODULE_INCLUSIONS = {
    'M05': {'M06'},
    'M07': {'M05', 'M08'},
    'M09': {'M08'},
    'M08': {'M05', 'M06', 'M07', 'M09'},
    'M10': {'M11', 'M06'},
    'M11': {'M10'},
    'M12': {'M10'},
    'M19': {'M06'},
    'M20': {'M05'},
    'M21': {'M08', 'M10'},
    'M22': {'M06', 'M07'},
    'M35': {'M10'},
    'M36': {'M10'},
    'M38': {'M29'},
    'M40': {'M10'},
    'M15': {'M06', 'M16'},
    'M17': {'M16'},
    'M16': {'M15', 'M17', 'M06'},
    'M18': {'M06'},
    'M29': {'M10', 'M30', 'M31', 'M32', 'M33', 'M34'},
    **{code: {'M29'} for code in ['M30', 'M31', 'M32', 'M33', 'M34']},
    'M46': set(),
}
# Only implemented features can be sold. Foundation and workflow components
# can also be selected explicitly for existing module-code based contracts.
SELLABLE_MODULES = frozenset({
    'M01', 'M02', 'M03', 'M04', 'M05', 'M06', 'M07', 'M08', 'M09',
    'M10', 'M11', 'M12', 'M13', 'M14', 'M15', 'M16', 'M17', 'M18',
    'M19', 'M20', 'M21', 'M22', 'M28', 'M29', 'M30', 'M31', 'M32',
    'M33', 'M34', 'M35', 'M36', 'M38', 'M40', 'M43', 'M46', 'M49',
})

def included_modules(purchased):
    result = set(ESSENTIAL_MODULES) | set(purchased)
    pending = list(result)
    while pending:
        for code in MODULE_INCLUSIONS.get(pending.pop(), set()) - result:
            result.add(code)
            pending.append(code)
    return result

# Most specific path first. A central allowlist makes new API surfaces fail
# closed until they are assigned to a commercial module.
API_MODULES = {
    'appointments': 'M05', 'users': 'M02', 'roles': 'M02', 'permissions': 'M02',
    'branches': 'M01', 'departments': 'M01', 'audit': 'M01', 'admin': 'M01',
    'configuration': 'M01', 'scanner': 'M14', 'notifications': 'M01',
    'patients': 'M03', 'billing': 'M10', 'opd': 'M08', 'queue': 'M06',
    'accounting': 'M12', 'laboratory': 'M16', 'lis': 'M16', 'radiology': 'M18',
    'pharmacy': 'M19', 'inventory': 'M43', 'ipd': 'M29', 'er': 'M22',
    'ot': 'M35', 'blood-bank': 'M36', 'catering': 'M38', 'transport': 'M40',
    'hr': 'M46', 'telemedicine': 'M21', 'partner-programs': 'M28',
    'portal': 'M20', 'patient-auth': 'M20', 'patient-bot': 'M20',
    'staff-bot': 'M14', 'diagnostics': 'M16', 'reporting': 'M49',
    'diagnostic-workflow': 'M15',
}
PERMISSION_MODULES = {
    'diagnostics': ('M16', 'M18'), 'notification': 'M01', 'scanner': 'M14', 'ai': 'M14',
    'dashboard': 'M13', 'emergency': 'M22', 'lab': 'M16', 'patient': 'M03', 'appointment': 'M05', 'queue': 'M06', 'opd': 'M08',
    'billing': 'M10', 'accounting': 'M12', 'laboratory': 'M16', 'lis': 'M16',
    'radiology': 'M18', 'pharmacy': 'M19', 'inventory': 'M43', 'ipd': 'M29',
    'er': 'M22', 'ot': 'M35', 'blood_bank': 'M36', 'catering': 'M38',
    'transport': 'M40', 'hr': 'M46', 'payroll': 'M46', 'telemedicine': 'M21',
    'partner_program': 'M28', 'report_delivery': ('M16', 'M18'),
}

def permission_module(permission):
    if permission.startswith('patient.portal.'):
        return 'M20'
    if permission.startswith('opd.nursing.'):
        return 'M07'
    return PERMISSION_MODULES.get(permission.split('.')[0])


def api_module(path, method="GET"):
    parts = path.strip('/').split('/')
    if method == 'GET' and path.rstrip('/') in {'/pharmacy/prescribing-catalog', '/pharmacy/prescribing-investigations'}:
        return ('M08', 'M10', 'M19')
    if parts[0] == 'diagnostics':
        if len(parts) > 1 and parts[1] == 'settings' and method == 'GET':
            return ('M08', 'M10', 'M16', 'M18')
        return ('M16', 'M18')
    if parts[0] == 'opd' and len(parts) > 1 and parts[1] == 'nursing':
        return 'M07'
    if parts[0] == 'diagnostic-workflow' and len(parts) > 1 and parts[1] == 'deliveries':
        return ('M16', 'M18')
    # Operational summaries are part of the module; enterprise cross-module
    # analytics remain a separately licensed product.
    if parts[0] == 'reporting' and len(parts) > 1:
        return {
            'appointment-summary': 'M05', 'financial-summary': 'M10',
            'revenue-summary': 'M10', 'pharmacy-summary': 'M19',
            'lab-radiology-summary': ('M16', 'M18'),
            'clinical-summary': ('M08', 'M29'),
            'dashboard-analytics': 'M13',
        }.get(parts[1], 'M49')
    return API_MODULES.get(parts[0])

DOMAIN_MODULES = {
    **API_MODULES, 'lab': 'M16', 'blood_bank': 'M36', 'payroll': 'M46',
    'emergency': 'M22', 'ipd_bed_charge': 'M29', 'opd_investigation': 'M08',
}


def domain_allowed(db, domain):
    from app.modules.licensing.service import LicenseService
    module = DOMAIN_MODULES.get(domain)
    service = LicenseService(db)
    return not service.enforced or module is None or module in service.entitlement()

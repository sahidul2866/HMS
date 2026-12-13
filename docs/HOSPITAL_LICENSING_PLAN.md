# Hospital module licensing implementation plan

## Deployment and authority

Each hospital runs a separate deployment and database. Branches remain departments/sites of that hospital, not separate tenants. `HOSPITAL_ID` is a deployment UUID; the vendor signs an RS256 license for that UUID. Only the public verification key is installed at the hospital. Hospital administrators import a signed license; they cannot issue or edit entitlements. Production always enforces licensing, including for Super Admin.

## Scope

1. A signed subscription contains hospital ID/name, license ID, purchased modules, start/end dates and issuance time. Reject invalid signatures, unknown/unimplemented modules, wrong hospital, future/expired licenses, and stale replacements.
2. Resolve purchased modules into included workflow dependencies. Billing and OPD remain independently selectable; Billing + OPD includes shared registration, users, appointments, queue, nursing, consultation, prescriptions, receipts and reconciliation. Internal bookkeeping is available to those workflows without granting the full Accounting workspace.
3. Enforce access centrally for every API route, including public patient APIs and machine integrations. Keep staff authentication and license recovery accessible. Existing branch activation may disable licensed features but must never grant an unlicensed feature.
4. Filter effective staff permissions and navigation by entitlements, guard direct URLs, expose a subscription page with activation and expiry details, and prevent aggregate reports or helper services exposing unlicensed departments.
5. Provide offline vendor key generation/issuance tooling, an Alembic migration, and production activation/renewal instructions. Never commit private keys or deploy automatically.

## Acceptance checks

- Valid Billing + OPD license exposes included workflows and denies Pharmacy, IPD, laboratory and other unpurchased departments.
- Forged, altered, expired, not-yet-valid and wrong-hospital licenses do not grant access.
- Hospital admins, including hospital Super Admin roles, cannot activate an unlicensed module through the old registry. Vendor Super Admin is a separate signing authority.
- Renewals, expiry, disabled modules and license recovery behave consistently on API and UI.
- API route coverage, real database activation, frontend build, guard tests and workflow checks run before completion. Report any remaining limitations explicitly.

## SAVEON expansion and vendor controls

- Expand SAVEON to Billing M10, OPD M08, Laboratory M16 and Radiology M18, including sample collection and report delivery.
- Keep vendor authentication, signing keys and hospital grant administration in a separate control-plane application. Vendors can grant/remove modules or suspend subscriptions; hospital admins remain license-bound.
- Include required supporting features for any selected module combination. Optional clinical departments stay separate. Standalone OPD bypasses only absent Billing gates, never nursing readiness. Standalone Diagnostics delivers patient-owned completed reports without an invoice; Billing + Diagnostics requires payment and reuses existing clinical orders.
- Keep newer installed grants across redeployments, reject stale/replayed grants, and retain data after revocation.
- Verify signed issuance/publishing/revocation, independent clinical workflows, settled-payment billing reports, seven real browser module configurations and the broader backend suite. Preserve the user's hospital password.

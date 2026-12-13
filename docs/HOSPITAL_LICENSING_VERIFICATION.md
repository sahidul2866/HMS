# Hospital licensing and SAVEON verification — 12 December 2026

Implementation follows [the plan](HOSPITAL_LICENSING_PLAN.md). Setup and vendor operation are described in [Hospital subscriptions](HOSPITAL_LICENSING.md) and the [DigitalOcean package](../deployment/digitalocean/README.md).

## Backend checks

The full backend suite passed **531 tests**, with **14 optional browser tests skipped** in that run. Command (from repository root, using the dedicated test database):

```sh
SECRET_KEY=workflow-test-key \
DATABASE_URL=postgresql+psycopg://localhost/hms_licensing_test \
HMS_TEST_DATABASE_URL=postgresql+psycopg://localhost/hms_licensing_test \
LICENSE_ENFORCEMENT=false AUTO_DB_BOOTSTRAP=false PYTHONPATH=backend \
backend/.venv/bin/python -m pytest backend/tests -q --tb=short
```

Licensing tests enable enforcement explicitly. The development override is off only for legacy unrestricted fixtures. Tests use disposable schemas or rolled-back transactions, never the hospital database. Existing dependency deprecation and Decimal serializer warnings remain.

Verified boundaries include RSA signatures and algorithm tampering; wrong hospital and expired/future tokens; module bundles; all API routes; permission/navigation filtering; vendor/hospital authority separation; signed publishing, removal, suspension and replay rejection; preservation of newer grants across redeployment; initial provisioning; unchanged existing passwords; department isolation; and no demo transactions.

Clinical combination checks cover OPD-only appointment check-in, nursing, consultation and signed prescriptions without Billing records; standalone Lab, standalone Radiology, both Diagnostics modules, OPD with Lab, and Billing with Diagnostics. Diagnostic intake creates linked department worklists. Billing reuses them, rejects duplicate billing, and enforces settled payment before report delivery. Standalone delivery requires an actual completed report belonging to the selected patient.

The broader suite also verifies billing policy freezing, exact discounts and allocations, refunds/cancellation, split/pending payments, accounting posting/reversal, stock, payroll, appointments, prescriptions, IPD and related services. Report collection totals exclude pending and failed payments.

## Browser and build checks

The production Angular bundle builds with SAVEON branding. The full SAVEON browser flow passed after fixing a form reset that cleared new test-line defaults. Separate real Angular → HTTP API → PostgreSQL tests exercise seven license configurations: full SAVEON, Billing only, OPD only, Lab only, Radiology only, both Diagnostics modules, and Pharmacy only. The full package covers 32 screen visits across 30 distinct screens, saved billing report snapshots, receipt/department/creator breakdowns, cash handover, billing type creation and diagnostic intake/billing. Each configuration checks failed API requests and JavaScript errors.

Vendor Control has a separate real browser test for sign-in, hospital registration, grants, module removal, suspension and logout. Signed publishing is tested against the hospital activation endpoint. A read-only sign-in against the running local vendor service confirmed SAVEON's current M08/M10/M16/M18 grant.

The guard harness verifies hidden unpurchased navigation, direct URL denial, expiry recovery, fail-closed network handling and activation. The print-layout harness verifies the exact Bangla address, logo-path references, every invoice copy and multipage prescription content. It uses placeholder image bytes only inside the test; it does not verify the missing official image asset.

## Local installation and deployment boundary

A separate empty local database migrated through all revisions to `20261212_0087` and provisioned under `APP_ENV=production`: five departments, one administrator, a valid four-module license and no demo transactions. A second provisioning preserved the password and data. This temporary database was removed after verification.

SAVEON's local database is migrated through `20261212_0087` and has Administration, OPD, Billing, Laboratory and Radiology departments. Its existing administrator password is preserved. A local database backup was taken before the new diagnostic migrations. The app runs at `http://127.0.0.1:4200`, API at port 8000, and separate Vendor Control at port 8010. Local vendor credentials and keys are gitignored under `.runtime/`.

No DigitalOcean deployment or Git push was performed. The current license is a local preview, not a confirmed commercial term. The official logo file, confirmed service prices/doctor onboarding, production domain and commercial expiry remain release inputs. Compose/entrypoint configuration has been checked, but full container startup/HTTPS remains unverified because a Docker daemon and completed production configuration are unavailable. The frontend Docker build deliberately refuses a missing official logo.

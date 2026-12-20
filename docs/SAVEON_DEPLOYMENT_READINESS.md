# SAVEON deployment readiness — 13 December 2026

Status: assessment complete; **not ready for production release**. This checks readiness; it does not deploy to DigitalOcean or push Git changes.

## Plan

1. Fetch the current remote sabbir branch, verify commit ancestry and audit remote-changed files against main and the working tree. Preserve local SAVEON work.
2. Build the production frontend, run the backend suite, and validate the deployment configuration.
3. Start the production API/database containers in an isolated Compose project with ephemeral test credentials and a signed test license; verify migrations, required seeds and restart safety.
4. Test real staff login/password reset and licensed SAVEON browser workflows against that production API; run the existing browser feature matrix.
5. Record pass/fail evidence, branch differences and concrete release blockers, then clean up disposable test data.

## Remote sabbir verification

Fetched origin/sabbir: `26a8dc8b9d096f9848ec8e4ee80dce1809fbe8d5`. Local main: `02762c2f2041765cba1c99888d58a43e2e9b88e6`. The remote branch is an ancestor of main with zero missing remote commits. Of 462 files added/modified by sabbir since the shared base, 389 match the remote exactly, 73 have subsequent main/SAVEON changes, and none are missing from the working tree. No remote file was deleted by the merge.

This proves commit inclusion and file presence, not identical contents: main also retains its own features and SAVEON fixes. The SAVEON working tree has uncommitted changes and untracked implementation/deployment files; these must be included in a reviewed release commit before a Git-based deployment. Nothing has been pushed in this assessment.

## Release inputs

The official logo file is absent at `frontend/src/assets/hospital/saveon-logo.jpg`; the production frontend Dockerfile intentionally rejects this. The profile has no confirmed doctor roster or service prices. Production domain/TLS configuration and a confirmed commercial license term have not been supplied. These are release blockers, independent of test results.

## Verification results

- Module-combination and vendor-control regression: **12 passed**, covering seven configurations (SAVEON combined, Billing only, OPD only, Lab only, Radiology only, Lab + Radiology, and standalone report delivery) plus vendor grant/revoke checks. These tests use disposable database schemas and an authenticated-user test override; the separate production-container browser run uses real login.
- Backend suite: **531 passed**, 14 optional browser tests skipped in that suite. Frontend production bundle and shared print-layout harness passed.
- Production Linux/arm64 API image built successfully. An isolated Docker Compose project started healthy PostgreSQL 17 and the API with production settings and an ephemeral signed SAVEON license (OPD, Billing, Laboratory, Radiology).
- An empty database migrated through `20261212_0087` and provisioned one administrator and five departments, with zero patients/invoices. Required seeds are separate from synthetic acceptance-test transactions.
- Real authenticated Chrome testing passed **38 screen visits across 29 distinct screens**, including invalid-password rejection, mandatory password reset, permission-bound navigation and denial of unlicensed Pharmacy/Accounting APIs. No unexpected API errors or browser exceptions were recorded.
- Browser forms covered patient registration, diagnostic catalog setup, combined Lab/Radiology intake, linked invoice creation, result verification, billing reports and OPD prescription signing by the assigned doctor. Authenticated requests executed in the browser covered appointment/check-in, payment, nursing, sample collection and report delivery. These steps exercise the real production API; they are not all click-only UI tests.
- The saved diagnostics billing report reconciled **400 collected and zero due**. Both diagnostic reports were delivered. A separate OPD consultation invoice was paid before the doctor finalized the prescription.
- The invoice print preview contains the confirmed SAVEON name and Bengali address. The print-layout harness uses a test image; the official logo remains unverified and absent.
- Restarting the API reran bootstrap safely and preserved the changed administrator password, patients, invoices and report deliveries. The disposable Compose project, volume and temporary credentials were then removed; the hospital's existing database/password were untouched.

Testing found an unnecessary HR API request in User Management when HR was unlicensed. The screen now checks licensed access and staff permission before loading the employee selector. Its real production-browser check passed without the previous 403.

The browser harness now reloads each route and waits for the correct heading, preventing stale-page false positives. It explicitly accepts the prescription-signing confirmation dialog.

## Remaining release gates

1. Add the supplied official logo as the expected local asset, then build and inspect the production frontend container and all representative printed documents with that image.
2. Supply the production domain, secrets, final vendor-issued license and confirmed commercial expiry. Verify DNS, HTTPS and the full web/gateway stack on the target DigitalOcean Droplet. This assessment tested the production API/database locally with a host-served production frontend bundle; it did not deploy the public HTTPS stack.
3. Confirm the actual doctor roster, consultation/service prices and appointment schedules. Current scheduling stores slots in UTC; this test booked a server-offered slot with a browser in Asia/Dhaka. Check the hospital's intended local schedule before onboarding real patients.
4. Review and commit all SAVEON implementation/deployment files before a Git-based release. The present local main includes remote sabbir, but uncommitted/untracked SAVEON work is not yet a reproducible remote release.

## Evidence and reproduction

Sanitized branch audit, deployment summary, browser results and screenshots are in [testing/saveon-readiness](testing/saveon-readiness). All screenshot records are synthetic. No test license signing key, password or token is included.

Run `backend/.venv/bin/python deployment/digitalocean/verify_readiness.py` from the repository root for the isolated production API/database check. It requires Docker Desktop, frontend dependencies and Chrome/Playwright. It refuses an existing readiness Compose project and cleans its own project on exit.

Browser module regression: run from `backend` with `PYTHONPATH=. HMS_TEST_DATABASE_URL=postgresql+psycopg://localhost/hms_licensing_test HMS_RUN_BROWSER_TESTS=1 .venv/bin/python -m pytest -q tests/test_saveon_browser_features.py tests/test_vendor_console.py` after building the frontend. The database must be local and have `test` in its name. Do not rebuild the frontend while these tests serve its files.

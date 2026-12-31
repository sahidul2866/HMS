# HMS Engineering Handover

_Last updated: 2026-12-01 (Asia/Dhaka)_

## Current task state

- Repository: `H:\GitHub\HMS`
- Branch: `sabbir`
- Latest completed task: repaired the Alembic migration-history conflict without upgrading the database, deploying, committing, or pushing.

## Migration chain

The historical revisions were preserved:

`20261101_0075 → 20261119_0076 → 20261119_0077 → 20261119_0078`

The newer migrations now follow them with unique revision IDs:

`20261201_0079` Patient Intake → `20261201_0080` Appointment Journey → `20261201_0081` Split Payments

The database was only inspected; its current revision remained `20261119_0078`. Alembic reported `20261201_0081` as the head.

## Verification completed

- Focused test collection: 45 tests collected from Patient Intake, Appointment Journey, and Split Payments tests.
- Migration module imports: passed.
- Alembic heads/history/current: inspected successfully.
- `git diff --check`: passed for the tracked diff.

## Important boundaries

- Do not run `alembic upgrade`, data migrations, deployment, commit, or push unless explicitly requested.
- Preserve unrelated worktree changes.
- Re-check the actual worktree and database before relying on this note.

## Known residual items

- Separate frontend/TypeScript and Outpatient legacy/duplicate concerns remain outside the migration-only fix.
- Localhost availability and previously observed non-migration regressions were not resolved by this task.

## Windows launcher diagnosis

- `RUN_WINDOWS.bat` delegates to `scripts/dev-windows.ps1`.
- The PowerShell launcher first runs `backend/scripts/dev-bootstrap.ps1`; that script installs requirements when needed and then runs the database bootstrap/update flow before starting the services.
- The bootstrap flow performs an Alembic upgrade to `head`, so a database connection, migration state, or seed/update failure stops the launcher before `concurrently` starts the backend and frontend.
- Direct checks showed `scripts/run-backend.cmd` reaches Uvicorn on port 8000 and `scripts/run-frontend.cmd` reaches Angular build/startup. No application-start error was observed in those isolated checks.
- The frontend build is slow in this environment but did not emit a compile error during the check.
- Directly running `RUN_WINDOWS.bat` confirmed it stops at `Running backend migrations and seed scripts...` while `bootstrap_db.py` waits for the database connection.
- PostgreSQL service `postgresql-x64-17` was `Stopped`, and no process was listening on port 5432. This is the confirmed launcher blocker.
- Starting the PostgreSQL service from this session initially failed because Windows denied service-control access; the user then started it from an Administrator PowerShell.
- After PostgreSQL started, `RUN_WINDOWS.bat` completed the pending migrations through `20261201_0081`, completed backend bootstrap, started Uvicorn on port 8000, and completed Angular development build on port 4200.
- The frontend emitted only the existing `jsbarcode` CommonJS optimization warning; no launcher failure was observed.

## Follow-up cleanup

- Fix the Angular `jsbarcode` CommonJS optimization warning in a later frontend cleanup task. Prefer an ESM-compatible barcode package or explicitly configure the dependency as an allowed CommonJS dependency after checking bundle impact. This is not currently a runtime blocker.
- `RUN_WINDOWS.bat` console persistence was fixed: it now captures the launcher exit code, reports clean stop versus error, and pauses before closing for both outcomes. The updated launcher was restarted successfully; migrations were already current, backend startup completed, and the frontend build entered watch mode.

## Patient list sorting

- The patient-list frontend now defaults to `created_at` descending, so the newest registered patient appears at the top. The backend already returned patients in descending creation order; the frontend's previous default sort by patient number was overriding that order.
- Manual sorting by patient number, name, phone, or email remains available. The `createdPatientId` targeting continues to use the sorted list, so a newly created patient is located on the first page.
- Angular watch-mode compilation completed successfully; the existing `jsbarcode` CommonJS optimization warning remains non-blocking.
- A follow-up TypeScript error was found because the frontend `Patient` interface did not declare `created_at`. The interface now includes `created_at?: string | null`, and sorting safely treats missing/invalid timestamps as zero. A fresh `npm run build` completed successfully; only the existing `jsbarcode` warning remains.

## Handover maintenance rule

At the end of each substantial HMS task, update this file with the verified outcome, changed files or area, validation performed, remaining risks, and the next safe step. Never claim deployment, migration, commit, or push unless it was actually verified.

## Billing post failure diagnosis and fix

- The local `Post Invoice` failure was reproduced without keeping test data: the accounting database guard rejected automatic journal creation because `journal_entries.posting_applied_at` was missing, then the transaction rolled back.
- Automatic journal creation now declares and populates `posting_applied_at`. The follow-up payment path also stopped rewriting immutable posted journal headers; the operational posting remains the receipt/refund linkage.
- The create-invoice footer now reads the split-payment component's actual outstanding amount, so a fully paid 18 BDT invoice no longer displays a stale 18 BDT remaining due.
- A rollback-only local workflow test completed successfully with a full cash payment: paid amount matched the invoice total and due was zero. Frontend `npm run build` completed successfully; the existing `jsbarcode` CommonJS warning remains non-blocking.
- A fresh launcher attempt ran the patched backend bootstrap successfully, but the existing frontend process held port 4200 and could not be stopped from the non-elevated launcher. The launcher was then stopped cleanly; close the elevated/old frontend console or restart it before retrying the browser flow.
- Follow-up screen verification showed the frontend on port 4200 while the visible backend console belonged to an unrelated CMH Smart Serial service on port 8100; HMS had no active listener on port 8000. HMS backend was started directly on port 8000 and `/health/live` returned HTTP 200. The browser should be refreshed before retrying the financial action.

## Review payment failure diagnosis and fix

- `Review payment` loads the split-payment component, which calls the read-only `/billing/payment-options` endpoint before invoice posting.
- The endpoint's `BankAccount` query triggered SQLAlchemy mapper configuration. `CateringMealPlan` and `CateringMealTask` referenced `InventoryItem`, but `backend/app/models/__init__.py` did not import/register the inventory model module, causing a 500 before the payment screen could open.
- `backend/app/models/__init__.py` now registers the inventory model classes. No invoice or payment was created by this fix.
- Verification passed: changed model files compiled, all SQLAlchemy mappers configured, and the endpoint-equivalent active `BankAccount` query returned successfully.
- Next safe step: refresh the browser and try `Review payment` again; do not click `Post Invoice` until the payment screen is confirmed.

## Backend request logging

- The backend already has request and unhandled-error logging, but the Windows backend launcher did not explicitly pass Uvicorn's info/access-log flags.
- `scripts/run-backend.cmd` now starts Uvicorn with `--log-level info --access-log`, so each request status and any traceback should be visible in the HMS launcher console during local troubleshooting.
- This is diagnostic-only; no billing transaction was retried or created by this change.

## Latest Post Invoice runtime finding

- The generic `Post Invoice` failure was reproduced from the open browser, but a read-only port check then showed no listener on backend port 8000. Therefore that request could not reach HMS; the browser was showing a transport-level generic error, not a newly verified billing exception.
- `RUN_WINDOWS.bat` was started again. Backend bootstrap completed, Uvicorn is listening on port 8000, and `/health/live` returned HTTP 200.
- The launcher reported that an older frontend Node process still holds port 4200 and could not be stopped from the current non-elevated process. Do not start a second frontend on another port for this flow; close the elevated/old frontend console or restart it cleanly if the browser becomes stale.
- The exact billing create-plus-cash-payment flow was also executed inside a rollback-only transaction for both a BDT 18 laboratory item and a BDT 2 pharmacy item; response serialization succeeded and no data was retained.

## Confirmed port-collision root cause

- A live port check showed that port 8000 was still owned by an older backend process (PID 8876), while the newly launched patched Uvicorn process was not the listener. This explains why the browser kept receiving the old generic 500 behavior and why the new request logging/fixes were not visible.
- `scripts/dev-windows.ps1` now fails fast after port cleanup if 4200 or 8000 is still occupied, reporting the exact port/PID instead of launching a misleading second server.
- Required next step: close the elevated/old backend and frontend consoles, then run `RUN_WINDOWS.bat` once. Verify the new console owns ports 8000 and 4200 before submitting any invoice.

## CMH Smart Serial startup cleanup

- The unrelated `CMH Smart Serial - Always On Server` window was not started by HMS, PostgreSQL, or the HMS launcher.
- Read-only startup inspection found the exact source: Windows Task Scheduler task `\CMH Smart Serial Server`, whose action runs `H:\GitHub\CMH_SMS\START_CMH_FOREVER_WINDOWS.bat`.
- The exact task was disabled and its currently running instance was stopped using Administrator elevation. No HMS files, services, PostgreSQL settings, or HMS startup entries were changed.
- Verification: the task state is `Disabled` and its action still points to the CMH SMS batch file for traceability. It should not start after the next Windows restart.

## Nurse assessment and OPD queue handover

- Nurse Assessment is search-first: barcode, appointment, receipt/invoice number, mobile number, or patient name can locate a paid OPD visit; the selected result opens primary patient identity and structured vitals.
- The assessment also captures current problem, relevant history, and allergy. These are stored on the OPD visit and remain available to the doctor prescription editor, which is the fallback when nursing staff are unavailable.
- OPD queue priority now supports High, Medium, General, and Normal, with higher priorities sorted first and Normal as the default. Existing emergency/urgent categories remain supported.
- Validation still required: run the local frontend build, backend compile/tests, and manually verify one paid checked-in appointment through Nurse Assessment and doctor prescription.

## Merge-conflict recovery and launcher build fix

- Removed all unresolved `Updated upstream`/`Stashed changes` markers from the backend and frontend source tree while preserving the newer appointment, billing, OPD, HR, queue, patient-age, and pharmacy workflows.
- Restored the missing shared modules/components referenced by the active routes and services, including BDT helpers, billing operations, split payment, stock review, barcode utility, and operational posting models.
- Fixed duplicate patient partner service methods and a test-double compatibility issue in appointment check-in locking.
- Verification: no merge markers remain; backend imports successfully; backend tests passed with 23 passed and 21 skipped; Angular production build completed successfully. Remaining output is non-blocking warnings for the unused OPD patient-intake import and CommonJS `jsbarcode`.
- Safe next step: restart `RUN_WINDOWS.bat` once, confirm ports 8000 and 4200 belong to this HMS instance, then refresh the browser and test login, billing, Nurse Assessment, and OPD queue priority.

## Alembic chain recovery and bootstrap validation

- Restored the missing Alembic revisions `20261031_0063` through `20261101_0075`, which were required by the active migration chain and had caused `KeyError: '20261101_0075'` during launcher bootstrap.
- Alembic now reports a single head, `20261201_0087`, and the local database is at that head. The bootstrap/seed command completed successfully with exit code 0.
- `scripts/dev-bootstrap.ps1` now stops and reports a non-zero bootstrap exit code instead of continuing as if the backend were ready.
- Verification: backend tests passed (`23 passed, 21 skipped`), Angular production build passed, `git diff --check` passed, and no merge-conflict markers remain in backend/frontend sources.
- Safe next step: close any old HMS consoles, run `RUN_WINDOWS.bat` once, confirm it owns ports 8000 and 4200, then refresh the browser.

## Launcher resilience and current application audit — 2026-12-02

- Isolated startup verification passed: backend `/health/live` returned HTTP 200 and the Angular HTTPS dev server returned HTTP 200 after a clean build. The test processes were stopped after verification.
- The current runtime blocker is environmental when PostgreSQL is not accepting connections on `127.0.0.1:5432`; `RUN_WINDOWS.bat` performs database bootstrap before starting either application server.
- `scripts/dev-windows.ps1` now requests Administrator service inspection/start when the current shell cannot query PostgreSQL services, then verifies the database port with a clear error. Its child-process orchestration now uses `--kill-others-on-fail`, so a clean child exit does not unnecessarily terminate the sibling server.
- Current verification: backend compile passed; full backend suite passed with `32 passed, 21 skipped`; Angular production build passed with the existing unused-import and CommonJS barcode warnings; current Alembic graph has one head, `20261201_0087`; no merge markers remain.
- At that checkpoint, remaining priorities were the isolated PostgreSQL integration suite, telemedicine provider, payroll assistant, module registry, diagnostics boundary, legacy route review and Angular warnings. Those code-level items are covered by the later sections below; the isolated PostgreSQL suite remains environmental.

## Remaining HMS work implemented — 2026-12-02

- Removed the unused `PatientIntakeComponent` entry from the OPD registration component's standalone template imports. The component remains available for its existing `ViewChild` reference.
- Added `backend/app/modules/diagnostics/service.py` as a diagnostics facade and routed the diagnostics API through it. Existing investigation storage and behavior remain unchanged, but the diagnostics router no longer imports the pharmacy service directly.
- Replaced the Staff Assistant payroll exception stub with a branch-scoped, month-aware database summary. It reports run status, pending approvals, negative net salaries, deductions above gross, and unpaid items after a paid/locked run. A focused regression test covers these exception counts.
- Added the Angular CommonJS compatibility declaration for `jsbarcode`; the production build now completes without the prior two application warnings. This is an explicit compatibility allowance, not a library replacement.
- Verification: focused payroll/vitals tests passed (`10 passed`), full backend suite passed (`32 passed, 21 skipped`), backend compile passed, and Angular production build passed with no warnings. The integration tests remain skipped because the local PostgreSQL service reports running but its data directory reports no server while port 5432 is occupied; no production database or schema was modified.
- The outpatient compatibility API remains in use by the active frontend outpatient workspace, so it was not removed. The telemedicine provider and module activation now follow the blueprint-backed adapter and registry implementation described below.

## Blueprint module registry and telemedicine adapter — 2026-12-02

- The module contract was checked against the module catalog and registry rules in the latest standalone blueprint source. Added a 49-entry M01-M49 catalog with phase, dependency and default activation metadata.
- Added the branch-scoped `module_registry_entries` model and migration `20261202_0088`. The registry stores version, enabled state, route/event/permission/report manifests, configuration schema, AI capability flags, data classification, compatibility range, owner and activation evidence.
- Added configuration APIs for availability, registry review, activation request and approval. Activation and deactivation are two-person, reason-coded, dependency-checked and audit logged. Existing routed modules remain enabled by default; optional catalog modules remain disabled until explicitly approved.
- Added backend module gates to the principal module routers and frontend navigation filtering from the authenticated availability endpoint. Existing outpatient compatibility routes remain available because the active frontend still calls them.
- Replaced the telemedicine placeholder room with a configurable Jitsi adapter (`TELEMEDICINE_VIDEO_PROVIDER`, `TELEMEDICINE_VIDEO_BASE_URL`) and opaque room identifiers. The default adapter uses `https://meet.jit.si`; deployments may point the base URL to an approved self-hosted Jitsi gateway. The EMR, consent, payment, e-prescription and report flows remain behind existing permissions and audit events.
- Verification: application import registered 49 modules and 491 routes; full backend suite passed (`35 passed, 21 skipped`); Angular production build passed without warnings; Alembic reports one head, `20261202_0088`; `git diff --check` passed with the existing generated app-config line-ending notice.
- Local PostgreSQL remains the only environmental blocker for the 21 real integration tests: the configured local connection times out, while the Windows service state and port ownership are inconsistent. No production database was altered and no migration was executed against that database.

## Local PostgreSQL recovery and integration verification — 2026-12-02

- The Windows PostgreSQL service could not be opened by the current shell because of service-control ACLs. PostgreSQL 17 was started safely with `pg_ctl` against its existing local data directory; a read-only connection to the configured `hms` database succeeded.
- Created the separate local `hms_test` database for schema-isolated integration tests. Test fixtures create and drop their own temporary schemas; the application schema was not used by the test suite.
- Applied only the pending local Alembic revision `20261202_0088` to `hms`, adding the branch-scoped module registry table. No remote or production database was touched.
- Repaired runtime gaps exposed when the database-backed tests were enabled: appointment response serialization, OPD journey fields, billing split-payment helpers, invoice line allocation, operational-posting model registration, queue transfer/locking, queue-source synchronization, IPD transactional handoff, nursing permission registration, appointment confirmation routes, portal ownership checks, and phone lookup compatibility.
- Updated `scripts/dev-windows.ps1` with a direct PostgreSQL start fallback when the Windows service exists but cannot be controlled by the launcher. It still verifies port 5432 before bootstrap proceeds.
- Verification: the final full backend run passed `56 passed` with 18 non-blocking deprecation/serialization warnings. PowerShell syntax parsing and `git diff --check` passed (with the pre-existing generated app-config line-ending notice).
- Safe operational rule: use `hms_test` for integration tests and keep the local `hms` database for application bootstrap; do not point test execution at a production database.

## Launcher stale-port recovery and process stability — 2026-12-02

- Reproduced the repeated shutdown: an older Node process retained port 4200, Angular built successfully but exited on bind, and `concurrently --kill-others-on-fail` then stopped the healthy backend as a side effect.
- Stopped the exact stale port owner and verified a clean launcher run: backend health returned HTTP 200 and Angular served HTTP 200; PostgreSQL remained available on port 5432.
- Hardened `scripts/kill-ports.ps1` with terminating error handling, an exact-PID `taskkill` fallback for elevated/ACL-owned processes, and a post-cleanup port verification.
- Removed `--kill-others-on-fail` from the Windows launcher so a frontend or backend child failure no longer unnecessarily terminates the sibling service. The launcher still reports the failed child in the same console.

## Vitals & Triage inline table — 2026-12-02

- Renamed the visible M07 navigation/title labels to `Vitals & Triage`; routes and permissions remain unchanged.
- Reworked the M07 page to use a Visits-style table of paid and physically checked-in OPD visits whose vitals are still pending. Each row contains blank inline vital inputs and a row-end `Apply / সংরক্ষণ` action; no separate assessment form is opened.
- Renamed the OPD Visits menu label to `OPD Queue and Prescription` and placed it immediately above `OPD Queue Management`; the route remains `/opd/visits`.
- The Visits-style table shell remains visible even when there are no pending rows, with a clear empty-state message.
- Apply posts the structured vital report with the existing range validation, records the nurse/doctor assessment, refreshes the table so the saved row leaves pending vitals, and leaves the patient in the doctor consultation queue.
- Verification: Angular production build completed successfully after the inline-table change. No migration was added.

## Vitals queue and doctor handoff — 2026-12-02

- Added `opd.nursing.assess` to the seeded DOCTOR, NURSE and REFERRABLE_DOCTOR role catalogs so an authorized nurse or doctor can record the same optional M07 vital report.
- A paid and checked-in OPD patient remains in `waiting_nursing` until the report is saved. Saving from either the Vitals tab or the doctor’s queue records the assessment, removes the patient from the pending vitals list, and moves the OPD queue token to `waiting` for doctor consultation.
- The OPD queue now exposes a `Vitals pending` filter and an `Open Vitals` action for authorized users. Nurse-entered vitals remain visible in the doctor’s visit/prescription workspace and can be used when the doctor drafts or finalizes a prescription.
- Verification: vital-report tests passed (`9 passed`), backend compile passed, role-permission assertions passed, and Angular production build completed successfully. No database migration was required; existing databases should run the normal access-control seed/bootstrap to sync the new role permissions.

## Appointment List payment handoff — 2026-12-02

- Appointment List now excludes appointments whose linked OPD visit has a fully settled consultation payment.
- The appointment and OPD visit are preserved; after payment they continue through `OPD Queue and Prescription`, `Vitals & Triage`, and the existing Visits/history flow.
- Billing payment events now invalidate the appointment-list cache so a paid row does not remain visible from stale frontend data. Refunded or voided payment status can make the appointment eligible to appear again.
- Physical check-in is not required for the paid appointment to enter Vitals or the OPD queue; after Vitals is saved it moves from `waiting_nursing` to `waiting`. Doctor prescription completion synchronizes the OPD token to `completed`, removing it from the default active queue view while preserving history.

## Prescription layout next work — 2026-12-02

- The next focused work is the OPD prescription experience and print layout, using the supplied external-hospital prescription as a visual reference only; no patient identifiers or hospital branding from the sample are to be copied.
- Required prescription behavior: patient/visit header, barcode on both left and right sides, visible vertical divider between clinical content and Rx in print preview, editable Vitals, editable Chief Complaint, editable History/Past Illness, editable Allergy, diagnosis, medicines, investigations, advice and follow-up. Existing values should auto-fill when available, while doctor edits remain saveable through the existing draft/finalize consultation API.
- Existing implementation already has barcode generation, editable complaint/history/vitals/draft fields, Rx and investigation orders, print preview, and configurable prescription sections. The current patch adds a persisted OPD visit `allergy` field and exposes Past Illness/Allergy in the prescription draft; migration `20261202_0091_opd_visit_allergy` is applied and at head.
- The print renderer now includes left MRN and right prescription/visit barcodes, plus a two-column clinical/Rx layout with a vertical divider. Backend compile and Angular production build passed after the patch. Remaining product verification is one representative printed preview for clipping/overflow and any final visual tuning against the supplied reference.
- Keep the on-screen prescription form functional and readable; the sample's exact paper design is required for print preview only. Preserve existing route, permissions, queue flow, barcode utility, and draft/finalize behavior.

## Prescription billing — 2026-12-24

- Billing → New Bill accepts a phone number, patient ID (MRN), or prescription barcode. Shared phones require a patient choice. Patient searches use the most recent finalized OPD prescription with unbilled orders in the user's branch. The prescription ID opens that specific visit.
- Tests only, Medicines only, and Both fill the standard editable invoice. The prescription draft excludes consultation fees, cancelled or withdrawn orders and already billed lines. Unmatched items require a catalog selection or removal before payment. Replacing a matched test creates a separate charge and keeps the original order available. The doctor’s prescription remains unchanged.
- Changes cover the FastAPI billing draft, invoice links and worklists, Angular billing form and lookup caching. Regression coverage lives in `backend/tests/test_prescription_billing.py` and `frontend/e2e/prescription-billing.cjs`. The existing prescribing catalog performance test now writes its report to pytest's temporary directory on Windows.
- Verified the Angular build and 248 checks across the prescription, billing, OPD, appointment and split payment suites using isolated PostgreSQL and synthetic records. The Chrome test covered shared-phone selection, all three choices, editing, removal, reload, cash checkout and the next lookup. The development API on 8000 and Angular on 4200 were restarted without running the database bootstrap. No schema change is required.
- Keep the test database separate from hospital data. To rerun the prescription browser check, build Angular, set `HMS_TEST_DATABASE_URL` to an isolated local test database and `HMS_RUN_BROWSER_TESTS=1`, then run `python -m pytest -q tests/test_prescription_billing.py` from `backend`.

## 2026-12-24 — Save On Health Care photo import

- The local `hms` database, branch `HQ`, now has 207 laboratory and 129 imaging/procedure settings. Of these, 44 were added to billing and 292 remain inactive for price review. Existing charges were preserved. Check the older CBC, chest X-ray and whole-abdomen ultrasound charges before using them.
- Billing Overview and Information Desk show a searchable directory of 17 visiting physicians, posted fees and times, and service information. Rooms 302, 306 and 408 were added to the doctor room catalog. No staff accounts or appointment schedules were created.
- See [photo review notes](deployment/hospitals/saveon-review.md) for source references and pending decisions. Use Diagnostics → Settings → Inactive to review prices. The Save On production profile also installs these records once during provisioning. Other profiles do not opt in.
- From `backend`, preview with `python -m app.scripts.import_saveon_directory --branch HQ --database hms`. The initial import was applied with `--apply`. Reruns skip existing records and preserve operator edits. Tests are in `backend/tests/test_saveon_directory.py`.

## Windows startup on save_on — 2026-12-28

- The previous branch left Angular 19 in `frontend/node_modules` and the Python environment lacked PyJWT. Installed the branch requirements and Angular 22 dependencies. The previous Angular installation is under `.runtime/backups`.
- `scripts/run-frontend.ps1` now uses project-local Node 24 when the Windows Node version is incompatible. It checks the installed Angular core and CLI versions before starting and installs dependencies if either differs from the branch manifest.
- Verified the frontend launcher in watch mode on port 4200, the API on port 8000 and the dashboard in Chrome. The authenticated session, module availability and dashboard analytics requests returned HTTP 200. A read-only schema check matched the branch head `20261212_0087`.
- The first dependency installation requires npm registry access or a populated cache. The normal Windows launcher also runs database bootstrap. To restart just the UI, use `scripts/run-frontend.ps1` with port 4200 free.

## Local Save On doctors — 2026-12-28

- With approval, ran the Save On directory importer against local development database `hms`, branch `HQ`. It added 17 visiting-doctor accounts to the existing directory. A second preview found no additional accounts to create. All 336 investigations were already present, with 44 active and 292 inactive.
- Verified 17 active doctors in both the OPD and referral lookups. Refreshed the open Doctor Settings page and counted 17 entries in Chrome under Configure. A rollback-only billing check returned 17 consultation entries. Two first-visit fees are confirmed at BDT 600 and 700. The other 15 show zero pending confirmation.
- No appointments, invoices or schedules were created. Set individual login credentials through staff administration before doctor sign-in. Confirm fees and visiting hours before configuring bookable slots.

## Save On A5 invoice and illustrated guide — 2026-12-28

- Updated 2026-12-30. Billing Desk opens each A5 invoice with Office Copy, Lab Copy and Patient Copy selected, in that order. Keep the printer at one copy, single-sided. Each copy starts on a fresh sheet. On preprinted stock, the first 34 mm stay blank for the existing letterhead and title. Bill No. and patient details follow, with the first normal test row at about 51 mm. The bottom 12 mm is reserved for the stationery. Long names and references can wrap. The preview also supports individual reprints, Office + Patient and plain paper with a printed letterhead and title.
- Report delivery and printed remarks are optional per print. The cashier's private notes are excluded. Existing sticker, refund voucher and prescription formats are separate. New invoice items retain service codes in the financial snapshot. Older bills resolve codes by the original module and entity within the branch or shared catalog when available. No database migration is required.
- Run `node scripts/test-a5-invoice.cjs` from `frontend` with Chrome installed. The test creates synthetic print proofs in `.runtime/a5-print`, checks alignment and reads the barcode at 300 dpi. Before a production run, check the actual printer tray, feed direction and first sheet at A5 portrait, scale 100%, default margins, browser headers and footers off, single-sided.
- Manual now opens the current role's guide in English or Bangla. The source under `frontend/src/assets/manual` has 87 illustrated tasks across 34 operational roles plus shared instructions. Only isolated demo records were used for the screenshots. Keep new screenshots free of real patient or employee records. Edit `chapters.js` and run `node scripts/build-user-manual.cjs` from `frontend` to regenerate the standalone HTML under `output/manual`. Restart the Angular development server after adding new asset files if they return 404.
- Verification covered 134 passing backend tests and one skip, six isolated Chrome billing-policy tests, a live preview against training data, and one, 15 and 63 item print cases. The general Karma configuration still encounters existing OPD and prescription spec type errors and a glob dependency mismatch. The focused run used a temporary spec config and Karma's compatible installed glob version. No package versions were changed for that run.


## Save On HQ catalogue and billing update — 2026-12-29

- The local PostgreSQL database `hms` had one branch, HQ. The operator requested removal of old patients, invoices and transactions while retaining staff logins and settings. A full dump was restored into an isolated database for rehearsal. The pre-change backup remains outside Git. The application database was updated in a single transaction with constraints enabled and explicit checks of the preserved tables.
- The reset retained 18 user records, 7 doctor schedules, existing OPD fee rows, role assignments, configuration, security history and account definitions. The two affected account balances returned to their opening values. Routine administrative reminders can regenerate on sign-in.
- DS_6021 supplied the full codes, standard prices, active flags and discount controls. DS_6022 supplied matching diagnostic detail. Of 2,578 entries, 1,808 are laboratory or radiology tests and 770 are other charges. The active subset has 1,367 tests and 69 other charges. Keep leading zeroes when searching. The standard charge for CBC (0617) is BDT 400.
- Eleven distinct DS_603 reports contained 6,351 referral codes. The directory has 6,349 active entries. Two records with incomplete names were set aside for review. Source fields without a matching HMS field, including chamber addresses, are retained privately. No staff accounts, schedules, commissions or financial transactions were created from these reports.
- To select referrals in Billing, choose Review payment, open Referral and internal notes and search Referral directory by code, name or degree. Selecting a staff doctor clears the directory choice in that slot. Billing uses the full active service catalogue with linked diagnostic IDs. The search endpoint limits matches to 25 and checks the branch.
- Verified the reset and a synthetic CBC invoice on the isolated copy. The updated offline and in-app manuals each passed checks for bilingual A5 guidance and all 87 screenshots. The actual printer feed still needs a first-sheet alignment check.

## Per-test priorities and portable catalogue, 2026-12-30

- Alembic revision `20261229_0088` adds nullable tariffs and report estimates. It preserves previous invoices. The local HQ import matched all 1,808 diagnostic codes against their existing names, rates and active status.
- Billing uses each line's Normal, Urgent or STAT tariff for both preview and posting. The server records the rate and due time at posting. Unknown or zero hours require confirmation. The pickup field uses the last report time only when all tests have a known estimate. The laboratory and radiology queues default to STAT, then Urgent, then routine.
- The [encrypted catalogue and import instructions](deployment/hospitals/saveon-catalog.md) cover the 2,578 service codes and 6,349 valid referrals. The key stays outside the repository. A new installation requires an authorized import. A deployment never resets operational data.
- A clean PostgreSQL import reproduced all catalogue fields. Repeating it inserted nothing. A browser check with synthetic data verified a mixed-priority invoice, reprint estimates and worklists. The illustrated manual includes the new selector and receipt. Run `node frontend/scripts/build-user-manual.cjs` to rebuild the offline HTML.

## Billing preview and sample stickers, 2026-12-31

- Run Alembic through `20261231_0089` before starting the updated API. The three billing referrals are independently optional. The first uses existing financial rules. The other two are saved with their positions and names for display and reprinting.
- Post Invoice opens the three-copy invoice preview. Print Invoice starts printing. Sticker printing is in Sample Collection and can take place before Collect.
- Select a patient by mobile number to view the latest active invoice, or enter an invoice number to open a specific bill. Print separate stickers by default or combine selected tests from the same department. Combining changes the sticker only. It never merges orders or records collection.
- Each Code 128 barcode resolves in Sample Collection to the exact bill and selected tests. Use 40 × 25 mm stock at actual size with no margins or browser headers. Run `node frontend/scripts/test-sample-labels.cjs` for synthetic label PDFs and software barcode checks. Confirm alignment and scanner performance with the physical printer before use.

## Billing discounts, keyboard navigation and cash, 2026-12-31

- Percentage and BDT invoice discounts use the eligible subtotal after item discounts. Fixed-price items receive zero share. New invoices retain eligibility in each financial snapshot for amendments. Previous invoices without the flag keep the prior amendment behavior. No migration is needed.
- Up and down arrows scroll the active catalog result into view. Enter selects it and focuses the next available entry row. Cash starts at the remaining amount after settled and pending payments. Cash received follows partial payments until the operator enters a tender amount.
- Verified mixed-price preview, posting, amendment and net line amounts in PostgreSQL. The isolated Chrome checkout covers keyboard selection, both discount modes and split payments on an existing partially paid invoice. Billing-specific Angular tests require Karma's declared glob 7 dependency and a scoped test configuration in this workspace.

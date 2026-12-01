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

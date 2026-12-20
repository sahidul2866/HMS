# Hospital subscriptions

Each hospital has its own application deployment and PostgreSQL database. All branches within that deployment share one hospital subscription. User permissions and branch scope still apply within the licensed features.

## What is included

A vendor-issued, RSA-signed license contains the hospital UUID and name, purchased module codes, validity dates and a license ID. Hospitals can import the license in **Hospital subscription**, linked in the application header. The page lists purchased modules, included features, status and expiry. A user needs `settings.configuration.manage` to activate or renew.

The vendor catalog is available at `GET /api/v1/licensing/catalog`. Unimplemented roadmap modules are marked unavailable and cannot be issued. Included components are resolved on the server from `backend/app/core/licensing.py`.

For example, purchasing `M10` (Billing) and `M08` (OPD) includes registration, users, platform settings, information desk, overview, scanner/assistant infrastructure, appointments, queue, nursing, consultation, prescriptions, billing and payment recording. It does not unlock full Accounting, Pharmacy, Laboratory, Radiology, IPD, OT or HR. OPD can look up prescribing catalogs without granting stock or dispensing access. Billing can record external services without opening an unpurchased department worklist. Internal receipt bookkeeping remains available without selling the full Accounting workspace.

Other bundles include their required workflow components; for example LIS includes sample collection and reagent/QC components, and IPD includes beds, wards and nursing. The catalog response is the definitive list for each purchase. Existing branch activation settings can further restrict a subscription; they cannot grant unpurchased modules.

## Vendor key generation and issuance

Run from `backend/` with the project virtual environment. These commands are performed on a secured vendor computer. Paths below are examples; store keys outside the repository.

```sh
PYTHONPATH=. .venv/bin/python scripts/hospital_license.py keygen \
  --private-key /secure/vendor-private.pem \
  --public-key /secure/vendor-public.pem
```

The private key is created with owner-only permissions. Keep it offline and backed up securely. Give hospitals only the public key. Existing files are never overwritten.

Create the hospital UUID once using `python3 -c 'import uuid; print(uuid.uuid4())'`, then configure that same UUID on its server and in the license:

```sh
PYTHONPATH=. .venv/bin/python scripts/hospital_license.py issue \
  --private-key /secure/vendor-private.pem \
  --hospital-id 11111111-1111-4111-8111-111111111111 \
  --hospital-name 'Example Hospital' \
  --modules M10 M08 \
  --expires-at '2027-12-31T23:59:59+06:00' \
  --output /secure/example-hospital.license
```

`--starts-at` is optional and accepts an explicit timezone. The hospital must activate after that start time. The expiry is an exclusive timestamp. Issuance validates module codes and rejects unavailable modules. A license file is signed text, not an executable file.

## Production setup

1. Back up the hospital database. Set a unique `HOSPITAL_ID`, its `HOSPITAL_NAME`, and `LICENSE_PUBLIC_KEY` (public RSA PEM). A single-line environment variable may use literal `\n` for PEM line breaks. Preserve this ID across redeployments and database restores.
2. Set `APP_ENV=production`, `DEBUG=false`, `AUTO_DB_BOOTSTRAP=false`, `AUTO_SEED_SAMPLE_DATA=false`, a strong application `SECRET_KEY`, the hospital's `DATABASE_URL`, and its exact HTTPS `FRONTEND_ORIGINS`. Production enforces licensing regardless of the development toggle.
3. Install the backend requirements and run `PYTHONPATH=. .venv/bin/python -m alembic upgrade head` as a release step. The migrations include `20261212_0085` for licensing, `20261212_0086` for standalone Diagnostics deliveries, and `20261212_0087` for diagnostic intake worklist links. Provision the hospital's real administrator using the established onboarding process; sample staff are not required for licensing.
4. Build and serve the frontend with the hospital's HTTPS API URL. Restart backend processes after changing environment settings.
5. Sign in as the hospital administrator, open **Hospital subscription**, paste the vendor-issued text, activate, and choose **Refresh application**. Verify a purchased workflow and an unpurchased direct URL before admitting live users.

No license or all invalid licenses means operational modules are denied. Authentication and license recovery remain available. `LICENSE_ENFORCEMENT=true` enables identical enforcement in local development/staging. With enforcement off, the UI clearly labels the subscription as development mode. This switch cannot disable production enforcement.

## Renewal and module changes

Issue a new license with the complete purchased module set and new validity dates, then import it. Removing a module takes effect on subsequent API requests. Existing records remain in the database. Reimporting the identical license is idempotent. A replacement must have a later issuance time or, within the same second, a higher revision. Older grants cannot restore removed modules.

After expiry there is no silent grace period. The application denies operational access and routes users to subscription recovery. Licenses and module availability are excluded from offline response caching. Access denial clears retained workspace and application caches. Browser pages already visible are not remotely erased; all subsequent server operations are checked again.

Licenses can be imported offline or delivered directly by Vendor Control. A vendor can revoke modules or suspend access by publishing a newer signed grant. There is no recurring payment processor. Protect the verification key, environment configuration, deployment source, database and system clock with normal server administration controls; application licensing is not hardware DRM against an operator who can replace the application itself.

## Verification

Use a dedicated local test database whose name contains `test`. Tests create temporary schemas and roll back migrated-database workflow records.

```sh
# From backend/, with SECRET_KEY and DATABASE_URL set for that test installation:
HMS_TEST_DATABASE_URL=postgresql+psycopg://localhost/hms_licensing_test \
  .venv/bin/python -m pytest tests/test_hospital_licensing.py \
  tests/test_split_payments.py tests/test_appointment_journey.py \
  tests/test_patient_intake.py tests/test_module_registry.py \
  tests/test_queue_viewable_scopes.py -q

# From the repository root:
npm run build --prefix frontend
node frontend/e2e/hospital-licensing.cjs
```

The browser harness starts a local server and uses deterministic entitlement responses. The backend suite separately checks real RSA signatures, hospital binding, forged and expired licenses, renewal/replay behavior, every unpurchased API route, recovery, catalog access, queue/history filtering, and actual PostgreSQL invoices/receipts. The migrated-database check requires the dedicated database to be migrated to head first.

## Vendor Super Admin

Vendor Control is a separate application (`app.vendor_console:app`), with its own authenticated Super Admin account. Hospital administrators remain subject to the installed signed license, including hospital users holding a super-admin role. The vendor console is not mounted in the hospital API.

From `backend/`, bootstrap a vendor-owned data directory and run the console:

```sh
VENDOR_DATA_DIR=/secure/vendor VENDOR_ADMIN_USERNAME=vendor_superadmin \
  .venv/bin/python -m app.scripts.provision_vendor
VENDOR_DATA_DIR=/secure/vendor VENDOR_SECURE_COOKIE=true \
  .venv/bin/python -m uvicorn app.vendor_console:app --host 127.0.0.1 --port 8010
```

Bootstrap prints a generated password once, or accepts `VENDOR_ADMIN_PASSWORD`. Existing credentials are preserved. Put the console behind vendor HTTPS and private access/VPN; set `VENDOR_SECURE_COOKIE=true` for HTTPS. Back up its SQLite database, account configuration and signing keys. Never mount this directory or private key in hospital containers. Only `signing-public.pem` goes to hospitals.

Sign in, register the hospital's fixed UUID and HTTPS API base URL (ending `/api/v1`), choose purchased modules and an expiry, then **Save module grant**. Select **Activate this grant on the hospital server** to deliver it immediately. Otherwise download/import the signed license. Uncheck a module and save a new complete grant to remove it; suspend to block all operational modules. Existing records are retained. Requests require vendor authentication and CSRF protection; hospital delivery verifies the RSA signature, hospital ID, expiry and revision without trusting a browser role.

SAVEON's current profile selects M08/M10/M16/M18: OPD, Billing, laboratory, radiology, sample collection and report delivery. Module dependencies represent supporting features, not every optional integration. OPD can record external investigations without enabling local Diagnostics. Diagnostics-only hospitals can complete and deliver patient-owned reports without a billing invoice; adding Billing restores payment checks. The intake **Bill / collect** action creates or reopens its existing invoice and keeps the original clinical worklists. Lab-only and Radiology-only report lists exclude the other department. Rebuilding the hospital preserves the newest installed vendor grant, even if the original environment token or profile lists older modules.

After a vendor change, hospital users should use **Refresh application** or reload to refresh navigation and permissions. Every API request checks the current grant immediately; an already-open screen cannot retain server access after revocation.

## SAVEON one-year seed package

`deployment/hospitals/saveon.json` specifies `subscription.term_years: 1` for OPD, Billing, Laboratory and Radiology. Issue the deployment seed license on the vendor machine:

```sh
PYTHONPATH=. .venv/bin/python scripts/hospital_license.py issue \
  --private-key /secure/vendor-private.pem \
  --profile ../deployment/hospitals/saveon.json \
  --output /secure/saveon.license
```

This fixes expiry at the calendar anniversary of issuance (February 29 uses February 28). Give the hospital the matching public key and this signed token through `LICENSE_PUBLIC_KEY` and `HMS_LICENSE_TOKEN`, or `HMS_LICENSE_FILE` for direct provisioning. DigitalOcean Compose uses the token in its private `.env`. Keep the private key outside the repository and hospital deployment. Restarting or reseeding does not issue another license or extend its term.

The local SAVEON database was renewed on December 20, 2026, through December 20, 2027. Its replacement local vendor signing key and seed token are stored outside the repository in `~/.config/hms/vendor/`; only the public key and signed token are configured in the local backend environment. This local renewal does not update a remote deployment automatically.

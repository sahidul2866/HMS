# Save On Health Care — DigitalOcean package

**Live production uses `compose.production.yml` and GitHub Actions; see `docs/SAVEON_PRODUCTION.md`. Do not run the separate, earlier manual Compose project against the live deployment.**

This package targets an Ubuntu DigitalOcean Droplet with Docker Compose. It prepares one isolated SAVEON deployment with Billing (`M10`), OPD (`M08`), manual Laboratory (`M16`) and Radiology (`M18`) reporting, PostgreSQL persistence, HTTPS through Caddy, and a shared logo/address on printed documents. It has not been deployed to a live server.

## Single-Droplet mode (no external LIS or PACS)

The only services are `db`, `api`, `web` and `gateway`. All run on one Ubuntu Droplet. Compose explicitly sets `PACS_ENABLED=false` and `LIS_INTEGRATION_ENABLED=false`; no Orthanc, DICOM viewer, analyzer bridge, external LIS server or managed database is deployed. Laboratory orders/manual results, radiology reports, sample collection and report delivery remain in this application. Machine simulators/import endpoints and PACS linking/upload/viewer endpoints are unavailable. PACS controls and the LIS Simulator navigation are hidden in this frontend build. Purchased modules remain unchanged.

For initial light usage, start with 2 GB RAM and monitor memory/disk. Production workload capacity has not been load-tested. The deployment script builds images serially; building on a larger machine or CI and transferring images reduces memory pressure. Logs rotate at 10 MB per file with three files per service. Image/database/report growth and backups still need disk monitoring.

## Quick setup

Install Docker Engine with the Compose plugin and Python 3 on the Ubuntu Droplet. Point a domain at its IPv4, permit SSH/80/443 in the cloud firewall, and keep API/PostgreSQL ports private. Copy the repository, official logo, matching public key and renewed signed license to the server. Keep the signing private key on the vendor computer.

From the repository root:

```sh
python3 deployment/digitalocean/configure.py \
  --domain hms.YOUR_DOMAIN \
  --email YOUR_ADMIN_EMAIL \
  --public-key /secure/vendor-public.pem \
  --license /secure/saveon.license
sh deployment/digitalocean/deploy.sh
```

Configuration prompts for the initial admin password and creates `.env` with mode 0600 and fresh database/application secrets. It refuses to overwrite existing settings. Use the one-year SAVEON license issued by the vendor tooling; provisioning installs its fixed expiry and never extends it on restart. The script checks the official logo before building. Open `https://hms.YOUR_DOMAIN/#/auth/login`, sign in as `saveon_admin`, and change the temporary password.

Back up before updates and copy backups to separate storage:

```sh
sh deployment/digitalocean/backup.sh /var/backups/saveon
```

This writes a private PostgreSQL custom-format dump. Keep the `.env` and uploaded assets in your recovery plan too. Restore into a separate test database first using `pg_restore`; never replace a live hospital database without a verified recovery plan. Do not use `down -v` on production.

## Hospital details

The confirmed English/Bangla name, address and directions are in `deployment/hospitals/saveon.json`. Its fixed hospital ID is `2bede456-25ab-5c0a-bdac-e1b7c78adb1a`. Use this exact ID when the vendor issues the license.

The profile includes the three advertised helplines and opening hours. See the [photo review notes](../hospitals/saveon-review.md) for the directory import, service prices awaiting confirmation, and original source references. The frontend build requires the supplied logo at `frontend/src/assets/hospital/saveon-logo.jpg`. Visiting physicians appear in a directory. Staff accounts and bookable schedules require separate onboarding.

## First deployment

1. Point the hospital domain's DNS to the Droplet. Install Docker/Compose using the normal server provisioning process and allow HTTP/HTTPS traffic. Keep PostgreSQL and the API private to the Compose network.
2. Copy `deployment/digitalocean/.env.example` to `.env` in the same directory and fill every blank. Use a new strong database password and application secret, the real administrator email, and an initial administrator password of at least 12 characters. URL-encode the database password in `DATABASE_URL`.
3. Set `LICENSE_PUBLIC_KEY` to the vendor's public RSA PEM key (literal `\n` line breaks are supported). Set `HMS_LICENSE_TOKEN` to a valid signed SAVEON license purchasing exactly `M08`, `M10`, `M16` and `M18`. Keep the private signing key away from the Droplet.
4. From the repository root run:

```sh
docker compose --env-file deployment/digitalocean/.env \
  -f deployment/digitalocean/compose.yml up -d --build
```

5. Check startup:

```sh
docker compose --env-file deployment/digitalocean/.env \
  -f deployment/digitalocean/compose.yml logs --tail=100 api
```

Then open `https://YOUR_DOMAIN/#/auth/login`, sign in as `saveon_admin`, change the temporary password, check **Hospital subscription**, and verify a prescription/invoice preview.

## Automatic required data

The API container runs Alembic migrations and `app.scripts.provision_hospital` before starting. A failed migration or first activation prevents the API from serving traffic. Provisioning is serialized and repeatable:

- Creates the SAVEON branch, Administration/OPD/Billing/Laboratory/Radiology departments, access-control definitions and initial administrator.
- Creates hospital-specific invoice and prescription profiles plus the OPD billing category.
- Adds only explicitly confirmed services from the hospital profile and activates the signed Billing + OPD + full Diagnostics subscription.
- Creates no demo patients, appointments, invoices, payments or stock.
- Preserves existing passwords, access changes, prices and operator-edited profiles on deployment retries.
- After an installed license expires, restarts still serve authentication/license recovery while operational APIs remain blocked.

On the first release with the December 2026 directory enabled, provisioning installs the visiting physicians, rooms and diagnostic catalog in the Save On branch. Existing charges are preserved. Tests without a clear rate stay inactive. Subsequent restarts skip the import, including when the directory has been disabled by staff.

## Updates and backups

The database is held in the persistent `postgres_data` volume. Back it up before releases. Rebuilding/restarting services repeats migrations and provisioning without replacing existing operational records. Do not run `docker compose down -v` against a live hospital: that removes its database volume.

The frontend API URL is `/api/v1` through the same HTTPS origin. Frontend branding is built from the SAVEON profile. To change branding, update the confirmed profile/asset and rebuild the frontend; the print header is shared across prescriptions, invoices, receipts, confirmations, reports and labels.

## Verification performed locally

- An empty database migrated through `20261212_0087` and provisioned successfully under production settings with the four-module SAVEON package.
- Hospital provisioning tests verify repeatability, unchanged administrator credentials, zero demo transactions, hospital-ID checks, required initial license, and recovery after expiry.
- The frontend compiles with SAVEON branding.
- The print-layout harness checks the exact Bangla address, logo-path references, every invoice copy and multipage prescription content. It uses placeholder image bytes only inside the test harness; the real logo asset is still pending.
- Isolated API/database build, empty-database bootstrap, authenticated browser workflows and restart preservation have been tested locally. The production frontend container and live HTTPS remain pending the official logo/domain/configuration. See `docs/SAVEON_DROPLET_DEPLOYMENT.md` for this mode’s latest checks.

## Vendor administration

Run the separate vendor console described in `docs/HOSPITAL_LICENSING.md` on vendor-controlled infrastructure. Its Super Admin grants/removes modules, changes expiry or suspends a hospital by issuing and optionally delivering a new signed license. Hospital administrators cannot sign grants. Keep the vendor signing key and vendor data directory off the hospital Droplet. The installed grant remains authoritative across restarts; an old `HMS_LICENSE_TOKEN` cannot restore revoked modules.

## Live IP deployment and automatic updates

The production variant is `compose.production.yml`, controlled by the root-owned `/usr/local/sbin/saveon-deploy` on the Droplet. Production environment values live only at `/opt/saveon/production.env` (0600). Its Caddy configuration requests a publicly trusted short-lived certificate for the IP and renews it automatically; no browser certificate exception is needed.

`.github/workflows/saveon-production.yml` runs on pushes to **save_on**. It tests the backend against disposable PostgreSQL, builds amd64 API/frontend images on GitHub-hosted runners, and transfers the compressed images over pinned-host-key SSH. The production environment accepts only that branch. The dedicated SSH credential permits only `deploy <SHA>`, with shell/PTY/forwarding disabled; the controller verifies that SHA is the current remote branch head. No GitHub token or license signing private key is installed on the Droplet. Production environment values stay in its private environment file and are never passed to GitHub.

Before every update the controller creates a PostgreSQL dump, starts the immutable commit-tagged images and checks trusted public HTTPS. It switches `/opt/saveon/current` only after success. On failure it attempts the previous application images. **Database migrations are not automatically reversed**; backwards-incompatible migrations require a deliberate compatibility/restore plan. Backups do not replace migration review. Concurrent deployments are serialized.

A root-owned daily backup timer retains fourteen daily dumps in `/opt/saveon/backups`. Pre-release dumps are preserved. These backups are on the same Droplet; configure off-Droplet replication to protect against complete server/disk loss. Monitor disk usage, especially pre-release dumps and Docker images. Production has one server and no high availability.

The administrator username is `admin`; `admin@example.com` is the explicitly approved placeholder. The generated initial password is in a local owner-only credentials file and must be changed at first login. Replace the email before enabling email delivery/password recovery.

The official JPG banner provided by the hospital is now included unchanged as `frontend/src/assets/hospital/saveon-logo.jpg`; it replaces the previously missing PNG path.

# Save On Health Care — DigitalOcean package

This package targets an Ubuntu DigitalOcean Droplet with Docker Compose. It prepares one isolated SAVEON deployment with Billing (`M10`), OPD (`M08`), Laboratory (`M16`) and Radiology (`M18`), PostgreSQL persistence, HTTPS through Caddy, and a shared logo/address on printed documents. It has not been deployed to a live server.

## Hospital details

The confirmed English/Bangla name, address and directions are in `deployment/hospitals/saveon.json`. Its fixed hospital ID is `2bede456-25ab-5c0a-bdac-e1b7c78adb1a`. Use this exact ID when the vendor issues the license.

The profile includes the three advertised helplines and opening hours. The [photo review notes](../hospitals/saveon-review.md) cover the separate local directory import and prices awaiting confirmation. Provisioning alone does not import this catalog. Place the original supplied logo at `frontend/src/assets/hospital/saveon-logo.png`. The frontend image build deliberately fails if that official asset is absent. Doctor accounts and schedules await confirmed onboarding details.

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

Hospital admin details, phone numbers, doctors, fees and the commercial expiry are intentionally not fabricated. An empty service list means services must be configured before live billing.

## Updates and backups

The database is held in the persistent `postgres_data` volume. Back it up before releases. Rebuilding/restarting services repeats migrations and provisioning without replacing existing operational records. Do not run `docker compose down -v` against a live hospital: that removes its database volume.

The frontend API URL is `/api/v1` through the same HTTPS origin. Frontend branding is built from the SAVEON profile. To change branding, update the confirmed profile/asset and rebuild the frontend; the print header is shared across prescriptions, invoices, receipts, confirmations, reports and labels.

## Verification performed locally

- An empty database migrated through `20261212_0087` and provisioned successfully under production settings with the four-module SAVEON package.
- Hospital provisioning tests verify repeatability, unchanged administrator credentials, zero demo transactions, hospital-ID checks, required initial license, and recovery after expiry.
- The frontend compiles with SAVEON branding.
- The print-layout harness checks the exact Bangla address, logo-path references, every invoice copy and multipage prescription content. It uses placeholder image bytes only inside the test harness; the real logo asset is still pending.
- Compose configuration and entrypoint shell syntax validate. Container build/start and live HTTPS checks remain pending the real logo/configuration and access to a running Docker host.

## Vendor administration

Run the separate vendor console described in `docs/HOSPITAL_LICENSING.md` on vendor-controlled infrastructure. Its Super Admin grants/removes modules, changes expiry or suspends a hospital by issuing and optionally delivering a new signed license. Hospital administrators cannot sign grants. Keep the vendor signing key and vendor data directory off the hospital Droplet. The installed grant remains authoritative across restarts; an old `HMS_LICENSE_TOKEN` cannot restore revoked modules.

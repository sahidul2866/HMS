# SAVEON single-Droplet deployment — 20 December 2026

The package runs frontend (Nginx), FastAPI, PostgreSQL and Caddy HTTPS on one Droplet. It deploys **no external LIS server, PACS/Orthanc or DICOM viewer**. The existing four-module subscription keeps manual diagnostics catalog/orders/results, sample collection and report delivery alongside OPD and Billing.

## Deployment files

- `deployment/digitalocean/compose.yml`: private API/database, persistent database/TLS volumes, disabled PACS/LIS integrations and rotated service logs.
- `deployment/digitalocean/configure.py`: creates private `.env` with fresh secrets, public verification key and signed seed license; preserves existing settings by refusing overwrite.
- `deployment/digitalocean/deploy.sh`: validates inputs, builds serially, runs migrations/provisioning and waits for service health.
- `deployment/digitalocean/backup.sh`: writes owner-only PostgreSQL custom-format backups; copy these off the Droplet.
- `deployment/digitalocean/README.md`: setup and operation commands.

The backend blocks machine/PACS endpoints when disabled. The frontend hides the LIS Simulator and PACS controls, and redirects direct LIS Simulator navigation to Laboratory. Manual lab/radiology worklists and report entry remain available.

## Release inputs still required

The official logo is absent at `frontend/src/assets/hospital/saveon-logo.jpg`. Both deploy preflight and the frontend Dockerfile require it. Supply the real domain/admin email and the renewed signed license plus matching PUBLIC key through the configuration command. Never copy the signing PRIVATE key to the Droplet. Configure real doctor schedules and service prices before use.

The local one-year license issued on December 20, 2026 expires December 20, 2027; its term remains fixed during redeployment. The local application and a future remote Droplet have separate environment files and databases.

A 2 GB Droplet is a starting estimate for light traffic, not a measured capacity guarantee. On-server builds can need more memory; prebuild images or temporarily resize if needed. PACS images are excluded from this deployment. A real domain/Droplet was not supplied, so public DNS/HTTPS is not yet verified.

## Validation

- **63 backend checks passed**, including license/provisioning, standalone diagnostics, result integrity, disabled integration guards and private configuration generation.
- Frontend production build passed with the LIS Simulator hidden. Compose configuration validates exactly four services, disabled integrations and no exposed database port. Deployment/backup shell syntax checks passed.
- The production API Docker image built. Empty PostgreSQL migrated through `20261212_0087`, seeded one administrator and five departments, and initially contained zero patients/invoices.
- **38 real authenticated Chrome screen visits passed** against the production API. Billing reports, OPD prescription signing, manual Lab/Radiology reporting and report delivery remained functional. Disabled LIS/PACS endpoints returned 503; simulator navigation was absent and the Radiology summary reported PACS disabled. No unexpected API errors or browser exceptions were recorded.
- Restart preserved changed credentials and clinical/financial data. The isolated Compose project, test database volume and temporary credentials were removed. Existing local hospital credentials/data were not changed by these tests.
- The first Docker attempt exhausted local disk space and left an incomplete cached image. After restarting Docker and removing the failed test image/unused build cache, a clean rebuild and complete workflow check passed. A preliminary host-served browser regression timed out; the final real-authentication container acceptance run above passed.
- The full frontend Docker image and public HTTPS are **not yet verified** because the official logo and target domain/server configuration are missing. This is a prepared deployment package, not a completed remote deployment.

Sanitized evidence is in [testing/saveon-droplet](testing/saveon-droplet). All acceptance records/screenshots are synthetic. No private key, license token or credentials are included.

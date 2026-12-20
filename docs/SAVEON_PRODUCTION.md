# SAVEON production deployment

Target: `https://134.209.153.44` (Bangalore, Ubuntu 24.04, 1 vCPU / 1 GB RAM with 2 GB swap).

Status: deployment being verified. See `deployment/digitalocean/README.md` for architecture, automatic update and recovery behavior.

Production contains frontend, FastAPI, PostgreSQL and Caddy only. External LIS and PACS are disabled; manual diagnostics remain available. The subscription is fixed through December 20, 2027. The hospital-provided JPG is included unchanged.

Pushes to `save_on` trigger `.github/workflows/saveon-production.yml`. GitHub builds and tests images; the Droplet does not compile source. GitHub environment `saveon-production` restricts credentials to this branch. Its SSH key permits only the root-owned release command, with the host key pinned. Production secrets and the vendor signing key are not committed; the vendor signing key stays off the server.

A failed deployment attempts prior application images and retains its database backup. Schema migrations are not automatically downgraded. Before-release dumps and fourteen daily local restore points live in `/opt/saveon/backups`; off-Droplet replication is not configured. This single-server setup has no failover.

Initial username: `admin`. Email: approved placeholder `admin@example.com`. The temporary password is in `.runtime/production/admin-credentials.json` on the operator's computer (0600); it must be changed on first login. No password is documented in Git.

## Security controls

The production API runs as a non-root user with a read-only root filesystem, all Linux capabilities dropped, a process limit and a temporary filesystem for scratch data. Containers cannot gain new privileges. Only the gateway publishes HTTP/HTTPS ports; PostgreSQL and the API stay on the private Compose network. SSH is key-only and the automatic-release key is restricted to the release controller.

PostgreSQL uses separate principals: `saveon` for database administration/backup, `saveon_owner` (non-superuser) for repo migrations/provisioning, and `saveon_app` for runtime table operations. The API environment omits database-superuser credentials. Startup removes the migration connection string from the running API process before executing Uvicorn. Host environment files are root-owned 0600; they are not in Git, Docker build context or GitHub artifacts. Secrets needed by a running service necessarily remain available to that service/host administrators; this is not protection against a compromised host root account.

Runtime Python dependencies have a complete hash-locked requirement set. The frontend uses its committed npm lockfile. Dependency audits gate releases; source credential scanning and runtime-image scans run in the build job. Image scanning blocks fixable high/critical findings. The production deploy credential is available only in the separate deployment job. These controls reduce known risks and do not constitute a guarantee against unknown vulnerabilities or a full penetration test.

Before-release and daily PostgreSQL dumps are encrypted with age. Only the recipient public key is on the server; the recovery private identity is kept on the operator computer at `~/.config/hms/backup/saveon-identity.txt` (0600). Preserve this identity securely: without it the encrypted backups cannot be restored. Automated replication to independent storage remains to be configured. The live database uses ordinary PostgreSQL storage on the private persistent volume; database-level encryption of every stored field is not claimed.

Both images are rebuilt for every push. The API startup runs `alembic upgrade head` from that commit with the migration role before serving requests, and idempotent provisioning preserves existing passwords/records. Never use `docker compose down -v` on this production project.

Validation after dependency updates: 546 backend tests passed, 14 optional checks skipped; frontend production build passed; Python and npm dependency audits reported zero known findings. The older Karma unit target contains stale OPD/prescription test contracts from before the merged frontend changes and currently does not compile. It has not been represented as passing; real authenticated browser acceptance is a separate release gate for current workflows.

Source scanning identified hard-coded API/SMS keys in unused `LIS/LIS_CPH_Code` examples. Current source now requires `LIS_API_KEY`/`SMS_API_KEY` from the operator environment instead. These legacy examples are not in the hospital images. If the original values were active external-service credentials, their owner must revoke/rotate them; historical public Git commits still contain the original values. Repository history was not rewritten. Two scanner matches in a backend test were synthetic payment idempotency keys and have narrow inline scanner annotations.

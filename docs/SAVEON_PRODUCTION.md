# SAVEON production deployment

Target: `https://134.209.153.44` (Bangalore, Ubuntu 24.04, 1 vCPU / 1 GB RAM with 2 GB swap).

Status: deployment being verified. See `deployment/digitalocean/README.md` for architecture, automatic update and recovery behavior.

Production contains frontend, FastAPI, PostgreSQL and Caddy only. External LIS and PACS are disabled; manual diagnostics remain available. The subscription is fixed through December 20, 2027. The hospital-provided JPG is included unchanged.

Pushes to `save_on` trigger `.github/workflows/saveon-production.yml`. GitHub builds and tests images; the Droplet does not compile source. GitHub environment `saveon-production` restricts credentials to this branch. Its SSH key permits only the root-owned release command, with the host key pinned. Production secrets and the vendor signing key are not committed; the vendor signing key stays off the server.

A failed deployment attempts prior application images and retains its database backup. Schema migrations are not automatically downgraded. Before-release dumps and fourteen daily local restore points live in `/opt/saveon/backups`; off-Droplet replication is not configured. This single-server setup has no failover.

Initial username: `admin`. Email: approved placeholder `admin@example.com`. The temporary password is in `.runtime/production/admin-credentials.json` on the operator's computer (0600); it must be changed on first login. No password is documented in Git.

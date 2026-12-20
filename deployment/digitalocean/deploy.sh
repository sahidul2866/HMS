#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"
test -s deployment/digitalocean/.env || { echo 'Run deployment/digitalocean/configure.py first.' >&2; exit 1; }
test -s frontend/src/assets/hospital/saveon-logo.jpg || { echo 'Add the official SAVEON logo at frontend/src/assets/hospital/saveon-logo.jpg before release.' >&2; exit 1; }
docker compose --env-file deployment/digitalocean/.env -f deployment/digitalocean/compose.yml config --quiet
# Serial builds reduce peak memory on a small Droplet.
docker compose --env-file deployment/digitalocean/.env -f deployment/digitalocean/compose.yml build api
docker compose --env-file deployment/digitalocean/.env -f deployment/digitalocean/compose.yml build web
docker compose --env-file deployment/digitalocean/.env -f deployment/digitalocean/compose.yml up -d --wait --wait-timeout 240
docker compose --env-file deployment/digitalocean/.env -f deployment/digitalocean/compose.yml ps

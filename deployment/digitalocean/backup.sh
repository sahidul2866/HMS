#!/bin/sh
set -eu
umask 077
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"
DESTINATION=${1:?Usage: backup.sh /absolute/path/to/backup-directory}
case "$DESTINATION" in /*) ;; *) echo 'Use an absolute backup directory.' >&2; exit 1;; esac
mkdir -p "$DESTINATION"
FILE="$DESTINATION/saveon-$(date -u +%Y%m%dT%H%M%SZ)-$$.dump"
trap 'rm -f "$FILE.partial"' EXIT HUP INT TERM
docker compose --env-file deployment/digitalocean/.env -f deployment/digitalocean/compose.yml exec -T db pg_dump -U saveon -d saveon -Fc > "$FILE.partial"
test -s "$FILE.partial"
mv "$FILE.partial" "$FILE"
echo "Database backup: $FILE"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source ./context.sh
umask 077
mkdir -p ../../backups
file=$(mktemp ../../backups/deskflow-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXXXX)
docker compose exec -T -u postgres db pg_dump -Fc -d deskflow \
    --exclude-table-data=public.sessions --exclude-table-data=public.backend_approvals > "$file"
docker compose exec -T -u postgres db pg_restore -l < "$file" >/dev/null
mv "$file" "$file.dump"
realpath "$file.dump"

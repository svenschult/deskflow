#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source ./context.sh
[[ $1 =~ ^deskflow-[0-9]{8}T[0-9]{6}Z-[a-zA-Z0-9]{8}\.dump$ ]]
file="../../backups/$1"
test -s "$file"
target="restore_$(openssl rand -hex 8)"
pg() { docker compose exec -T -u postgres db "$@"; }
pg createdb -T template0 "$target"
pg psql -v ON_ERROR_STOP=1 -d "$target" -c "REVOKE ALL ON DATABASE $target FROM PUBLIC"
pg pg_restore --exit-on-error --single-transaction -d "$target" < "$file"
pg psql -v ON_ERROR_STOP=1 -d "$target" -c 'SELECT (SELECT count(*) FROM accounts) AS konten, (SELECT count(*) FROM roles) AS rollen, (SELECT count(*) FROM sessions) AS sitzungen, (SELECT count(*) FROM backend_approvals) AS freigaben'
echo "$target"

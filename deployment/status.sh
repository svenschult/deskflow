#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source ./context.sh
docker compose ps
curl --fail --silent --show-error --retry 4 --retry-connrefused --noproxy '*' \
  --cacert ../../private/ca.crt --resolve localhost:443:10.0.2.15 https://localhost/api/v1/status
echo
docker compose exec -T -u postgres db psql -d deskflow -v ON_ERROR_STOP=1 -c 'SELECT version_num FROM alembic_version' -c "SELECT usename,ssl,version FROM pg_stat_activity JOIN pg_stat_ssl USING(pid) WHERE usename='deskflow'"

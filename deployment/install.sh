#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
test "$(hostname)" = deskflow-server
ip -4 addr show eth0 | grep -q 'inet 10.0.2.15/24'
source ./context.sh
if [[ ! -d ../../private ]]; then
    mkdir ../../private
    (
        cd ../../private
        for f in rootpw owner runtime; do openssl rand -hex 32 > "$f"; done
        chown 10001:999 owner runtime
        chmod 640 owner runtime
        chown 999:999 rootpw
        openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 730 \
          -subj '/CN=DeskFlow Lab CA' -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
          -addext 'keyUsage=critical,keyCertSign,cRLSign' -keyout ca.key -out ca.crt
        for service in db api web; do
            case "$service" in
                db) uid=999; san=DNS:db ;;
                api) uid=10001; san=DNS:api,DNS:localhost ;;
                web) uid=101; san=DNS:localhost,IP:127.0.0.1 ;;
            esac
            openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
              -keyout "$service.key" -subj "/CN=$service" |
              openssl x509 -req -CA ca.crt -CAkey ca.key -days 180 -out "$service.crt" \
              -extfile <(printf 'subjectAltName=%s\nextendedKeyUsage=serverAuth\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n' "$san")
            chown "$uid" "$service.key"
        done
        chmod 644 *.crt
    )
fi
for file in ca.key rootpw owner runtime db.key api.key web.key; do test -s "../../private/$file"; done
openssl verify -CAfile ../../private/ca.crt ../../private/{web,db,api}.crt
docker compose config -q
docker compose build api
docker compose up -d --wait db
if docker compose ps --status running --services | grep -qx api; then
    bash backup.sh
    docker compose stop proxy api
fi
docker compose run --rm -T migrate
docker compose exec -T -u postgres db psql -v ON_ERROR_STOP=1 -d deskflow <<'SQL'
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO deskflow;
REVOKE ALL ON alembic_version FROM deskflow;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO deskflow;
SQL
docker compose up -d --wait api proxy
bash status.sh

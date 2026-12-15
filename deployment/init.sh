#!/bin/bash
set -eu
export OWNER_PASSWORD="$(cat /run/owner)"
export APP_PASSWORD="$(cat /run/runtime)"
psql -v ON_ERROR_STOP=1 -U postgres -d deskflow <<'SQL'
\getenv ownerpass OWNER_PASSWORD
\getenv apppass APP_PASSWORD
CREATE ROLE deskflow_owner LOGIN PASSWORD :'ownerpass';
CREATE ROLE deskflow LOGIN PASSWORD :'apppass';
REVOKE ALL ON DATABASE deskflow FROM PUBLIC;
GRANT CONNECT ON DATABASE deskflow TO deskflow_owner, deskflow;
GRANT CREATE ON SCHEMA public TO deskflow_owner;
SQL
unset OWNER_PASSWORD APP_PASSWORD

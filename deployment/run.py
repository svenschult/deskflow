"""Liest ausschließlich das Kennwort der jeweiligen Containerrolle."""

import os
import sys
from pathlib import Path

role = os.environ.get("DB_ROLE", "deskflow")
password = Path("/run/password").read_text().strip()
os.environ["DESKFLOW_DATABASE_URL"] = (
    f"postgresql+psycopg://{role}:{password}@db/deskflow"
    "?sslmode=verify-full&sslrootcert=/run/ca.crt"
)
commands = {
    "serve": [
        "uvicorn",
        "deskflow.server.api:create_app",
        "--factory",
        "--host",
        "0.0.0.0",
        "--no-access-log",
        "--no-proxy-headers",
        "--ssl-keyfile",
        "/run/api.key",
        "--ssl-certfile",
        "/run/api.crt",
    ],
    "migrate": ["alembic", "upgrade", "head"],
    "admin": ["deskflow.server.bootstrap"],
    "recover": ["deskflow.server.recover"],
}
os.execv(sys.executable, [sys.executable, "-m", *commands[sys.argv[1]]])

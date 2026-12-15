import os

import sqlalchemy as sa
from sqlalchemy.engine import make_url


def database() -> sa.Engine:
    url = os.getenv("DESKFLOW_DATABASE_URL")
    if url:
        try:
            cfg = make_url(url)
        except (ValueError, sa.exc.ArgumentError):
            raise RuntimeError("Ungültige Datenbankadresse.") from None
    else:
        cfg = sa.URL.create(
            "postgresql+psycopg",
            username="deskflow",
            password=os.getenv("POSTGRES_PASSWORD"),
            host=os.getenv("DESKFLOW_DB_HOST", "127.0.0.1"),
            database="deskflow",
        )
    if cfg.drivername != "postgresql+psycopg" or not cfg.password or not cfg.database:
        raise RuntimeError("PostgreSQL-Zugang unvollständig.")
    if (
        cfg.host not in ("localhost", "127.0.0.1", "::1")
        and cfg.query.get("sslmode") != "verify-full"
    ):
        raise RuntimeError("Externe Datenbank erfordert TLS mit Zertifikatsprüfung.")
    return sa.create_engine(
        cfg,
        hide_parameters=True,
        pool_pre_ping=True,
        pool_timeout=5,
        connect_args={"connect_timeout": 5, "options": "-c statement_timeout=10000"},
    )

"""Zugriffsprüfung ausschließlich mit fiktiven Konten im Arbeitsspeicher."""

import secrets
import sqlite3

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from deskflow.permissions import ADMIN, ROLES
from deskflow.server import quarantine
from deskflow.server.api import create_app
from deskflow.server.schema_v1 import accounts, membership, metadata, roles, sessions
from deskflow.server.schema_v2 import approvals, credentials
from deskflow.server.schema_v2 import metadata as backend
from deskflow.server.security import bootstrap, verify


@pytest.fixture
def source():
    engine = sa.create_engine(
        "sqlite://",
        poolclass=sa.pool.StaticPool,
        connect_args={"check_same_thread": False},
    )
    pw, key = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    try:
        with engine.begin() as c:
            c.exec_driver_sql("PRAGMA foreign_keys=ON")
            metadata.create_all(c)
            backend.create_all(c)
            c.execute(
                roles.insert(),
                [{"name": n, "permissions": sorted(p)} for n, p in ROLES.items()],
            )
            bootstrap(c, "alpha", pw)
        with TestClient(create_app(engine)) as client:
            login = {"username": "alpha", "password": pw}
            token = client.post("/api/v1/login", json=login).json()["token"]
            client.headers["Authorization"] = "Bearer " + token
            approval = client.post(
                "/api/v1/backend/setup", json={"current": pw, "password": key}
            ).json()["approval"]
            client.headers["X-DeskFlow-Backend"] = approval
            assert client.post(
                "/api/v1/users",
                json={
                    "username": "beta",
                    "display": "Beta",
                    "active": True,
                    "roles": [ADMIN],
                    "password": pw,
                },
            ).is_success
            assert client.get("/api/v1/users").status_code == 200
            headers = {
                k: client.headers[k] for k in ("Authorization", "X-DeskFlow-Backend")
            }
        with engine.connect() as c:
            yield c.connection.driver_connection, headers, pw, key
        with TestClient(create_app(engine)) as client:
            assert client.get("/api/v1/users", headers=headers).status_code == 200
    finally:
        engine.dispose()


def test_quarantine_denies_old_access(source):
    db, headers, pw, key = source
    with quarantine.quarantined_fixture(db) as target:
        with target.connect() as c:
            rows = c.execute(sa.select(accounts)).all()
            assert len(rows) == 2
            for row in rows:
                assert not row.active and row.must_change and row.change_until is None
                assert not verify(row.password_hash, pw)
            for table in (sessions, approvals, credentials, membership):
                assert not c.execute(sa.select(table)).first()
            assert all(p == [] for p in c.scalars(sa.select(roles.c.permissions)))
            with pytest.raises(ValueError):
                bootstrap(c, "neu", pw)
        with TestClient(create_app(target)) as client:
            for name in ("alpha", "beta"):
                assert (
                    client.post(
                        "/api/v1/login", json={"username": name, "password": pw}
                    ).status_code
                    == 401
                )
            for path in ("me", "users", "roles", "settings"):
                assert client.get("/api/v1/" + path, headers=headers).status_code == 401
            assert (
                client.post(
                    "/api/v1/backend/login", headers=headers, json={"password": key}
                ).status_code
                == 401
            )


def test_quarantine_rollback(source, monkeypatch):
    db, *_ = source
    original = quarantine.revoke
    calls = []
    rollbacks = []

    def fail_second(c, uid):
        calls.append(uid)
        if len(calls) == 1:
            c.connection.driver_connection.set_trace_callback(
                lambda sql: rollbacks.append(True) if sql == "ROLLBACK" else None
            )
        if len(calls) == 2:
            assert (
                c.scalar(
                    sa.select(sa.func.count())
                    .select_from(accounts)
                    .where(accounts.c.active)
                )
                == 1
            )
            raise sqlite3.OperationalError("Testmarker")
        original(c, uid)

    monkeypatch.setattr(quarantine, "revoke", fail_second)
    with (
        pytest.raises(quarantine.QuarantineError, match="gesperrt") as error,
        quarantine.quarantined_fixture(db),
    ):
        pytest.fail("Teilziel übergeben")
    assert len(calls) == 2 and error.value.__context__ is None
    assert rollbacks == [True]


def test_quarantine_rejects_busy_source(source):
    db, *_ = source
    db.execute("BEGIN")
    try:
        with (
            pytest.raises(quarantine.QuarantineError),
            quarantine.quarantined_fixture(db),
        ):
            pytest.fail("Offene Transaktion übernommen")
    finally:
        db.rollback()


def test_quarantine_rejects_attachment(source):
    db, *_ = source
    db.execute("ATTACH DATABASE ':memory:' AS other")
    with pytest.raises(quarantine.QuarantineError), quarantine.quarantined_fixture(db):
        pytest.fail("Angehängte Datenbank akzeptiert")


def test_quarantine_rejects_previous_schema():
    engine = sa.create_engine("sqlite://")
    try:
        metadata.create_all(engine)
        with engine.begin() as c:
            bootstrap(c, "alt", secrets.token_urlsafe(24))
        with (
            engine.connect() as c,
            pytest.raises(quarantine.QuarantineError),
            quarantine.quarantined_fixture(c.connection.driver_connection),
        ):
            pytest.fail("Altes Schema übergeben")
    finally:
        engine.dispose()

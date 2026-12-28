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


def assert_closed(client, headers, pw):
    assert client.get("/api/v1/status").status_code == 503
    assert client.get("/api/v1/users", headers=headers).status_code == 503
    assert (
        client.post(
            "/api/v1/login", json={"username": "alpha", "password": pw}
        ).status_code
        == 503
    )


def test_restore_barrier(source):
    from deskflow.server.restore import RestoreController

    db, headers, pw, _ = source
    db.execute("CREATE TABLE restored_approval(allowed INTEGER)")
    db.execute("INSERT INTO restored_approval VALUES (1)")
    db.commit()
    controller = RestoreController()
    with TestClient(controller.api) as client:

        def check():
            assert_closed(client, headers, pw)

        def copy(src, dst):
            check()
            src.backup(dst)
            assert (
                dst.execute("SELECT allowed FROM restored_approval").fetchone()[0] == 1
            )
            assert (
                dst.execute("SELECT count(*) FROM accounts WHERE active").fetchone()[0]
                == 2
            )
            check()

        def verify_report(report):
            check()
            return report.blocked_accounts == 2

        check()
        with controller.restore_fixture(
            db, importer=copy, verify=verify_report
        ) as report:
            assert report.blocked_accounts == 2
            check()
        check()
    with TestClient(RestoreController().api) as fresh:
        assert_closed(fresh, headers, pw)


@pytest.mark.parametrize(
    "fault", ["import", "block", "commit", "unchecked", "verify", "exception"]
)
def test_restore_barrier_failure(source, fault, monkeypatch):
    from deskflow.server.restore import RestoreController

    db, headers, pw, _ = source
    controller = RestoreController()
    rollbacks = []
    checks = []
    with TestClient(controller.api) as client:

        def check():
            assert_closed(client, headers, pw)

        def copy(src, dst):
            src.backup(dst)
            check()
            if fault == "import":
                raise sqlite3.OperationalError("Testmarker")
            if fault == "commit":

                def authorize(action, op, *_):
                    if action == sqlite3.SQLITE_TRANSACTION and op == "COMMIT":
                        return sqlite3.SQLITE_DENY
                    return sqlite3.SQLITE_OK

                dst.set_authorizer(authorize)

        original = quarantine._block

        def block(c):
            if fault == "unchecked":
                return
            original(c)
            check()
            if fault == "block":
                raise sqlite3.OperationalError("Testmarker")

        monkeypatch.setattr(quarantine, "_block", block)

        def after_rollback(pool_conn, record):
            if fault in ("commit", "block"):
                rollbacks.append(
                    pool_conn.execute(
                        "SELECT count(*) FROM accounts WHERE active"
                    ).fetchone()[0]
                )

        sa.event.listen(sa.pool.StaticPool, "checkin", after_rollback)

        def verify_report(report):
            checks.append(report.blocked_accounts)
            check()
            if fault == "exception":
                raise quarantine.QuarantineError("Abbruch")
            return False

        try:
            with (
                pytest.raises(quarantine.QuarantineError),
                controller.restore_fixture(db, importer=copy, verify=verify_report),
            ):
                pytest.fail("Teilübergabe")
        finally:
            sa.event.remove(sa.pool.StaticPool, "checkin", after_rollback)
        assert checks == ([2] if fault in ("verify", "exception") else [])
        assert rollbacks == ([2] if fault in ("commit", "block") else [])
        check()


def test_plan_only(source):
    import hashlib

    from deskflow.permissions import BASE, STAFF
    from deskflow.server.restore import Confirmation, Decision, Plan, RestoreController

    db, headers, pw, _ = source
    controller = RestoreController()
    a = Decision(1, "alpha", "aktiv", (STAFF,), tuple(sorted(BASE | ROLES[STAFF])))
    b = Decision(2, "beta", "gelöscht")
    plan = Plan(hashlib.sha256(db.serialize()).hexdigest(), "a" * 32, 3, (a, b))
    expected = Confirmation(plan.run, 3, plan.checksum())
    assert controller.check_plan(db, expected=expected, load=lambda: plan) == plan
    with TestClient(controller.api) as client:
        assert client.get("/api/v1/users", headers=headers).status_code == 503
        assert (
            client.post(
                "/api/v1/login", json={"username": "alpha", "password": pw}
            ).status_code
            == 503
        )


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "stale",
        "run",
        "snapshot",
        "hash",
        "gap",
        "duplicate",
        "identity",
        "unknown",
        "deleted_rights",
        "admin",
        "rights",
        "adapter",
    ],
)
def test_plan_rejected(source, case):
    import hashlib
    from dataclasses import replace

    from deskflow.server.restore import Confirmation, Decision, Plan, RestoreController

    db, headers, _, _ = source
    a, b = Decision(1, "alpha", "gesperrt"), Decision(2, "beta", "gelöscht")
    plan = Plan(hashlib.sha256(db.serialize()).hexdigest(), "a" * 32, 3, (a, b))
    variants = {
        "gap": (a,),
        "duplicate": (a, a),
        "identity": (a, replace(b, username="alpha")),
        "unknown": (a, replace(b, status="ungeklärt")),
        "deleted_rights": (a, replace(b, roles=(ADMIN,))),
        "admin": (replace(a, status="aktiv", roles=(ADMIN,)), b),
        "rights": (replace(a, status="aktiv", roles=("Mitarbeiter",)), b),
    }
    plan = replace(
        plan,
        decisions=variants.get(case, plan.decisions),
        snapshot="0" * 64 if case == "snapshot" else plan.snapshot,
    )
    expected = Confirmation(
        "b" * 32 if case == "run" else plan.run,
        4 if case == "stale" else 3,
        "0" * 64 if case == "hash" else plan.checksum(),
    )

    def load():
        if case == "adapter":
            raise ValueError("Testmarker")
        return plan

    controller = RestoreController()
    with pytest.raises(quarantine.QuarantineError) as error:
        controller.check_plan(
            db, expected=None if case == "missing" else expected, load=load
        )
    assert error.value.__context__ is None
    with TestClient(controller.api) as client:
        assert client.get("/api/v1/users", headers=headers).status_code == 503

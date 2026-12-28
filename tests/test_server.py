import logging
import os
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from deskflow.permissions import ADMIN, ROLES, STAFF, allowed_scope
from deskflow.server.api import create_app
from deskflow.server.db import database
from deskflow.server.schema_v1 import (
    accounts,
    audit,
    membership,
    metadata,
    roles,
    sessions,
    settings,
)
from deskflow.server.schema_v2 import approvals, credentials
from deskflow.server.schema_v2 import metadata as extra
from deskflow.server.security import bootstrap, verify


@pytest.fixture
def api(tmp_path: Path) -> Iterator[tuple[TestClient, str, sa.Connection]]:
    url = os.getenv("DESKFLOW_TEST_URL")
    if url:
        cfg = sa.engine.make_url(url)
        assert (
            cfg.database == "deskflow_test"
            and cfg.host == "127.0.0.1"
            and cfg.drivername == "postgresql+psycopg"
        )
        engine = sa.create_engine(url)
    else:
        engine = sa.create_engine("sqlite:///" + str(tmp_path / "unit.db"))
        with engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        metadata.create_all(engine)
        extra.create_all(engine)

        with engine.begin() as c:
            c.execute(
                roles.insert(),
                [{"name": k, "permissions": sorted(v)} for k, v in ROLES.items()],
            )
    pw = secrets.token_urlsafe(20)
    # Alle Anfragen dieser Testinstanz laufen in einer rücksetzbaren Transaktion.
    with engine.connect() as conn:
        tx = conn.begin()
        bootstrap(conn, "admin", pw)

        class TestDB:
            def begin(self):
                return transaction(conn)

            def connect(self):
                return transaction(conn)

        with TestClient(create_app(TestDB())) as client:
            yield client, pw, conn
        tx.rollback()
    engine.dispose()


@contextmanager
def transaction(c: sa.Connection) -> Iterator[sa.Connection]:
    with c.begin_nested():
        yield c


def unlock(client: TestClient, pw: str) -> str:
    key = secrets.token_urlsafe(24)
    result = client.post("/api/v1/backend/setup", json={"current": pw, "password": key})
    assert result.status_code == 200
    client.headers["X-DeskFlow-Backend"] = result.json()["approval"]
    return key


def login(client: TestClient, pw: str, name: str = "admin") -> int:
    r = client.post("/api/v1/login", json={"username": name, "password": pw})
    if r.is_success:
        client.headers["Authorization"] = "Bearer " + r.json()["token"]
    return r.status_code


def test_login_logout_expiry(api: tuple) -> None:
    client, pw, c = api
    assert client.get("/api/v1/status").json() == {"status": "ok"}
    assert client.get("/api/v1/me").status_code == 401
    assert login(client, pw) == 200
    user = c.execute(sa.select(accounts)).one()
    assert user.password_hash.startswith("$argon2id$") and verify(
        user.password_hash, pw
    )
    assert c.scalar(sa.select(sessions.c.digest)) != client.headers["Authorization"][7:]
    assert client.post("/api/v1/logout").is_success
    assert client.get("/api/v1/me").status_code == 401
    assert login(client, pw) == 200
    c.execute(sessions.update().values(expires=0))
    assert client.get("/api/v1/me").status_code == 401
    with pytest.raises(ValueError):
        bootstrap(c, "zweites", pw)


def test_throttle(api: tuple) -> None:
    client, pw, _ = api
    for _ in range(5):
        assert login(client, pw + "x") == 401
    assert login(client, pw) == 401
    assert login(client, pw, "unbekannt") == 401


def test_protection(api: tuple) -> None:
    client, pw, c = api
    login(client, pw)
    unlock(client, pw)
    data = {"username": "admin", "display": "Demo", "roles": [ADMIN], "active": False}
    assert client.put("/api/v1/users/1", json=data).status_code in (404, 409)
    uid = client.get("/api/v1/me").json()["id"]
    for change in ({}, {"active": True, "roles": [STAFF]}):
        assert client.put(f"/api/v1/users/{uid}", json=data | change).status_code == 409
    assert client.get("/api/v1/me").json()["roles"] == [ADMIN]
    assert (
        client.put(
            "/api/v1/roles/Mitarbeiter",
            json={"permissions": ["Einstellungen.Konten verwalten"]},
        ).status_code
        == 409
    )
    assert client.put("/api/v1/me", json=data).status_code == 422
    assert client.get("/api/v1/audit").is_success
    assert pw not in client.get("/api/v1/audit").text
    assert c.scalar(sa.select(accounts.c.active))


def test_user_lifecycle(api: tuple) -> None:
    client, pw, c = api
    assert login(client, pw) == 200
    admin = client.headers["Authorization"]
    unlock(client, pw)
    data = {
        "username": "beispiel",
        "display": "Beispiel",
        "roles": [STAFF, "Teamleiter"],
        "active": True,
    }
    uid = client.post("/api/v1/users", json=data | {"password": pw}).json()["id"]
    assert len(set(c.scalars(sa.select(accounts.c.password_hash)))) == 2
    assert len(client.get("/api/v1/users?q=BEIS&active=true").json()["users"]) == 1
    assert login(client, pw, "beispiel") == 200
    assert client.get("/api/v1/me").json() == {"must_change": True}
    new = secrets.token_urlsafe(20)
    assert client.put(
        "/api/v1/password", json={"current": pw, "password": new}
    ).is_success
    assert client.get("/api/v1/me").status_code == 401
    assert login(client, new, "beispiel") == 200
    assert set(client.get("/api/v1/me").json()["roles"]) == set(data["roles"])
    assert client.put("/api/v1/me", json={"display": "Fiktiv"}).is_success
    assert_admin_denied(client, c, 403, "Keine Berechtigung für diese Aktion.")
    assert (
        client.put("/api/v1/me", json={"display": "Demo", "id": 1}).status_code == 422
    )
    headers = {"Authorization": admin}
    endpoint = f"/api/v1/users/{uid}"
    assert client.put(
        endpoint, headers=headers, json=data | {"roles": [STAFF]}
    ).is_success
    assert client.get("/api/v1/me").status_code == 401
    login(client, new, "beispiel")
    assert client.put(
        "/api/v1/roles/Mitarbeiter", headers=headers, json={"permissions": []}
    ).is_success
    assert client.get("/api/v1/me").status_code == 401
    assert client.put(
        endpoint + "/reset", headers=headers, json={"password": pw}
    ).is_success
    assert login(client, new, "beispiel") == 401
    assert login(client, pw, "beispiel") == 200
    assert client.put(
        endpoint, headers=headers, json=data | {"active": False}
    ).is_success
    assert client.get("/api/v1/me").status_code == 401
    assert login(client, pw, "beispiel") == 401


@pytest.mark.parametrize(
    "right", ["Teams.zugeordnete verwalten", "Projekte.zugeordnete verwalten"]
)
def test_scopes(right: str) -> None:
    assert allowed_scope(right, {right}, 1, {right: {1}})
    assert not allowed_scope(right, {right}, 2, {right: {1}})
    assert not allowed_scope(right, ROLES[ADMIN], 1, {right: {1}})


def test_bad_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DESKFLOW_DATABASE_URL", "sqlite://")
    with pytest.raises(RuntimeError):
        database()


def test_server_settings_revoke_sessions(api: tuple) -> None:
    client, pw, _ = api
    login(client, pw)
    key = unlock(client, pw)
    endpoint = "/api/v1/settings"
    assert client.get(endpoint).json()["hours"] == 8
    assert client.put(endpoint, json={"title": "Test", "hours": 9}).status_code == 422
    config = {"title": "Test", "hours": 1}
    assert client.put(endpoint, json=config).is_success
    assert client.get(endpoint).status_code == 401
    login(client, pw)
    client.headers["X-DeskFlow-Backend"] = client.post(
        "/api/v1/backend/login", json={"password": key}
    ).json()["approval"]
    assert client.get(endpoint).json() == config


def test_initial_password_expiry_and_rollback(api: tuple) -> None:
    client, pw, c = api
    login(client, pw)
    unlock(client, pw)
    data = {
        "username": "probe",
        "display": "Demo",
        "password": pw,
        "roles": ["unbekannt"],
        "active": True,
    }
    assert client.post("/api/v1/users", json=data).status_code == 422
    assert len(client.get("/api/v1/users").json()["users"]) == 1
    assert client.post("/api/v1/users", json=data | {"roles": [ADMIN]}).is_success
    uid = client.get("/api/v1/me").json()["id"]
    assert (
        client.put(
            f"/api/v1/users/{uid}",
            json={
                "username": "admin",
                "display": "Demo",
                "active": False,
                "roles": [ADMIN],
            },
        ).status_code
        == 409
    )
    c.execute(
        accounts.update().where(accounts.c.username == "probe").values(change_until=0)
    )
    assert login(client, pw, "probe") == 401


def test_backend_bound_to_personal_session(api: tuple) -> None:
    client, pw, c = api
    login(client, pw)
    for path in ("users", "settings", "roles", "audit"):
        assert client.get("/api/v1/" + path).status_code == 403
    assert (
        client.post(
            "/api/v1/backend/setup", json={"current": pw, "password": pw}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/backend/setup", json={"current": pw + "x", "password": pw + "a"}
        ).status_code
        == 403
    )
    key = unlock(client, pw)
    encoded = c.scalar(sa.select(credentials.c.password_hash))
    assert encoded.startswith("$argon2id$") and verify(encoded, key)
    assert encoded != c.scalar(sa.select(accounts.c.password_hash))
    assert (
        client.post(
            "/api/v1/backend/setup", json={"current": pw, "password": pw + "a"}
        ).status_code
        == 403
    )
    assert (
        client.put(
            "/api/v1/password", json={"current": pw, "password": key}
        ).status_code
        == 409
    )
    assert client.get("/api/v1/users").is_success
    original = client.headers["Authorization"]
    login(client, pw)
    assert client.get("/api/v1/users").status_code == 403
    client.headers["Authorization"] = original
    assert client.post("/api/v1/backend/lock").is_success
    assert client.post("/api/v1/backend/lock").status_code == 403
    assert client.get("/api/v1/users").status_code == 403
    assert client.get("/api/v1/me").is_success
    assert (
        client.post("/api/v1/backend/login", json={"password": key + "x"}).status_code
        == 403
    )
    result = client.post("/api/v1/backend/login", json={"password": key})
    client.headers["X-DeskFlow-Backend"] = result.json()["approval"]
    assert client.get("/api/v1/users").is_success
    assert client.post("/api/v1/logout").is_success
    assert not c.scalar(sa.select(approvals.c.digest))


@pytest.mark.parametrize("column", ["expires", "idle_until"])
def test_expired_backend(api: tuple, column: str) -> None:
    client, pw, c = api
    login(client, pw)
    unlock(client, pw)
    c.execute(approvals.update().values(**{column: 0}))
    assert client.get("/api/v1/users").status_code == 403
    assert client.get("/api/v1/me").is_success


def test_backend_change_and_recovery(api: tuple) -> None:
    from deskflow.server.forms import Reset
    from deskflow.server.recover import recover

    client, pw, c = api
    login(client, pw)
    key = unlock(client, pw)
    assert (
        client.put(
            "/api/v1/backend/password", json={"current": key, "password": pw}
        ).status_code
        == 403
    )
    new = secrets.token_urlsafe(24)
    assert client.put(
        "/api/v1/backend/password", json={"current": key, "password": new}
    ).is_success
    assert client.get("/api/v1/users").status_code == 403
    assert (
        client.post("/api/v1/backend/login", json={"password": key}).status_code == 403
    )
    assert client.post("/api/v1/backend/login", json={"password": new}).is_success
    for _ in range(5):
        assert (
            client.post("/api/v1/backend/login", json={"password": key}).status_code
            == 403
        )
    assert (
        client.post("/api/v1/backend/login", json={"password": new}).status_code == 403
    )
    with pytest.raises(ValueError):
        recover(c, "admin", pw + "x", Reset(password=key))
    recover(c, "admin", pw, Reset(password=key))
    assert client.get("/api/v1/me").status_code == 401
    login(client, pw)
    assert client.post("/api/v1/backend/login", json={"password": key}).is_success


def assert_admin_denied(
    client: TestClient, c: sa.Connection, status: int, detail: str
) -> None:
    def snapshot() -> list:
        return [
            c.execute(sa.select(table).order_by(*table.primary_key.columns)).all()
            for table in (
                accounts,
                membership,
                roles,
                settings,
                sessions,
                approvals,
                credentials,
                audit,
            )
        ]

    uid = c.scalar(sa.select(accounts.c.id).where(accounts.c.username == "admin"))
    assert uid is not None
    target = f"users/{uid}"
    account = {
        "username": "probe",
        "display": "Probe",
        "active": True,
        "roles": [ADMIN],
    }
    password = {"password": secrets.token_urlsafe(24)}
    before = snapshot()
    for method, path, body in [
        ("GET", "users", None),
        ("POST", "users", account | password),
        ("PUT", target, account),
        ("POST", target + "/revoke", None),
        ("PUT", target + "/reset", password),
        ("GET", "roles", None),
        ("PUT", f"roles/{STAFF}", {"permissions": []}),
        ("GET", "settings", None),
        ("PUT", "settings", {"title": "Probe", "hours": 1}),
        ("GET", "audit", None),
    ]:
        response = client.request(method, "/api/v1/" + path, json=body)
        assert response.status_code == status, (method, path)
        assert response.json() == {"detail": detail}, (method, path)
        if snapshot() != before:
            pytest.fail(f"Unerwartete Änderung nach {method} {path}")


@pytest.mark.parametrize(
    "operation", ["remove", "disable", "revoke", "missing", "locked"]
)
def test_admin_revocation(api: tuple, operation: str) -> None:
    client, pw, c = api
    login(client, pw)
    unlock(client, pw)
    headers = {k: client.headers[k] for k in ("Authorization", "X-DeskFlow-Backend")}
    data = {"display": "Demo", "username": "other", "active": True, "roles": [ADMIN]}
    uid = client.post("/api/v1/users", json=data | {"password": pw}).json()["id"]
    login(client, pw, "other")
    assert (
        client.post(
            "/api/v1/backend/setup", json={"current": pw, "password": pw + "x"}
        ).status_code
        == 403
    )
    new = secrets.token_urlsafe(24)
    assert client.put(
        "/api/v1/password", json={"current": pw, "password": new}
    ).is_success
    login(client, new, "other")
    key = unlock(client, new)
    path = f"/api/v1/users/{uid}"
    assert client.get("/api/v1/users").status_code == 200
    if operation in ("missing", "locked"):
        if operation == "missing":
            del client.headers["X-DeskFlow-Backend"]
        else:
            assert client.post("/api/v1/backend/lock").is_success
        assert client.get("/api/v1/me").is_success
        assert_admin_denied(client, c, 403, "Backend gesperrt.")
        return
    if operation == "revoke":
        assert client.post(path + "/revoke", headers=headers).is_success
    else:
        updates = {"roles": [STAFF]} if operation == "remove" else {"active": False}
        assert client.put(path, json=data | updates, headers=headers).is_success
    assert_admin_denied(client, c, 401, "Sitzung ungültig oder abgelaufen.")
    if operation == "disable":
        assert login(client, new, "other") == 401
    assert len(c.execute(sa.select(approvals)).all()) == 1
    if operation == "remove":
        assert login(client, new, "other") == 200
        assert_admin_denied(client, c, 403, "Keine Berechtigung für diese Aktion.")
        assert (
            client.post("/api/v1/backend/login", json={"password": key}).status_code
            == 403
        )


def test_audit_privacy(api: tuple, caplog: pytest.LogCaptureFixture) -> None:
    client, pw, c = api
    caplog.set_level(logging.DEBUG)
    name = "synthetische.probe"
    wrong = secrets.token_urlsafe(24)
    profile = "Vertraulicher Testname"
    errors = []

    def rejected(response, status: int) -> None:
        assert response.status_code == status
        assert response.headers["cache-control"] == "no-store"
        assert set(response.json()) == {"detail"}
        errors.append((response.text, dict(response.headers)))

    for username in ("admin", name):
        rejected(
            client.post(
                "/api/v1/login", json={"username": username, "password": wrong}
            ),
            401,
        )
    assert errors[0][0] == errors[1][0]
    rejected(
        client.post(
            "/api/v1/login",
            json={"username": name, "password": wrong, "extra": profile},
        ),
        422,
    )
    assert login(client, pw) == 200
    token = client.headers["Authorization"].split()[1]
    key = unlock(client, pw)
    approval = client.headers["X-DeskFlow-Backend"]
    assert client.put("/api/v1/me", json={"display": profile}).is_success
    rejected(client.post("/api/v1/backend/login", json={"password": wrong}), 403)
    events = client.get("/api/v1/audit").json()["events"]
    assert all(set(row) == {"id", "at", "actor", "event", "target"} for row in events)
    labels = [row["event"] for row in events]
    assert labels.count("Anmeldung fehlgeschlagen") == 2
    assert {
        "Anmeldung erfolgreich",
        "Backend-Anmeldung erfolgreich",
        "Backend-Authentifizierung fehlgeschlagen",
        "Profil geändert",
    } <= set(labels)
    assert client.post("/api/v1/backend/lock").is_success
    rejected(client.get("/api/v1/audit"), 403)
    rows = c.execute(sa.select(audit)).all()
    outputs = str((events, rows, errors, caplog.text))
    if any(
        value in outputs for value in (name, wrong, profile, pw, token, key, approval)
    ):
        pytest.fail("Vertraulicher Testwert in Audit, Fehlerantwort oder Protokoll")


@pytest.mark.parametrize(
    ("failure", "status", "detail"),
    [
        (sa.exc.SQLAlchemyError, 503, "Datenbank vorübergehend nicht verfügbar."),
        (RuntimeError, 500, "Anfrage konnte nicht verarbeitet werden."),
    ],
)
def test_internal_error(
    api: tuple,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    failure,
    status: int,
    detail: str,
) -> None:
    client, pw, c = api
    before = c.execute(sa.select(audit).order_by(audit.c.id)).all()
    caplog.set_level(logging.DEBUG)

    def fail(conn, *args):
        conn.execute(audit.insert().values(at=1, event="Testeintrag"))
        raise failure("Internes Testdetail " + pw)

    monkeypatch.setattr("deskflow.server.api.login", fail)
    response = client.post("/api/v1/login", json={"username": "admin", "password": pw})
    assert c.execute(sa.select(audit).order_by(audit.c.id)).all() == before
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert response.headers["cache-control"] == "no-store"
    if status == 500:
        assert "Unerwarteter Fehler bei einer API-Anfrage." in caplog.text
    if pw in caplog.text or "Internes Testdetail" in caplog.text:
        pytest.fail("Interne Fehlerdetails im Protokoll")

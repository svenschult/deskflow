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
from deskflow.server.schema_v1 import accounts, metadata, sessions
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
        metadata.create_all(engine)
        from deskflow.server.schema_v1 import roles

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
    for path in ["users", "roles", "audit", "settings"]:
        assert client.get("/api/v1/" + path).status_code == 403
    assert (
        client.put("/api/v1/users/1", json=data | {"roles": [ADMIN]}).status_code == 403
    )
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
    endpoint = "/api/v1/settings"
    assert client.get(endpoint).json()["hours"] == 8
    assert client.put(endpoint, json={"title": "Test", "hours": 9}).status_code == 422
    config = {"title": "Test", "hours": 1}
    assert client.put(endpoint, json=config).is_success
    assert client.get(endpoint).status_code == 401
    login(client, pw)
    assert client.get(endpoint).json() == config


def test_initial_password_expiry_and_rollback(api: tuple) -> None:
    client, pw, c = api
    login(client, pw)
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

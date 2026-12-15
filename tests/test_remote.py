import secrets
from pathlib import Path

import httpx
import pytest
from PySide6.QtCore import QSettings, QThreadPool
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from deskflow.account_views import AccountDialog, Directory, RolePage
from deskflow.client import DEFAULT, Client, ClientError, address
from deskflow.connection import ConnectionDialog
from deskflow.permissions import ADMIN, BASE, ROLES, STAFF
from deskflow.remote import RemoteWindow


class Vault:
    def __init__(self) -> None:
        self.values = {}

    def set_password(self, service: str, key: str, value: str) -> None:
        self.values[service, key] = value

    def get_password(self, service: str, key: str) -> str:
        return self.values[service, key]

    def delete_password(self, service: str, key: str) -> None:
        del self.values[service, key]


def test_profile_update_and_address_isolation() -> None:
    vault = Vault()

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("login"):
            assert "authorization" not in request.headers
            return httpx.Response(200, json={"token": secrets.token_urlsafe(32)})
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "username": "demo",
                    "display": "Demo",
                    "roles": [STAFF],
                    "permissions": [],
                },
            )
        return httpx.Response(200, json={})

    client = Client(DEFAULT, vault, httpx.MockTransport(handle))
    client.login({})
    assert client.request("PUT", "me", {"display": "Demo"}) == {}
    other = Client("https://example.invalid", vault, httpx.MockTransport(handle))
    with pytest.raises(ClientError):
        other.request("GET", "me")
    client.logout()
    assert not vault.values


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://name@example.org",
        "http://127.0.0.1:0",
        "https://example.org/path",
        "ftp://localhost",
        "http://localhost@evil.invalid",
    ],
)
def test_address(url: str) -> None:
    with pytest.raises(ClientError):
        address(url)


@pytest.mark.parametrize(
    "error", [httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError]
)
def test_unavailable(error: type[Exception]) -> None:
    def disconnect(request: httpx.Request) -> httpx.Response:
        raise error("Test")

    client = Client(DEFAULT, Vault(), httpx.MockTransport(disconnect))
    with pytest.raises(ClientError):
        client.request("GET", "status")


def wait(window: RemoteWindow) -> None:
    for _ in range(300):
        QTest.qWait(10)
        if not window.worker.busy:
            return
    pytest.fail("Keine Antwort")


@pytest.mark.parametrize("role", [ADMIN, STAFF])
def test_desktop_session(tmp_path: Path, role: str) -> None:
    app = QApplication.instance() or QApplication(
        ["deskflow", "-platform", "offscreen"]
    )
    settings = QSettings(str(tmp_path / "local.ini"), QSettings.Format.IniFormat)
    settings.setValue("server/aktiv", True)
    vault = Vault()
    token = secrets.token_urlsafe(32)
    user = {
        "username": "demo",
        "display": "Demo",
        "roles": [role],
        "permissions": sorted(BASE | ROLES[role]),
    }
    online = True

    def handle(request: httpx.Request) -> httpx.Response:
        if not online:
            raise httpx.ReadError("Test")
        if request.url.path.endswith("/login"):
            return httpx.Response(200, json={"token": token})
        assert request.headers["Authorization"] == "Bearer " + token
        return httpx.Response(200, json=user)

    client = Client(DEFAULT, vault, httpx.MockTransport(handle))
    window = RemoteWindow(settings, client)
    window.show()
    app.processEvents()
    dialog = ConnectionDialog(window, True, DEFAULT, window.colors)
    dialog.mode.setCurrentIndex(0)
    assert dialog.panel.isHidden()
    dialog.mode.setCurrentIndex(1)
    assert not dialog.panel.isHidden()
    dialog.reject()
    window.username.setText("demo")
    window.password.setText(secrets.token_urlsafe(20))
    window.sign_in()
    wait(window)
    assert window.user == user and client.logged
    assert ("Benutzerverwaltung" in window.buttons) == (role == ADMIN)
    assert ("Aufgaben" in window.buttons) == (role == STAFF)
    assert not hasattr(window, "database")
    for kind in (
        "Mein Profil",
        "Passwort ändern",
        "Konto erstellen",
        "Konto bearbeiten",
        "Passwort zurücksetzen",
    ):
        form = AccountDialog(window, kind, user)
        form.reject()
    if role == ADMIN:
        page = RolePage(
            window,
            {
                "roles": {ADMIN: [], STAFF: []},
                "catalog": sorted(BASE),
                "base": sorted(BASE),
                "system": [],
            },
        )
        page.role.setCurrentText(STAFF)
        assert page.save.isEnabled()
        assert Directory(window, {"users": []}, {}).table.rowCount() == 0
        window.logout()
    else:
        online = False
        window.ping()
    wait(window)
    assert not window.user and not vault.values and settings.value("server/aktiv")
    window.close()
    assert QThreadPool.globalInstance().waitForDone(3000)
    assert token not in (tmp_path / "local.ini").read_text()

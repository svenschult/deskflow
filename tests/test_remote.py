import secrets
import ssl
from pathlib import Path

import httpx
import pytest
from PySide6.QtCore import QSettings, Qt, QThreadPool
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
        "http://192.0.2.1",
        "http://localhost.example.invalid",
        "http://[2001:db8::1]",
        "https://example.invalid?query=test",
        "https://example.invalid#fragment",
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
    assert ("Backend" in window.buttons) == (role == ADMIN)
    assert "Benutzerverwaltung" not in window.buttons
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


@pytest.mark.parametrize(
    "reason",
    [
        "manual",
        "timeout",
        "logout",
        "return",
        "escape",
        "offline",
        "dirty",
        "dirty_close",
        "dirty_escape",
        "dirty_roles",
        "dirty_expire",
        "dirty_logout",
        "dirty_denied",
        "dirty_session",
        "dirty_password",
        "dirty_lock",
        "missing",
        "read",
        "expired",
        "late",
        "write_timeout",
        "write_expired",
        "write_missing",
    ],
)
def test_backend_window(
    tmp_path: Path, reason: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from deskflow.backend import BackendDialog, Tiles
    from deskflow.theme import Size

    app = QApplication.instance() or QApplication(
        ["deskflow", "-platform", "offscreen"]
    )
    settings = QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat)
    vault = Vault()
    token = secrets.token_urlsafe(32)
    grant = secrets.token_urlsafe(32)
    rights = ["Einstellungen.Konten verwalten"]
    user = {
        "username": "demo",
        "display": "Demo",
        "roles": [ADMIN],
        "permissions": rights,
    }
    expired = False
    writes = []
    denied = False
    locked = []
    unlocks = []

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method in ("PUT", "PATCH", "DELETE") or (
            request.method == "POST"
            and not path.endswith(("/login", "/setup", "/lock", "/logout"))
        ):
            writes.append(path)
        if denied and path.endswith("/users"):
            return httpx.Response(403, json={})
        if expired:
            return httpx.Response(401, json={})
        if path.endswith("/backend/login"):
            unlocks.append("login")
            return httpx.Response(200, json={"approval": grant, "permissions": rights})
        if path.endswith("/login"):
            return httpx.Response(200, json={"token": token})
        if path.endswith("/backend/setup"):
            unlocks.append("setup")
            return httpx.Response(200, json={"approval": grant, "permissions": rights})
        if reason.startswith("write_") and request.method == "PUT":
            if reason == "write_missing":
                vault.values.clear()
            raise httpx.ReadTimeout(token)
        if path.endswith("/users"):
            assert request.headers["X-DeskFlow-Backend"] == grant
            return httpx.Response(200, json={"users": []})
        if path.endswith("/backend/lock"):
            if reason == "write_expired":
                return httpx.Response(401, text=token)
            locked.append(request.headers["X-DeskFlow-Backend"] == grant)
            if reason == "offline":
                raise httpx.ConnectError("Testabbruch")
        else:
            assert "X-DeskFlow-Backend" not in request.headers
        return httpx.Response(200, json=user)

    def accept(dialog: BackendDialog) -> int:
        key = secrets.token_urlsafe(24)
        for name, f in dialog.fields.items():
            f.setText(secrets.token_urlsafe(24) if name == "current" else key)
        dialog.accept()
        return dialog.result()

    monkeypatch.setattr(BackendDialog, "exec", accept)
    client = Client(DEFAULT, vault, httpx.MockTransport(handle))
    window = RemoteWindow(settings, client)
    window.show()
    window.sign_in()
    wait(window)
    window.buttons["Einstellungen"].click()
    previous = window.page.widget()
    window.open_backend()
    wait(window)
    backend = window.backend
    window.open_backend()
    assert window.backend is backend and unlocks == ["setup"]
    assert backend.parentWidget() is None
    assert backend.isWindow() and backend.isVisible() and client.approval is None
    assert window.centralWidget().isEnabled()
    tiles = backend.page.widget()
    assert isinstance(tiles, Tiles)
    assert set(tiles.tiles) == {"Benutzer- und Mitarbeiterverwaltung", "Teamverwaltung"}
    assert not tiles.tiles["Teamverwaltung"].isEnabled()
    backend.resize(Size.min_width, Size.min_height)
    app.processEvents()
    assert tiles.grid.columns <= 2
    tiles.tiles["Benutzer- und Mitarbeiterverwaltung"].click()
    wait(backend)
    assert isinstance(backend.page.widget(), Directory)
    if reason.startswith("write_"):
        backend.call("PUT", "users/1", lambda _: pytest.fail("Unerwarteter Erfolg"), {})
        for _ in range(300):
            QTest.qWait(10)
            if not window.backend:
                break
        assert not window.backend and window.centralWidget().isEnabled()
        assert writes == ["/api/v1/users/1"]
        assert "Ausgang unklar" in window.message.text()
        assert token not in window.message.text()
        if reason != "write_timeout":
            assert not client.logged and not window.user
            expected = "abgelaufen" if reason == "write_expired" else "nicht bestätigt"
            assert expected in window.message.text()
        window.logout()
        wait(window)
        window.close()
        return
    if reason in ("missing", "read", "expired", "late"):
        from threading import Event

        admin = backend.client
        shown = []
        release = Event()
        if reason == "late":
            backend.dispatch(lambda: release.wait(3), shown.append)
        if reason == "read":

            def broken(*args):
                raise OSError(token)

            monkeypatch.setattr(vault, "get_password", broken)
            backend.directory()
        else:
            if reason == "missing":
                vault.values.clear()
            else:
                expired = True
            window.ping()
        try:
            for _ in range(200):
                QTest.qWait(10)
                if not window.user:
                    break
            assert (
                not window.user and not window.buttons and window.password.isVisible()
            )
            assert not client.logged and not admin.logged and not admin.approval
            assert not any(
                w.isVisible() and w is backend for w in app.topLevelWidgets()
            )
            assert token not in window.message.text()
            if not expired:
                assert "nicht bestätigt" in window.message.text()
        finally:
            release.set()
        for _ in range(200):
            QTest.qWait(10)
            if not window.backend:
                break
        assert not shown and not window.backend
        window.close()
        return
    if reason in ("return", "manual"):
        window.showMinimized()
        app.processEvents()
    if reason.startswith("dirty"):
        from PySide6.QtWidgets import QLineEdit, QMessageBox, QPushButton

        dialog = BackendDialog(backend, "password")
        dialog.open()
        QTest.keyClick(dialog, Qt.Key.Key_Escape)
        assert not dialog.isVisible() and not backend.locked
        dialog.deleteLater()
        backend.server_settings({"title": "Demo", "hours": 2})
        title = backend.page.widget().findChild(QLineEdit)
        title.setText(token)

        def prompt():
            boxes = [d for d in backend.findChildren(QMessageBox) if d.isVisible()]
            assert len(boxes) == 1 and token not in boxes[0].text()
            return boxes[0]

        if reason == "dirty_password":
            password = BackendDialog(backend, "password")
            password.open()
            for field in password.fields.values():
                field.setText(token)
            backend.limit.start(5)
        elif reason == "dirty_lock":
            next(
                b for b in backend.findChildren(QPushButton) if b.text() == "Sperren"
            ).click()
        elif reason == "dirty_denied":
            denied = True
            backend.directory()
        else:
            backend.back.click()
            box = prompt()
            assert box.defaultButton().text() == "Abbrechen"
            box.defaultButton().click()
            assert backend.isVisible() and title.text() == token and not locked
            if reason == "dirty_roles":
                backend.home()
                next(b for b in prompt().buttons() if b.text() == "Verwerfen").click()
                assert isinstance(backend.page.widget(), Tiles)
                roles = RolePage(
                    backend,
                    {
                        "roles": {STAFF: []},
                        "catalog": ["Test"],
                        "base": [],
                        "system": [],
                    },
                )
                backend.display(roles)
                roles.list.item(0).setCheckState(Qt.CheckState.Checked)
                backend.back.click()
            elif reason == "dirty_escape":
                QTest.keyClick(backend, Qt.Key.Key_Escape)
            elif reason == "dirty_close":
                backend.windowHandle().close()
            else:
                backend.back.click()
            box = prompt()
            if reason == "dirty_expire":
                backend.timer.start(5)
            elif reason == "dirty_logout":
                window.logout()
            elif reason == "dirty_session":
                expired = True
                window.ping()
            else:
                next(b for b in box.buttons() if b.text() == "Verwerfen").click()
        for _ in range(200):
            QTest.qWait(10)
            if not window.backend and not window.worker.busy:
                break
        assert not window.backend and not writes
        assert token not in window.message.text()
        assert not any(
            isinstance(w, (QMessageBox, BackendDialog)) and w.isVisible()
            for w in app.topLevelWidgets()
        )
        if reason in ("dirty_logout", "dirty_session"):
            assert not window.user and not client.logged
        else:
            assert locked == [True]
            window.logout()
            wait(window)
        window.close()
        return
    if reason == "timeout":
        backend.timer.start(5)
    elif reason == "manual":
        backend.windowHandle().close()
    elif reason == "escape":
        QTest.keyClick(backend, Qt.Key.Key_Escape)
    elif reason != "logout":
        assert backend.back.text() == "Zurück zum Arbeitsbereich"
        backend.back.click()
        window.open_backend()
        assert unlocks == ["setup"]
    else:
        window.logout()
    for _ in range(150):
        QTest.qWait(10)
        if window.backend is None and not backend.worker.busy:
            break
    assert window.backend is None
    if reason != "logout":
        assert locked == [True] and window.user
        assert window.isVisible() and not window.isMinimized()
        if reason in ("return", "manual") and app.platformName() == "windows":
            assert QTest.qWaitForWindowActive(window, 2000)
        assert window.page.widget() is previous and client.logged and vault.values
        assert backend.client.approval is None
        if reason == "offline":
            assert "Serverbestätigung fehlt" in window.message.text()
        if reason == "return":
            for count in (2, 3):
                window.open_backend()
                wait(window)
                assert unlocks == ["setup"] + ["login"] * (count - 1)
                current = window.backend
                assert current.isVisible() and current is not backend
                current.close()
                wait(current)
                assert window.backend is None and locked == [True] * count
        window.logout()
    wait(window)
    window.close()
    settings.sync()
    window.deleteLater()
    QTest.qWait(10)


@pytest.mark.parametrize("failure", ["set", "delete", "both", "absent"])
@pytest.mark.parametrize("online", [True, False])
def test_vault_failure(failure: str, online: bool, tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication(
        ["deskflow", "-platform", "offscreen"]
    )
    token = secrets.token_urlsafe(32)
    calls = []

    class BrokenVault(Vault):
        broken = True

        def set_password(self, service, key, value):
            if self.broken and failure == "absent":
                raise OSError(token)
            super().set_password(service, key, value)
            if self.broken and failure != "delete":
                raise OSError(token)

        def get_password(self, service, key):
            return self.values.get((service, key))

        def delete_password(self, service, key):
            if self.broken and failure != "set":
                raise OSError(token)
            super().delete_password(service, key)

    def handle(request: httpx.Request) -> httpx.Response:
        action = request.url.path.split("/")[-1]
        calls.append(action)
        if action == "login":
            assert "Authorization" not in request.headers
            return httpx.Response(200, json={"token": token})
        assert request.headers["Authorization"] == "Bearer " + token
        if action == "logout":
            assert not client.logged
            if not online:
                raise httpx.ReadError(token)
            return httpx.Response(200, json={})
        if action == "setup":
            return httpx.Response(200, json={"approval": "test", "permissions": []})
        return httpx.Response(
            200,
            json={
                "username": "demo",
                "display": "Demo",
                "roles": [ADMIN],
                "permissions": sorted(BASE | ROLES[ADMIN]),
            },
        )

    vault = BrokenVault()
    client = Client(DEFAULT, vault, httpx.MockTransport(handle))
    window = RemoteWindow(
        QSettings(str(tmp_path / "test.ini"), QSettings.IniFormat), client
    )
    window.show()
    app.processEvents()
    window.username.setText("demo")
    window.password.setText(secrets.token_urlsafe(20))
    window.sign_in()
    wait(window)
    if failure == "delete":
        assert window.user
        admin, _ = client.unlock("setup", {})
        window.logout()
        wait(window)
        assert not admin.logged and not admin.approval
        with pytest.raises(ClientError):
            admin.request("GET", "users")
    else:
        assert calls == ["login", "logout"]
    assert calls[-1] == "logout"
    assert not window.user and not window.buttons and not client.logged
    assert window.password.isVisible() and not window.password.text()
    message = window.message.text()
    assert "Anmeldespeicher" in message and token not in message
    assert ("nicht bestätigt" in message) == (not online)
    assert ("Bereinigung" in message) == (failure in ("both", "delete"))
    with pytest.raises(ClientError):
        client.request("GET", "me")
    assert calls[-1] == "logout"
    old = set(vault.values)
    assert bool(old) == (failure in ("both", "delete"))
    if old:
        with pytest.raises(ClientError, match="Bereinigung"):
            client.login({})
        assert calls[-1] == "logout"
    vault.broken = False
    client.login({})
    assert len(vault.values) == 1 and old.isdisjoint(vault.values)
    if failure == "delete":
        assert not admin.logged
    window.close()
    wait(window)
    assert not vault.values
    if not online:
        assert window.isVisible() and not window.user
        assert "nicht bestätigt" in window.message.text()
        window.close()


@pytest.mark.parametrize("problem", ["missing", "read", "transport"])
def test_session_error_details(problem, monkeypatch, caplog):
    marker = secrets.token_urlsafe(32)
    vault = Vault()
    calls = []

    def handle(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(200, json={"token": marker})
        if len(calls) == 2:
            return httpx.Response(200, json={"must_change": True})
        raise httpx.ReadError(marker)

    client = Client(DEFAULT, vault, httpx.MockTransport(handle))
    client.login({})
    if problem == "missing":
        vault.values.clear()
        monkeypatch.setattr(vault, "get_password", lambda *_: None)
    elif problem == "read":

        def broken(*args):
            raise OSError(marker)

        monkeypatch.setattr(vault, "get_password", broken)
    with pytest.raises(ClientError) as caught:
        client.request("GET", "me")
    assert caught.value.__cause__ is None and caught.value.__context__ is None
    assert marker not in str(caught.value) + caplog.text
    if problem != "transport":
        assert not client.logged
        assert "nicht bestätigt" in str(caught.value)
        with pytest.raises(ClientError):
            client.request("GET", "me")
        assert len(calls) == 2


@pytest.mark.parametrize("failure", ["missing", "read", "cleanup", "mismatch"])
@pytest.mark.parametrize("online", [True, False])
def test_first_vault_read(failure: str, online: bool, caplog) -> None:
    token = secrets.token_urlsafe(32)
    calls = []

    class UnreadableVault(Vault):
        def get_password(self, service, key):
            if failure == "mismatch":
                return "anderer-eintrag"
            if failure == "missing":
                return None
            raise OSError(token)

        def delete_password(self, service, key):
            if failure == "cleanup":
                raise OSError(token)
            super().delete_password(service, key)

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path.split("/")[-1])
        if calls == ["login"]:
            return httpx.Response(200, json={"token": token})
        assert calls == ["login", "logout"] and not client.logged
        assert request.headers["Authorization"] == "Bearer " + token
        if not online:
            raise httpx.ReadError(token)
        return httpx.Response(200, json={})

    vault = UnreadableVault()
    client = Client(DEFAULT, vault, httpx.MockTransport(handle))
    with pytest.raises(ClientError) as caught:
        client.login({})
    message = str(caught.value)
    assert not client.logged and message == client.session_notice
    assert token not in message + caplog.text
    assert caught.value.__context__ is None and caught.value.__cause__ is None
    assert ("Bereinigung" in message) == bool(vault.values) == (failure == "cleanup")
    with pytest.raises(ClientError):
        client.request("GET", "me")
    client.logout()
    assert calls == ["login", "logout"]
    assert ("nicht bestätigt" in message) == (not online)


@pytest.mark.parametrize(
    "error", [httpx.ReadTimeout, httpx.RemoteProtocolError, 408, 504, 503]
)
def test_interrupted_change(tmp_path, error, monkeypatch):
    app = QApplication.instance() or QApplication(
        ["deskflow", "-platform", "offscreen"]
    )
    marker = secrets.token_urlsafe(32)
    calls = []

    def handle(request):
        path = request.url.path.split("/")[-1]
        calls.append((request.method, path))
        if path == "status" and len(calls) > 1:
            return httpx.Response(200, json={"status": "ok"})
        if path == "login":
            return httpx.Response(200, json={"token": marker})
        if path == "me" and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "username": "demo",
                    "display": "Demo",
                    "roles": [STAFF],
                    "permissions": sorted(BASE),
                },
            )
        if isinstance(error, int):
            return httpx.Response(error, text=marker)
        raise error(marker)

    client = Client(DEFAULT, Vault(), httpx.MockTransport(handle))
    window = RemoteWindow(
        QSettings(str(tmp_path / "test.ini"), QSettings.IniFormat), client
    )
    window.show()
    app.processEvents()
    monkeypatch.setattr("deskflow.connection.Client", lambda _: client)
    dialog = ConnectionDialog(window, True, DEFAULT, window.colors)
    dialog.show()
    dialog.test.click()
    wait(dialog)
    assert (
        dialog.test.isEnabled() and dialog.save.isEnabled() and dialog.mode.isEnabled()
    )
    assert marker not in dialog.status.text()
    assert calls == [("GET", "status")]
    first = dialog.status.text()
    dialog.test.click()
    wait(dialog)
    assert dialog.status.text() == "Server erreichbar."
    dialog.reject()
    window.sign_in()
    wait(window)
    assert window.user
    results = []
    window.call("PUT", "me", results.append, {"display": "Beispiel"})
    wait(window)
    assert not results and not window.user and window.username.isEnabled()
    assert calls.count(("PUT", "me")) == 1
    message = window.message.text()
    assert "Ausgang unklar" in message and "nicht bestätigt" in message
    assert marker not in message
    if error is httpx.ReadTimeout or error in (408, 504):
        assert "Zeitüberschreitung" in first
    window.close()


@pytest.mark.parametrize(
    "method,path",
    [("POST", "users"), ("PUT", "me"), ("PATCH", "items/1"), ("DELETE", "items/1")],
)
@pytest.mark.parametrize("response", ["server", "format", "json"])
def test_uncertain_write(method, path, response):
    marker = secrets.token_urlsafe(32)
    writes = []

    def handle(request):
        if request.url.path.endswith("/login"):
            return httpx.Response(200, json={"token": marker})
        if request.method == "GET":
            return httpx.Response(200, json={"must_change": True})
        writes.append(request.method)
        if response == "server":
            return httpx.Response(503, text=marker)
        if response == "format":
            return httpx.Response(
                200, json={"id": marker} if path == "users" else [marker]
            )
        return httpx.Response(200, text=marker)

    client = Client(DEFAULT, Vault(), httpx.MockTransport(handle))
    client.login({})
    with pytest.raises(ClientError, match="Ausgang unklar") as caught:
        client.request(method, path)
    assert writes == [method] and marker not in str(caught.value)
    assert caught.value.__context__ is None


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "me"),
        ("POST", "login"),
        ("POST", "logout"),
        ("POST", "backend/login"),
        ("POST", "backend/lock"),
    ],
)
def test_no_write_hint_for_session_or_read(method, path):
    def handle(request):
        return httpx.Response(503)

    client = Client(DEFAULT, Vault(), httpx.MockTransport(handle))
    with pytest.raises(ClientError) as caught:
        client._send(method, path, {})
    assert caught.value.status == 503 and "Ausgang unklar" not in str(caught.value)


@pytest.mark.parametrize(
    "action", ["save", "discard", "lock", "timeout", "logout", "expired", "denied"]
)
def test_role_change(tmp_path, action, monkeypatch):
    import json

    from PySide6.QtWidgets import QMessageBox

    from deskflow.backend import BackendWindow

    app = QApplication.instance() or QApplication(
        ["deskflow", "-platform", "offscreen"]
    )
    writes = []
    rights = ["Einstellungen.Rollen verwalten"]
    role_data = {
        "roles": {STAFF: ["A"], "Teamleiter": ["B"], ADMIN: []},
        "base": [],
        "system": [],
        "catalog": ["A", "B", "C"],
    }

    def handle(request):
        path = request.url.path.split("/")[-1]
        if request.method == "PUT":
            writes.append((request.url.path, json.loads(request.content)))
            return httpx.Response(200, json={})
        if path == "login":
            return httpx.Response(200, json={"token": secrets.token_urlsafe(32)})
        if path == "setup":
            return httpx.Response(
                200, json={"approval": secrets.token_urlsafe(32), "permissions": rights}
            )
        if path == "roles":
            return httpx.Response(200, json=role_data)
        if path == "users":
            return httpx.Response(403, json={})
        if path == "me":
            if action == "expired" and window.user:
                return httpx.Response(401, json={})
            return httpx.Response(
                200,
                json={
                    "username": "demo",
                    "display": "Demo",
                    "permissions": rights,
                    "roles": [ADMIN],
                },
            )
        if path not in ("lock", "logout"):
            writes.append(path)
        return httpx.Response(200, json={})

    client = Client(DEFAULT, Vault(), httpx.MockTransport(handle))
    window = RemoteWindow(
        QSettings(str(tmp_path / "roles.ini"), QSettings.IniFormat), client
    )
    window.show()
    window.sign_in()
    wait(window)
    admin, grants = client.unlock("setup", {})
    backend = window.backend = BackendWindow(window, admin, grants)
    backend.show()
    backend.roles()
    wait(backend)
    page = backend.page.widget()
    assert isinstance(page, RolePage)

    def selected():
        return [
            i
            for i in range(3)
            if page.list.item(i).checkState() == Qt.CheckState.Checked
        ]

    try:
        page.list.item(2).setCheckState(Qt.CheckState.Checked)
        page.role.setFocus()
        QTest.keyClick(page.role, Qt.Key.Key_Down)
        assert page.role.currentText() == STAFF and selected() == [0, 2]
        prompt = backend.discard_prompt
        assert prompt and prompt.isVisible()
        prompt.defaultButton().click()
        assert page.role.currentText() == STAFF and selected() == [0, 2]
        assert page.property("unsaved") and page.save.isEnabled()
        assert not writes
        if action == "save":
            monkeypatch.setattr("deskflow.account_views.confirm", lambda *_: True)
            page.save.click()
            wait(backend)
            assert writes == [(f"/api/v1/roles/{STAFF}", {"permissions": ["A", "C"]})]
            return
        page.role.setCurrentText("Teamleiter")
        prompt = backend.discard_prompt
        assert prompt and prompt.isVisible()
        if action == "discard":
            next(b for b in prompt.buttons() if b.text() == "Verwerfen").click()
            assert page.role.currentText() == "Teamleiter" and selected() == [1]
            assert not page.property("unsaved")
            page.role.setCurrentText(ADMIN)
            assert not page.save.isEnabled() and selected() == []
            page.role.setCurrentText(STAFF)
            assert selected() == [0] and not backend.discard_prompt
            page.list.item(2).setCheckState(Qt.CheckState.Checked)
            page.list.item(2).setCheckState(Qt.CheckState.Unchecked)
            page.role.setCurrentText("Teamleiter")
            assert selected() == [1] and not backend.discard_prompt
        else:
            if action == "lock":
                backend.lock()
            elif action == "timeout":
                backend.timer.start(5)
            elif action == "logout":
                window.logout()
            elif action == "expired":
                window.ping()
            else:
                backend.directory()
            for _ in range(200):
                QTest.qWait(10)
                if not window.backend and not window.worker.busy:
                    break
            assert not window.backend
            assert not any(
                w.isVisible() and (isinstance(w, QMessageBox) or w is backend)
                for w in app.topLevelWidgets()
            )
            if action in ("expired", "logout"):
                assert not window.user and not client.logged
        assert not writes
    finally:
        if window.backend:
            backend.lock()
            wait(backend)
        window.close()
        wait(window)


@pytest.mark.parametrize(
    "server",
    [DEFAULT, "http://localhost:8000", "http://[::1]:8000", "https://demo.invalid"],
)
def test_allowed_address(server: str) -> None:
    assert address(server) == server


@pytest.mark.parametrize("custom_ca", [False, True])
def test_transport_options(monkeypatch: pytest.MonkeyPatch, custom_ca: bool) -> None:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ca = "synthetisch.pem"
    calls = []
    original = httpx.Client

    def create_context(*, cafile):
        calls.append(cafile)
        return context

    def checked_client(**kwargs):
        assert kwargs["verify"] is (context if custom_ca else True)
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        assert kwargs["trust_env"] is False and kwargs["follow_redirects"] is False
        assert isinstance(kwargs["transport"], httpx.MockTransport)
        return original(**kwargs)

    monkeypatch.setattr(ssl, "create_default_context", create_context)
    monkeypatch.setattr(httpx, "Client", checked_client)
    if custom_ca:
        monkeypatch.setenv("DESKFLOW_CA_FILE", ca)
    else:
        monkeypatch.delenv("DESKFLOW_CA_FILE", raising=False)
    transport = httpx.MockTransport(
        lambda _: httpx.Response(200, json={"status": "ok"})
    )
    assert Client("https://demo.invalid", Vault(), transport).request(
        "GET", "status"
    ) == {"status": "ok"}
    assert calls == ([ca] if custom_ca else [])


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_redirect(code: int) -> None:
    server = "https://demo.invalid"
    sent = []

    def handle(request: httpx.Request):
        assert request.url.host == "demo.invalid"
        path = request.url.path
        if path == "/api/v1/login":
            return httpx.Response(200, json={"token": "test-session"})
        if path == "/api/v1/me":
            return httpx.Response(
                200,
                json={
                    "username": "demo",
                    "display": "Demo",
                    "roles": [ADMIN],
                    "permissions": [],
                },
            )
        if path == "/api/v1/backend/login":
            return httpx.Response(
                200, json={"approval": "test-approval", "permissions": []}
            )
        sent.append(path)
        assert request.headers["Authorization"] == "Bearer test-session"
        assert request.headers["X-DeskFlow-Backend"] == "test-approval"
        assert b"test-password" in request.content
        return httpx.Response(
            code,
            headers={"Location": "https://ziel.invalid/test"},
            text="test-password",
        )

    client = Client(server, Vault(), httpx.MockTransport(handle))
    client.login({})
    admin, _ = client.unlock("login", {})
    with pytest.raises(ClientError) as error:
        admin.request("PUT", "users/2/reset", {"password": "test-password"})
    assert error.value.status == code
    assert str(error.value) == "Serveranfrage fehlgeschlagen."
    assert sent == ["/api/v1/users/2/reset"]


@pytest.mark.parametrize("failure", ["certificate", "connection", "ca"])
def test_transport_dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    app = QApplication.instance() or QApplication(
        ["deskflow", "-platform", "offscreen"]
    )
    calls = []
    marker = "Interner Testhinweis"

    def handle(request: httpx.Request):
        calls.append(request.url.path)
        if failure == "certificate":
            raise httpx.ConnectError(marker) from ssl.SSLCertVerificationError(marker)
        raise httpx.ConnectError(marker)

    def unavailable_context(**kwargs):
        raise ssl.SSLError(marker)

    monkeypatch.delenv("DESKFLOW_CA_FILE", raising=False)
    if failure == "ca":
        monkeypatch.setenv("DESKFLOW_CA_FILE", "synthetisch.pem")
        monkeypatch.setattr(ssl, "create_default_context", unavailable_context)

    def make_client(url):
        return Client(url, Vault(), httpx.MockTransport(handle))

    monkeypatch.setattr("deskflow.connection.Client", make_client)
    window = RemoteWindow(
        QSettings(str(tmp_path / "test.ini"), QSettings.IniFormat), make_client(DEFAULT)
    )
    dialog = ConnectionDialog(window, True, "http://demo.invalid", window.colors)
    dialog.show()
    try:
        app.processEvents()
        dialog.test.click()
        dialog.save.click()
        assert dialog.isVisible() and "HTTPS" in dialog.status.text()
        assert not calls
        dialog.url.setText("https://demo.invalid")
        dialog.test.click()
        wait(dialog)
        assert dialog.status.text() == "Serverantwort oder Verbindung prüfen."
        assert dialog.test.isEnabled()
        assert calls == ([] if failure == "ca" else ["/api/v1/status"])
    finally:
        dialog.reject()
        window.close()

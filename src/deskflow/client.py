"""Synchroner Transport für den Qt-Arbeitsauftrag."""

import os
import ssl
from copy import copy
from dataclasses import dataclass
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

DEFAULT = "http://127.0.0.1:8000"


class ClientError(Exception):
    def __init__(self, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.status = status


def address(value: str) -> str:
    try:
        value = value.strip().rstrip("/")
        url = urlsplit(value)
        if (
            url.hostname
            and url.port != 0
            and not (
                url.username is not None
                or url.path
                or url.query
                or url.fragment
                or "\\" in value
                or any(ch.isspace() for ch in value)
            )
        ) and (
            url.scheme == "https"
            or (
                url.scheme == "http"
                and url.hostname in ("localhost", "127.0.0.1", "::1")
            )
        ):
            parsed = httpx.URL(value)
            if parsed.host == url.hostname:
                return str(parsed)
    except (ValueError, httpx.InvalidURL):
        pass
    raise ClientError("HTTPS-Adresse ohne Pfad oder lokale HTTP-Adresse angeben.")


@dataclass
class _Session:
    # Fenster und Backend teilen denselben Sperrzustand.
    service: str
    slot: str
    active: bool = False
    pending: bool = False
    notice: str = ""


class Client:
    def __init__(self, server: str, vault=None, transport=None) -> None:
        self.server = address(server)
        self.vault = vault
        self.transport = transport
        self._session: _Session | None = None
        self._approval: str | None = None

    @property
    def logged(self) -> bool:
        return self._session is not None and self._session.active

    @property
    def approval(self) -> str | None:
        return self._approval if self.logged else None

    def unlock(self, action: str, data: dict) -> tuple["Client", list[str]]:
        result = self.request(
            "PUT" if action == "password" else "POST", "backend/" + action, data
        )
        if not result.get("approval") or not isinstance(
            result.get("permissions"), list
        ):
            raise ClientError("Backend-Freigabe fehlt.")
        admin = copy(self)
        admin._approval = result["approval"]
        return admin, result["permissions"]

    def lock_backend(self) -> dict:
        try:
            if self.approval:
                self.request("POST", "backend/lock")
        finally:
            self._approval = None
        return {}

    def request(
        self,
        method: str,
        path: str,
        data: dict | None = None,
        params: dict | None = None,
    ) -> dict:
        if path in ("login", "status"):
            return self._send(method, path, {}, data, params)
        return self._authenticated(method, path, data, params)

    def _authenticated(
        self,
        method: str,
        path: str,
        data: dict | None = None,
        params: dict | None = None,
        *,
        login_token: str | None = None,
    ) -> dict:
        session = self._session
        if not session or not session.active:
            raise ClientError("Bitte erneut anmelden.", 401)
        try:
            token = self._vault_call(self.vault.get_password, session)
        except ClientError:
            token = None
        if not session.active:
            raise ClientError("Bitte erneut anmelden.", 401)
        if not token or (login_token is not None and token != login_token):
            # Nur beim ersten Profilabruf ist der neue Token zum Widerruf verfügbar.
            self._end(session, login_token, "Sitzung im Anmeldespeicher nicht lesbar.")
            raise ClientError("Bitte erneut anmelden.", 401)
        headers = {"Authorization": "Bearer " + token}
        if self.approval:
            headers["X-DeskFlow-Backend"] = self.approval
        try:
            result = self._send(method, path, headers, data, params)
        except ClientError as error:
            if error.status == 401 and session.active:
                self._end(session, None, "Sitzung abgelaufen.", confirmed=True)
            raise
        if not session.active:
            raise ClientError("Bitte erneut anmelden.", 401)
        return result

    @property
    def session_notice(self) -> str:
        return self._session.notice if self._session else ""

    def _send(
        self,
        method: str,
        path: str,
        headers: dict,
        data: dict | None = None,
        params: dict | None = None,
    ) -> dict:
        hint = ""
        if method in ("POST", "PUT", "PATCH", "DELETE") and path not in (
            "login",
            "logout",
            "backend/login",
            "backend/lock",
        ):
            hint = " Ausgang unklar. Vor dem erneuten Speichern den aktuellen Stand prüfen."
        try:
            ca = os.environ.get("DESKFLOW_CA_FILE")
            with httpx.Client(
                verify=ssl.create_default_context(cafile=ca) if ca else True,
                timeout=httpx.Timeout(8, connect=4),
                transport=self.transport,
                trust_env=False,
                follow_redirects=False,
            ) as http:
                r = http.request(
                    method,
                    self.server + "/api/v1/" + path,
                    json=data,
                    params=params,
                    headers=headers,
                )
            if r.status_code in (408, 504):
                raise httpx.TimeoutException("Zeitüberschreitung")
            if r.is_server_error:
                raise ClientError("Serverfehler." + hint, r.status_code)
            if not r.is_success:
                msg = {
                    401: "Anmeldung fehlgeschlagen oder Sitzung abgelaufen.",
                    403: "Berechtigung fehlt.",
                    409: "Änderung nicht zulässig. Kontoname und Administratorrechte prüfen.",
                    422: "Eingaben prüfen. Neue Passwörter benötigen mindestens 15 Zeichen.",
                    400: "Passwörter prüfen.",
                }
                raise ClientError(
                    "Backend nicht freigegeben. Passwörter und Berechtigung prüfen oder später erneut versuchen."
                    if path.startswith("backend/") and r.status_code == 403
                    else msg.get(r.status_code, "Serveranfrage fehlgeschlagen."),
                    r.status_code,
                )
            result = r.json()
            if not isinstance(result, dict) or (
                method == "POST"
                and path == "users"
                and type(result.get("id")) is not int
            ):
                raise ClientError("Unerwartete Serverantwort." + hint)
            if (
                path == "me"
                and method == "GET"
                and not result.get("must_change")
                and not {"username", "display", "roles", "permissions"} <= result.keys()
            ):
                raise ClientError("Unvollständige Kontodaten.")
            if path == "status" and result != {"status": "ok"}:
                raise ValueError
            if path == "login" and not isinstance(result.get("token"), str):
                raise ClientError("Sitzung konnte nicht eingerichtet werden.")
            if method == "GET" and path in ("users", "roles", "audit", "settings"):
                required = {
                    "users": {"users"},
                    "roles": {"roles", "base", "system", "catalog"},
                    "audit": {"events"},
                    "settings": {"title", "hours"},
                }[path]
                if not required <= result.keys():
                    raise ClientError("Serverantwort unvollständig.")
            return result
        except httpx.TimeoutException:
            message = "Zeitüberschreitung bei der Serveranfrage."
        except (httpx.HTTPError, ValueError, OSError):
            message = "Serverantwort oder Verbindung prüfen."
        raise ClientError(message + hint)

    def _vault_call(self, operation, session: _Session, *args):
        try:
            return operation(session.service, session.slot, *args)
        except Exception:  # noqa: BLE001 - Speicheranbieter können vertrauliche Fehlerdetails liefern.
            error = ClientError("Anmeldespeicher nicht verfügbar.", 401)
        raise error

    def _cleanup(self) -> bool:
        session = self._session
        if session and session.pending:
            try:
                self._vault_call(self.vault.delete_password, session)
            except ClientError:
                # Ein Schreibfehler kann auch vor dem Anlegen des Eintrags auftreten.
                try:
                    if self._vault_call(self.vault.get_password, session) is not None:
                        return False
                except ClientError:
                    return False
            session.pending = False
        return True

    def login(self, data: dict) -> dict:
        if self.logged:
            raise ClientError("Bitte zuerst abmelden.")
        if not self._cleanup():
            raise ClientError("Bereinigung im Anmeldespeicher noch ausstehend.")
        if self.vault is None:
            from keyring.backends.Windows import WinVaultKeyring

            self.vault = WinVaultKeyring()
        slot = uuid4().hex
        session = _Session("DeskFlow " + self.server + " " + slot, slot)
        token = self.request("POST", "login", data)["token"]
        self._session = session
        try:
            self._vault_call(self.vault.set_password, session, token)
        except ClientError:
            self._end(
                session,
                token,
                "Anmeldung abgebrochen. Anmeldespeicher nicht verfügbar.",
            )
            raise
        session.active = True
        try:
            return self._authenticated("GET", "me", login_token=token)
        except Exception:
            if session.active:
                self._end(session, token)
            raise

    def _end(
        self,
        session: _Session,
        token: str | None,
        message: str = "",
        *,
        confirmed: bool = False,
    ) -> None:
        session.active = False
        self._approval = None
        session.pending = True
        if token:
            try:
                self._send("POST", "logout", {"Authorization": "Bearer " + token})
                confirmed = True
            except ClientError as exc:
                confirmed = exc.status == 401
        if not confirmed:
            message += " Serverwiderruf nicht bestätigt."
        if not self._cleanup():
            message += " Bereinigung im Anmeldespeicher noch ausstehend."
        if message:
            session.notice = "Lokal abgemeldet. " + message.strip()
            raise ClientError(session.notice, 401) from None

    def logout(self) -> dict:
        session = self._session
        if session and session.active:
            session.active = False
            try:
                token = self._vault_call(self.vault.get_password, session)
            except ClientError:
                token = None
            self._end(session, token)
        return {}

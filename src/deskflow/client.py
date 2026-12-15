"""Synchroner Transport für den Qt-Arbeitsauftrag."""

import os
import ssl
from copy import copy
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


class Client:
    def __init__(self, server: str, vault=None, transport=None) -> None:
        self.server = address(server)
        self.vault = vault
        self.transport = transport
        self.slot = uuid4().hex
        self.service = "DeskFlow " + self.server + " " + self.slot
        self.logged = False
        self.approval: str | None = None

    def unlock(self, action: str, data: dict) -> tuple["Client", list[str]]:
        result = self.request(
            "PUT" if action == "password" else "POST", "backend/" + action, data
        )
        if not result.get("approval") or not isinstance(
            result.get("permissions"), list
        ):
            raise ClientError("Backend-Freigabe fehlt.")
        admin = copy(self)
        admin.approval = result["approval"]
        return admin, result["permissions"]

    def lock_backend(self) -> dict:
        try:
            if self.approval:
                self.request("POST", "backend/lock")
        finally:
            self.approval = None
        return {}

    def request(
        self,
        method: str,
        path: str,
        data: dict | None = None,
        params: dict | None = None,
    ) -> dict:
        headers = {}
        if path not in ("login", "status"):
            token = (
                self.vault.get_password(self.service, self.slot)
                if self.logged
                else None
            )
            if not token:
                raise ClientError("Bitte erneut anmelden.", 401)
            headers["Authorization"] = "Bearer " + token
            if self.approval:
                headers["X-DeskFlow-Backend"] = self.approval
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
            if not isinstance(result, dict):
                raise ClientError("Unerwartete Serverantwort.")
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
        except (httpx.HTTPError, ValueError, OSError) as exc:
            raise ClientError("Serverantwort oder Verbindung prüfen.") from exc

    def login(self, data: dict) -> dict:
        if self.vault is None:
            from keyring.backends.Windows import WinVaultKeyring

            self.vault = WinVaultKeyring()
        token = self.request("POST", "login", data)["token"]
        self.vault.set_password(self.service, self.slot, token)
        self.logged = True
        try:
            return self.request("GET", "me")
        except Exception:
            self.logout()
            raise

    def logout(self) -> dict:
        if self.logged:
            try:
                self.request("POST", "logout")
            except ClientError as exc:
                if exc.status != 401:
                    raise ClientError(
                        "Lokal abgemeldet. Serverwiderruf nicht bestätigt."
                    ) from exc
            finally:
                self.vault.delete_password(self.service, self.slot)
                self.logged = False
        return {}

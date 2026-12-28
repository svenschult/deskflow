"""Einmalige Prüfung des installierten Wheels im temporären Windows-Runner."""

import os
import secrets
import subprocess
import sys
import tomllib
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZipFile

import httpx

import deskflow
from deskflow.client import Client


def check_package(wheel: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]
    dist = distribution("deskflow")
    package = Path(deskflow.__file__).resolve().parent
    if (
        not package.is_relative_to(Path(sys.prefix))
        or dist.version != project["version"]
    ):
        raise RuntimeError("Falscher Paketstand oder Importpfad.")
    (entry,) = dist.entry_points.select(group="gui_scripts", name="deskflow")
    if entry.value != project["gui-scripts"]["deskflow"] or not callable(entry.load()):
        raise RuntimeError("Ungültiger Desktop-Einstieg.")
    files = subprocess.check_output(
        ["git", "ls-files", "src/deskflow"], cwd=root, text=True
    )
    names = {name.removeprefix("src/") for name in files.splitlines()}
    with ZipFile(wheel) as archive:
        if archive.testzip() or sorted(names) != sorted(
            n for n in archive.namelist() if n.startswith("deskflow/")
        ):
            raise RuntimeError("Abweichender Paketinhalt.")
        for name in names:
            if not (
                archive.read(name)
                == (root / "src" / name).read_bytes()
                == (package.parent / name).read_bytes()
            ):
                raise RuntimeError("Abweichende Paketdatei.")
    print(
        f"DeskFlow {dist.version}, {len(names)} Dateien und Desktop-Einstieg geprüft."
    )


def check_vault() -> None:
    if (
        sys.platform != "win32"
        or os.getenv("GITHUB_ACTIONS") != "true"
        or os.getenv("DESKFLOW_RUNNER") != "github-hosted"
    ):
        raise RuntimeError("Nur auf einem temporären Windows-Runner zulässig.")
    token = secrets.token_urlsafe(32)
    calls = []

    def answer(request):
        path = request.url.path.rsplit("/", 1)[-1]
        calls.append(path)
        if path == "login":
            return httpx.Response(200, json={"token": token})
        if request.headers.get("Authorization") != "Bearer " + token:
            raise RuntimeError("Testanmeldung fehlgeschlagen.")
        return httpx.Response(
            200,
            json={
                "username": "probe",
                "display": "Probe",
                "roles": [],
                "permissions": [],
            },
        )

    client = Client(
        "https://" + secrets.token_hex(16) + ".invalid",
        transport=httpx.MockTransport(answer),
    )
    try:
        client.login({"username": "probe", "password": secrets.token_urlsafe(32)})
        client.logout()
        if (
            calls != ["login", "me", "logout"]
            or client.logged
            or client._session.pending
        ):
            raise RuntimeError("Anmeldeprüfung fehlgeschlagen.")
    finally:
        session = client._session
        if session is not None:
            slot = (session.service, session.slot)
            if client.vault.get_password(*slot) is not None:
                client.vault.delete_password(*slot)
                raise RuntimeError("Testeintrag musste nachträglich entfernt werden.")
    print("Windows-Anmeldespeicher und Entfernung des Testeintrags geprüft.")


if __name__ == "__main__":
    check_package(Path(sys.argv[1]))
    check_vault()

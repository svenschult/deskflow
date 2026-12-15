"""Integrationsprüfung ausschließlich am flüchtigen DeskFlow-Testprojekt."""

import os
import secrets
import ssl
import subprocess
from pathlib import Path

from deskflow.client import Client, ClientError
from deskflow.permissions import STAFF

ROOT = Path(__file__).resolve().parents[1]
URL = "https://127.0.0.1:8443"


class Memory:
    token = None

    def get_password(self, *args):
        return self.token

    def set_password(self, service, key, value):
        self.token = value

    def delete_password(self, *args):
        self.token = None


def refused(action, status):
    try:
        action()
    except ClientError as error:
        assert error.status == status
        if status == 0:
            assert isinstance(
                error.__cause__.__cause__, ssl.SSLCertVerificationError
            ) or "CERTIFICATE_VERIFY_FAILED" in str(error.__cause__)
        return
    raise AssertionError("Anfrage unerwartet zugelassen")


def main():
    os.environ.pop("DESKFLOW_CA_FILE", None)
    client = Client(URL, Memory())
    refused(lambda: client.request("GET", "status"), 0)
    os.environ["DESKFLOW_CA_FILE"] = str(ROOT / "local/deskflow-test.crt")
    for server in (URL, "https://localhost:8443"):
        assert Client(server).request("GET", "status") == {"status": "ok"}
    print("Zertifikatsprüfung und beide Namen erfolgreich")
    env = os.environ.copy()
    env["VAGRANT_CWD"] = str(Path.home() / "DeskFlow-Lab")
    command = (
        "set -eu; test $(hostname) = deskflow-server; "
        "test $(sudo docker inspect deskflowtest-db-1 --format '{{range .Mounts}}{{if eq .Type \"tmpfs\"}}yes{{end}}{{end}}') = yes; "
        "pw=$(openssl rand -hex 24); "
        'printf \'labdemo\\n%s\\n%s\\n\' "$pw" "$pw" | sudo docker exec -i deskflowtest-api-1 python run.py admin >/dev/null 2>&1; '
        'echo "$pw"'
    )
    result = subprocess.run(
        [
            str(Path(os.environ["ProgramFiles"]) / "Vagrant/bin/vagrant.exe"),
            "ssh",
            "-c",
            command,
        ],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    password = result.stdout.strip()
    assert len(password) == 48
    client.login({"username": "labdemo", "password": password})
    refused(lambda: client.request("GET", "users"), 403)
    key = secrets.token_urlsafe(24)
    admin, _ = client.unlock("setup", {"current": password, "password": key})
    initial = secrets.token_urlsafe(24)
    admin.request(
        "POST",
        "users",
        {
            "username": "labteam",
            "display": "Labor Demo",
            "roles": [STAFF],
            "active": True,
            "password": initial,
        },
    )
    assert len(admin.request("GET", "roles")["roles"]) == 5
    assert len(admin.request("GET", "users")["users"]) == 2
    admin.lock_backend()
    refused(lambda: client.request("GET", "roles"), 403)
    refused(
        lambda: client.unlock("login", {"password": secrets.token_urlsafe(24)}), 403
    )
    admin, _ = client.unlock("login", {"password": key})
    assert admin.request("GET", "audit")["events"]
    client.logout()
    assert client.vault.token is None
    print(
        "Anmeldung, Konten, Rollen, Sperrung, erneute Freigabe und Abmeldung erfolgreich"
    )


if __name__ == "__main__":
    main()

"""Temporärer Windows-Testcluster ohne Systemdienst und ohne produktive Daten."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import httpx
import psycopg

from deskflow.client import Client, ClientError
from deskflow.permissions import ADMIN
from deskflow.server.db import database
from deskflow.server.security import bootstrap


class TestVault:
    """Flüchtiger Speicher, keine Änderungen am Windows-Konto."""

    token = None

    def set_password(self, service: str, key: str, value: str) -> None:
        self.token = value

    def get_password(self, service: str, key: str) -> str | None:
        return self.token

    def delete_password(self, service: str, key: str) -> None:
        self.token = None


def port() -> int:
    with closing(socket.socket()) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def check_admin_race(first: Client, account: dict) -> None:
    """Zwei aktive Administratoren versuchen gleichzeitig, sich selbst zu sperren."""
    initial = secrets.token_urlsafe(24)
    password = secrets.token_urlsafe(24)
    second = Client(first.server, TestVault())
    first.request(
        "POST",
        "users",
        {
            "username": "zweites",
            "display": "Demo",
            "password": initial,
            "active": True,
            "roles": [ADMIN],
        },
    )
    assert second.login({"username": "zweites", "password": initial})["must_change"]
    second.request("PUT", "password", {"current": initial, "password": password})
    second.logout()
    other = second.login({"username": "zweites", "password": password})
    second, _ = second.unlock(
        "setup", {"current": password, "password": secrets.token_urlsafe(24)}
    )
    barrier = Barrier(2, timeout=10)

    def deactivate(client: Client, user: dict) -> int:
        payload = {k: user[k] for k in ("display", "username", "roles")}
        barrier.wait()
        try:
            client.request("PUT", f"users/{user['id']}", payload | {"active": False})
        except ClientError as exc:
            return exc.status
        return 200

    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [
            pool.submit(deactivate, first, account),
            pool.submit(deactivate, second, other),
        ]
        assert sorted(f.result() for f in requests) == [200, 409]
    client = first if requests[0].result() == 409 else second
    assert len(client.request("GET", "users", params={"active": True})["users"]) == 1
    second.logout()
    print("Gleichzeitige Deaktivierung: ein aktiver Administrator erhalten.")


def main() -> None:
    binaries = Path("local/pg18/bin").resolve()
    with tempfile.TemporaryDirectory(dir="local") as tmp:
        # Windows beschränkt temporäre Ordner auf den Besitzer (ggf. Administratorgruppe).
        if os.name == "nt":
            sid = (
                subprocess.check_output(
                    ["whoami", "/user", "/fo", "csv", "/nh"], text=True
                )
                .strip()
                .split(",")[-1]
                .strip('"')
            )
            subprocess.run(["icacls", tmp, "/grant", f"*{sid}:(OI)(CI)F"], check=True)
        cluster = str(Path(tmp).resolve() / "cluster")
        secret = secrets.token_urlsafe(32)
        db_port = port()

        def run(*cmd: str) -> None:
            subprocess.run(cmd, check=True)

        with tempfile.NamedTemporaryFile(dir=tmp, delete_on_close=False) as pw:
            pw.write((secret + "\n").encode())
            pw.close()
            run(
                str(binaries / "initdb.exe"),
                "-D",
                cluster,
                "-U",
                "deskflow",
                "--auth=scram-sha-256",
                "--pwfile=" + pw.name,
                "--encoding=UTF8",
                "--locale=C",
            )
        ctl = str(binaries / "pg_ctl.exe")
        run(
            ctl,
            "-D",
            cluster,
            "-o",
            f"-h 127.0.0.1 -p {db_port}",
            "-l",
            str(Path(tmp) / "test.log"),
            "-w",
            "start",
        )
        try:
            url = f"postgresql://deskflow:{secret}@127.0.0.1:{db_port}/postgres"
            with psycopg.connect(url, autocommit=True) as db:
                db.execute("CREATE DATABASE deskflow_test")
            os.environ["DESKFLOW_DATABASE_URL"] = url.replace(
                "postgresql:", "postgresql+psycopg:"
            ).replace("/postgres", "/deskflow_test")
            os.environ["DESKFLOW_TEST_URL"] = os.environ["DESKFLOW_DATABASE_URL"]
            run(sys.executable, "-m", "alembic", "upgrade", "head")
            run(sys.executable, "-m", "alembic", "upgrade", "head")
            with psycopg.connect(url, autocommit=True) as db:
                db.execute("CREATE DATABASE deskflow_migration")
            test_url = os.environ["DESKFLOW_DATABASE_URL"]
            os.environ["DESKFLOW_DATABASE_URL"] = test_url.replace(
                "deskflow_test", "deskflow_migration"
            )
            run(sys.executable, "-m", "alembic", "upgrade", "0001")
            probe = database()
            with probe.begin() as conn:
                bootstrap(conn, "bestand", secrets.token_urlsafe(24))

            def snapshot() -> list:
                with probe.connect() as conn:
                    return [
                        conn.exec_driver_sql(
                            "SELECT * FROM " + table + " ORDER BY 1"
                        ).all()
                        for table in ("accounts", "membership", "roles")
                    ]

            before = snapshot()
            run(sys.executable, "-m", "alembic", "upgrade", "head")
            assert before == snapshot()
            probe.dispose()
            print("Migration 0001 auf 0002 mit Bestandskonto erfolgreich.")
            os.environ["DESKFLOW_DATABASE_URL"] = test_url
            run(
                sys.executable,
                "-m",
                "pytest",
                "tests/test_server.py",
                "-q",
                "--tb=short",
                "--basetemp",
                str(Path(tmp) / "pytest"),
            )
            engine = database()
            password = secrets.token_urlsafe(24)
            with engine.begin() as conn:
                bootstrap(conn, "demo", password)
            engine.dispose()
            api_port = port()
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "deskflow.server.api:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(api_port),
                    "--no-access-log",
                    "--no-proxy-headers",
                ]
            )
            try:
                for _ in range(100):
                    try:
                        result = httpx.get(
                            f"http://127.0.0.1:{api_port}/api/v1/status",
                            trust_env=False,
                        )
                        assert result.json() == {"status": "ok"}
                        print("Serverstart erfolgreich", flush=True)
                        break
                    except httpx.ConnectError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("Server nicht erreichbar")
                client = Client(f"http://127.0.0.1:{api_port}", TestVault())
                account = client.login({"username": "demo", "password": password})
                assert account["username"] == "demo"
                client, _ = client.unlock(
                    "setup",
                    {"current": password, "password": secrets.token_urlsafe(24)},
                )
                assert len(client.request("GET", "users")["users"]) == 1
                assert len(client.request("GET", "roles")["roles"]) == 5
                check_admin_race(client, account)
                client.logout()
                assert not client.logged
                print("HTTP-Anmeldung, Konten, Rollen und Abmeldung erfolgreich.")
            finally:
                server.terminate()
                server.wait()
        finally:
            run(ctl, "-D", cluster, "-w", "stop")


if __name__ == "__main__":
    main()

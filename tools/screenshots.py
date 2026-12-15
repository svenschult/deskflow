"""Portfolioaufnahmen mit isolierter SQLite-Datei und fiktiven Serverantworten."""

import tempfile
from datetime import date
from pathlib import Path
from time import monotonic

from PySide6.QtCore import QLocale, QSettings, Qt, QThreadPool
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from deskflow.account_views import Directory, RolePage
from deskflow.backend import BackendDialog, BackendWindow
from deskflow.client import DEFAULT
from deskflow.connection import ConnectionDialog
from deskflow.database import Database
from deskflow.models import ApplicationSetting
from deskflow.permissions import ADMIN, BASE, CATALOG, ROLES, STAFF, SYSTEM
from deskflow.remote import RemoteWindow
from deskflow.theme import DARK
from deskflow.window import MainWindow


def capture(widget: QWidget, name: str) -> None:
    widget.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    widget.show()
    for _ in range(50):
        QTest.qWait(10)
    if not widget.grab().save(f"docs/{name}.png"):
        raise RuntimeError("Bild konnte nicht gespeichert werden.")


def main() -> None:
    QLocale.setDefault(QLocale("de_DE"))
    app = QApplication(["DeskFlow"])
    app.setStyle("Fusion")
    app.setApplicationName("DeskFlow")
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        settings = QSettings(tmp + "/demo.ini", QSettings.Format.IniFormat)
        db = Database(Path(tmp) / "demo.sqlite3")
        db.initialize()
        db.save_setting(ApplicationSetting("demonstration", "1"))
        window = MainWindow(date(2026, 12, 15), settings, database=db)
        try:
            window.resize(1440, 1080)
            window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
            window.show()
            deadline = monotonic() + 10
            while window.database_busy or window.snapshot is None:
                if monotonic() > deadline:
                    raise TimeoutError("Start nicht abgeschlossen.")
                QTest.qWait(10)
            if not window.snapshot.demo:
                raise RuntimeError("Demodaten fehlen.")
            window.sidebar.select("Kompakt")
            capture(window, "navigation-kompakt")
            window.sidebar.select("Angeheftet")
            capture(window, "uebersicht")
            window.set_dark_mode(True)
            capture(window, "uebersicht-dunkel")
            window.set_dark_mode(False)
            window.open_page("Einstellungen")
            capture(window, "einstellungen")
            dialog = ConnectionDialog(window, False, DEFAULT, window.colors)
            capture(dialog, "betriebsart")
            dialog.mode.setCurrentIndex(1)
            capture(dialog, "server")
            dialog.close()
            remote = RemoteWindow(settings)
            try:
                remote.resize(1200, 820)
                capture(remote, "anmeldung")
                users = [
                    {
                        "id": i,
                        "username": user,
                        "display": display,
                        "roles": roles,
                        "permissions": sorted(BASE.union(*(ROLES[r] for r in roles))),
                        "created": 1796889600,
                        "last_login": 1797318000 if i != 3 else None,
                        "active": i != 3,
                    }
                    for i, (user, display, roles) in enumerate(
                        [
                            ("demo.admin", "Kim Beispiel", [ADMIN]),
                            ("demo.team", "Luca Muster", [STAFF, "Teamleiter"]),
                            ("demo.projekt", "Alex Test", [STAFF, "Projektleiter"]),
                            ("demo.zeit", "Sam Demo", ["Zeiterfassungsadministrator"]),
                        ]
                    )
                ]
                remote.signed_in(users[0])
                remote.timer.stop()
                remote.message.setText("Demonstration mit fiktiven Konten")
                dialog = BackendDialog(remote, "login")
                capture(dialog, "backend-anmeldung")
                dialog.reject()
                backend = BackendWindow(remote, remote.client, users[0]["permissions"])
                remote.backend = backend
                backend.resize(1370, 940)
                capture(backend, "backend")
                backend.theme(DARK)
                capture(backend, "backend-dunkel")
                backend.theme(remote.colors)
                directory = Directory(backend, {"users": users}, {})
                backend.display(directory)
                directory.table.selectRow(1)
                capture(backend, "benutzer")
                backend.server_settings({"title": "DeskFlow Demo", "hours": 8})
                capture(backend, "serververwaltung")
                roles = RolePage(
                    backend,
                    {
                        "roles": {k: sorted(v) for k, v in ROLES.items()},
                        "base": sorted(BASE),
                        "catalog": sorted(CATALOG),
                        "system": sorted(SYSTEM),
                    },
                )
                roles.role.setCurrentText(STAFF)
                backend.display(roles)
                capture(backend, "rollen")
            finally:
                if remote.backend:
                    remote.backend.close()
                remote.close()
        finally:
            window.close()
            if not QThreadPool.globalInstance().waitForDone(10000):
                raise TimeoutError("Hintergrundauftrag läuft noch.")
            app.processEvents()


if __name__ == "__main__":
    main()

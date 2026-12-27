"""Eigenständiges, befristet freigegebenes Verwaltungsfenster."""

from collections.abc import Callable

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QKeyEvent, QResizeEvent
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .account_views import AccountDialog, Directory, RolePage, confirm, field, timestamp
from .brand import app_icon, logo
from .client import Client, ClientError
from .components import (
    ActionButton,
    LoadingBar,
    ResponsiveGrid,
    card,
    content_layout,
    label,
)
from .connection import Dispatcher, button
from .icons import icon
from .theme import Colors, Size, Space, apply_theme


class BackendDialog(QDialog):
    def __init__(self, parent: QWidget, action: str) -> None:
        super().__init__(parent)
        self.action = action
        self.colors, self.motion = parent.colors, parent.motion
        self.setWindowTitle("DeskFlow | Backend")
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(Size.search_width)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        layout = content_layout(self)
        layout.addWidget(logo(), 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(label("Backend", "heading"))
        layout.addWidget(
            label(
                {
                    "setup": "Persönliches Administratorpasswort einrichten",
                    "login": "Zusätzliche Anmeldung",
                    "password": "Administratorpasswort ändern",
                }[action],
                "section",
                wrap=True,
            )
        )
        self.fields = {}

        def add(key: str, title: str) -> None:
            edit = field(title, secret=True)
            self.fields[key] = edit
            layout.addWidget(label(title, "entry"))
            layout.addWidget(edit)

        if action != "login":
            layout.addWidget(
                label(
                    "Mindestens 15 Zeichen. Das Administratorpasswort muss vom persönlichen Anmeldepasswort abweichen.",
                    "muted",
                    wrap=True,
                )
            )
            add(
                "current",
                "Anmeldepasswort"
                if action == "setup"
                else "Bisheriges Administratorpasswort",
            )
        add(
            "password",
            "Administratorpasswort"
            if action == "login"
            else "Neues Administratorpasswort",
        )
        if action != "login":
            add("repeat", "Wiederholen")
        self.error = label("", "muted", wrap=True)
        layout.addWidget(self.error)
        actions = QHBoxLayout()
        cancel = button(self, "Abbrechen", self.reject)
        cancel.setAutoDefault(False)
        actions.addWidget(cancel)
        ok = button(
            self,
            "Freigeben" if action == "login" else "Speichern",
            self.accept,
            "lock",
            True,
        )
        ok.setDefault(True)
        actions.addWidget(ok)
        layout.addLayout(actions)
        apply_theme(self, self.colors)

    def accept(self) -> None:
        values = {k: f.text() for k, f in self.fields.items()}
        if len(values["password"]) < 15 or (
            "repeat" in values
            and (
                values.pop("repeat") != values["password"]
                or values["current"] == values["password"]
            )
        ):
            self.error.setText("Länge, Unterschied und Wiederholung prüfen.")
            return
        self.payload = values
        for f in self.fields.values():
            f.clear()
        super().accept()


class Tiles(QWidget):
    def __init__(self, host: "BackendWindow") -> None:
        super().__init__()
        layout = content_layout(self)
        layout.addWidget(label("Verwaltung", "heading"))
        layout.addWidget(
            label(
                "Die Freigabe endet nach fünf Minuten ohne Verwaltungsanfrage, spätestens nach 15 Minuten.",
                "muted",
                wrap=True,
            )
        )
        self.grid = ResponsiveGrid()
        self.tiles = {}
        layout.addLayout(self.grid)
        layout.addStretch()
        for title, symbol, permission, action, detail in (
            (
                "Benutzer- und Mitarbeiterverwaltung",
                "employee",
                "Konten verwalten",
                host.directory,
                "Konten aktiv, Personalprofile geplant",
            ),
            (
                "Rollen und Berechtigungen",
                "team",
                "Rollen verwalten",
                host.roles,
                "Zugriffsrechte zuordnen",
            ),
            (
                "Serververwaltung",
                "settings",
                "Server verwalten",
                lambda: host.call("GET", "settings", host.server_settings),
                "Name und Sitzungsdauer",
            ),
            (
                "Sicherheit",
                "lock",
                "System konfigurieren",
                host.change_password,
                "Administratorpasswort ändern",
            ),
            (
                "Systemprotokolle",
                "book",
                "Sicherheitsprotokoll",
                host.audit,
                "Sicherheitsereignisse einsehen",
            ),
            ("Teamverwaltung", "team", "Konten verwalten", None, "In Planung"),
            (
                "Unternehmensverwaltung",
                "clients",
                "System konfigurieren",
                None,
                "In Planung",
            ),
            ("Zeiterfassung", "clock", "System konfigurieren", None, "In Planung"),
            ("Projektverwaltung", "folder", "System konfigurieren", None, "In Planung"),
            (
                "Dokumentenverwaltung",
                "file",
                "System konfigurieren",
                None,
                "In Planung",
            ),
            ("Datensicherung", "tasks", "Server verwalten", None, "In Planung"),
        ):
            if "Einstellungen." + permission not in host.rights:
                continue
            tile = ActionButton(host.motion, "", role="metric")
            tile.setAccessibleName(title)
            tile.setAccessibleDescription(detail)
            tile.setMinimumHeight(Size.tile_height)
            tile.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            tile.set_colors(host.colors)
            box = QVBoxLayout(tile)
            box.setContentsMargins(Space.md, Space.sm, Space.md, Space.sm)
            box.setSpacing(Space.xs)
            glyph = label("", "badge")
            glyph.setProperty("glyph", symbol)
            glyph.setFixedSize(Size.button, Size.button)
            glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
            glyph.setPixmap(
                icon(symbol, host.colors.accent_text).pixmap(
                    QSize(Size.icon, Size.icon), 2
                )
            )
            box.addWidget(glyph)
            box.addWidget(label(title, "section", wrap=True))
            box.addWidget(label(detail, "muted", wrap=True))
            for child in tile.findChildren(QWidget):
                child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            if action:
                tile.clicked.connect(lambda checked=False, fn=action: fn())
            else:
                tile.setEnabled(False)
            self.grid.widgets.append(tile)
            self.tiles[title] = tile
        self.grid.arrange(1)

    def resizeEvent(self, event: QResizeEvent) -> None:
        self.grid.arrange(
            max(1, min(4, (self.width() - Space.lg * 2) // Size.tile_width))
        )
        super().resizeEvent(event)


class BackendWindow(QMainWindow):
    def __init__(self, host: QMainWindow, client: Client, rights: list[str]) -> None:
        # Ein unabhängiges Fenster kann unter Windows hinter den Arbeitsbereich treten.
        super().__init__()
        self.host = host
        self.client = client
        self.rights = rights
        self.motion, self.colors = host.motion, host.colors
        self.worker = Dispatcher(self)
        self.locked = False
        self.discard_prompt: QMessageBox | None = None
        self.request_error = ""
        self.setWindowTitle("DeskFlow | Backend")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(Size.min_width, Size.min_height)
        self.resize(Size.default_width, Size.default_height)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        bar = QFrame()
        bar.setObjectName("toolbar")
        top = QHBoxLayout(bar)
        top.addWidget(logo())
        top.addWidget(label("DeskFlow", "brand"))
        top.addWidget(button(self, "Backend", self.home, "home"))
        self.message = label("", "muted", wrap=True)
        top.addWidget(self.message, 1)
        top.addWidget(button(self, "Sperren", self.lock, "lock"))
        self.back = button(self, "Zurück zum Arbeitsbereich", self.close, "back", True)
        top.addWidget(self.back)
        layout.addWidget(bar)
        self.loading = LoadingBar(self.motion)
        self.loading.set_loading(False)
        layout.addWidget(self.loading)
        self.page = QScrollArea()
        self.page.setFrameShape(QFrame.Shape.NoFrame)
        self.page.setWidgetResizable(True)
        layout.addWidget(self.page, 1)
        self.timer = QTimer(self)
        self.limit = QTimer(self)
        for timer, ms in (
            (self.timer, Size.backend_idle),
            (self.limit, Size.backend_limit),
        ):
            timer.setSingleShot(True)
            timer.timeout.connect(self.lock)
            timer.start(ms)
        self.home()
        self.theme(host.colors)

    def theme(self, colors: Colors) -> None:
        self.colors = colors
        apply_theme(self, colors)
        for b in self.findChildren(ActionButton):
            b.set_colors(colors)
        if isinstance(self.page.widget(), Tiles):
            self.home()

    def home(self) -> None:
        if self.worker.busy or self.locked or self.confirm_discard(self.home):
            return
        self.display(Tiles(self))

    def display(self, page: QWidget) -> None:
        page.setObjectName("serverPage")
        old = self.page.takeWidget()
        if old:
            old.hide()
            old.deleteLater()
        self.page.setWidget(page)
        if self.isVisible():
            self.motion.fade_in(page)

    def dispatch(self, work: Callable, callback: Callable) -> None:
        if self.locked or self.worker.busy:
            return
        self.page.setEnabled(False)
        self.loading.set_loading(True)
        self.message.setText("Anfrage läuft …")

        def done(data: object, error: ClientError | None) -> None:
            if error and (not error.status or error.status >= 500):
                self.request_error = str(error)
            else:
                self.request_error = ""
            if self.locked:
                if isinstance(data, tuple):
                    self.client = data[0]
                self.revoke()
                return
            if not self.client.logged:
                self.show_session_loss()
                return
            self.page.setEnabled(True)
            self.loading.set_loading(False)
            if error:
                self.message.setText(str(error))
                if error.status in (401, 403, 0):
                    self.lock()
                return
            self.timer.start()
            self.message.clear()
            callback(data)

        self.worker.start(work, done)

    def call(
        self,
        method: str,
        path: str,
        callback: Callable,
        data: dict | None = None,
        params: dict | None = None,
    ) -> None:
        self.dispatch(lambda: self.client.request(method, path, data, params), callback)

    def change_password(self) -> None:
        dialog = BackendDialog(self, "password")
        if dialog.exec():
            payload = dialog.payload

            def changed(result: tuple) -> None:
                self.client, self.rights = result
                self.limit.start()
                self.message.setText("Administratorpasswort geändert.")

            self.dispatch(lambda: self.client.unlock("password", payload), changed)
        dialog.deleteLater()

    def logout(self) -> None:
        self.host.logout()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() != Qt.Key.Key_Escape:
            super().keyPressEvent(event)
            return
        if self.worker.busy or any(d.isVisible() for d in self.findChildren(QDialog)):
            return
        self.close()

    def confirm_discard(self, leave: Callable) -> bool:
        page = self.page.widget()
        if page is None or not page.property("unsaved"):
            return False
        if self.discard_prompt or self.worker.busy:
            return True
        dialog = QMessageBox(self)
        self.discard_prompt = dialog
        dialog.setWindowTitle("Ungespeicherte Änderungen")
        dialog.setText("Ungespeicherte Änderungen verwerfen?")
        discard = dialog.addButton("Verwerfen", QMessageBox.ButtonRole.DestructiveRole)
        cancel = dialog.addButton("Abbrechen", QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(cancel)
        dialog.setEscapeButton(cancel)

        def finished() -> None:
            self.discard_prompt = None
            dialog.deleteLater()
            if self.locked or self.page.widget() is not page:
                return
            if dialog.clickedButton() == discard:
                page.setProperty("unsaved", False)
                leave()

        dialog.finished.connect(finished)
        dialog.open()
        return True

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self.locked and self.client.logged and self.confirm_discard(self.close):
            event.ignore()
            return
        self.lock()
        super().closeEvent(event)

    def lock(self) -> None:
        if not self.locked:
            self.locked = True
            self.timer.stop()
            self.limit.stop()
            self.host.message.setText(
                "Backend lokal gesperrt. Freigabe wird widerrufen …"
            )
            for dialog in self.findChildren(QDialog):
                dialog.reject()
            self.centralWidget().hide()
            self.hide()
            if self.host.user and not self.host.leaving:
                self.host.setWindowState(
                    self.host.windowState() & ~Qt.WindowState.WindowMinimized
                )
                self.host.show()
                self.host.raise_()
                self.host.activateWindow()
            if not self.worker.busy:
                self.revoke()

    def show_session_loss(self) -> None:
        status = self.host.client.session_notice or "Bitte erneut anmelden."
        self.host.login_page(f"{self.request_error} {status}".strip())

    def revoke(self) -> None:
        def done(_: dict, error: ClientError | None) -> None:
            self.host.backend = None
            if self.host.user and not self.host.client.logged and not self.host.leaving:
                self.show_session_loss()
            elif self.host.user and not self.host.leaving:
                status = (
                    "Backend lokal gesperrt. Serverbestätigung fehlt."
                    if error
                    else "Backend gesperrt."
                )
                self.host.message.setText(f"{self.request_error} {status}".strip())
            self.deleteLater()

        self.worker.start(self.client.lock_backend, done)

    def directory(self, params: dict | None = None) -> None:
        self.call(
            "GET",
            "users",
            lambda data: self.display(Directory(self, data, params or {})),
            params=params,
        )

    def roles(self) -> None:
        self.call("GET", "roles", lambda data: self.display(RolePage(self, data)))

    def server_settings(self, data: dict) -> None:
        page = QWidget()
        layout = content_layout(page)
        layout.addWidget(label("Serververwaltung", "heading", wrap=True))
        frame, body = card()
        title = field("Anzeigename des Servers", data["title"])
        body.addWidget(label("Anzeigename des Servers", "section"))
        body.addWidget(title)
        hours = QSpinBox()
        hours.setRange(1, 8)
        hours.setValue(data["hours"])

        def changed() -> None:
            page.setProperty(
                "unsaved",
                title.text() != data["title"] or hours.value() != data["hours"],
            )

        title.textChanged.connect(changed)
        hours.valueChanged.connect(changed)
        hours.setAccessibleName("Sitzungsdauer in Stunden")
        body.addWidget(label("Sitzungsdauer in Stunden", "section"))
        body.addWidget(hours)

        def save() -> None:
            if confirm(self, "Servereinstellungen ändern und alle Sitzungen beenden?"):
                self.call(
                    "PUT",
                    "settings",
                    lambda _: self.logout(),
                    {"title": title.text(), "hours": hours.value()},
                )

        body.addWidget(button(self, "Änderungen speichern", save, primary=True))
        layout.addWidget(frame)
        layout.addStretch()
        self.display(page)

    def audit(self) -> None:
        def show(data: dict) -> None:
            page = QWidget()
            layout = content_layout(page)
            layout.addWidget(label("Sicherheitsprotokoll", "heading"))
            items = QListWidget()
            for r in data["events"]:
                items.addItem(
                    f"{timestamp(r['at'])}   Konto {r['actor'] or '-'}   Ziel {r['target'] or '-'}   {r['event']}"
                )
            layout.addWidget(items)
            self.display(page)

        self.call("GET", "audit", show)

    def edit(self, kind: str, user: dict, path: str) -> None:
        dialog = AccountDialog(self, kind, user)
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        if not dialog.exec():
            dialog.deleteLater()
            return

        def saved(_: dict) -> None:
            self.directory()

        self.call("POST" if path == "users" else "PUT", path, saved, dialog.payload)
        dialog.deleteLater()

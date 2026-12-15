"""Separates Serverfenster ohne Zugriff auf lokale Fachdaten."""

from collections.abc import Callable

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QListWidget,
    QMainWindow,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .account_views import AccountDialog, Directory, RolePage, confirm, field, timestamp
from .client import DEFAULT, Client, ClientError
from .components import ActionButton, card, content_layout, label
from .connection import ConnectionDialog, Dispatcher, button
from .motion import Motion
from .theme import DARK, LIGHT, Size, Space, apply_theme
from .views import placeholder
from .window import NAVIGATION


class RemoteWindow(QMainWindow):
    def __init__(self, settings: QSettings, client: Client | None = None) -> None:
        super().__init__()
        self.settings = settings
        invalid = False
        try:
            self.client = client or Client(settings.value("server/url", DEFAULT))
        except ClientError:
            self.client = Client(DEFAULT)
            invalid = True
        self.worker = Dispatcher(self)
        self.user = {}
        self.switch = False
        self.compact = settings.value(
            "darstellung/kompakte_seitenleiste", False, type=bool
        )
        self.colors = (
            DARK if settings.value("darstellung/dunkel", False, type=bool) else LIGHT
        )
        self.motion = Motion(
            self, settings.value("darstellung/animationen", True, type=bool)
        )
        self.setWindowTitle("DeskFlow | Mehrbenutzerbetrieb")
        self.setMinimumSize(Size.min_width, Size.min_height)
        self.resize(Size.default_width, Size.default_height)
        if settings.contains("fenster/geometrie"):
            self.restoreGeometry(settings.value("fenster/geometrie"))
        root = QWidget()
        self.setCentralWidget(root)
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        self.nav = QScrollArea()
        self.nav.setObjectName("navigation")
        self.nav.setWidgetResizable(True)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        row.addWidget(self.nav)
        area = QVBoxLayout()
        row.addLayout(area, 1)
        self.bar = QFrame()
        self.bar.setObjectName("toolbar")
        top = QHBoxLayout(self.bar)
        self.collapse = button(self, "Navigation umschalten", self.toggle, "sidebar")
        self.collapse.setText("")
        top.addWidget(self.collapse)
        top.addWidget(label("DeskFlow", "brand"))
        self.message = label("", "muted", wrap=True)
        top.addWidget(self.message, 1)
        self.exit_button = button(self, "Abmelden", self.logout, "user")
        top.addWidget(self.exit_button)
        area.addWidget(self.bar)
        self.page = QScrollArea()
        self.page.setFrameShape(QFrame.Shape.NoFrame)
        self.page.setWidgetResizable(True)
        area.addWidget(self.page, 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.ping)
        self.timer.setInterval(30000)
        apply_theme(self, self.colors)
        self.login_page()
        if invalid:
            self.message.setText(
                "Ungültige Adresse. Bitte zuerst den Server konfigurieren."
            )
            self.username.setEnabled(False)
            self.password.setEnabled(False)

    def display(self, page: QWidget) -> None:
        page.setObjectName("serverPage")
        old = self.page.takeWidget()
        if old:
            old.hide()
            old.deleteLater()
        self.page.setWidget(page)
        if self.isVisible():
            self.motion.fade_in(page)

    def login_page(self, message: str = "Nicht angemeldet") -> None:
        self.timer.stop()
        self.user = {}
        self.nav.hide()
        old = self.nav.takeWidget()
        self.buttons = {}
        if old:
            old.deleteLater()
        self.collapse.hide()
        self.exit_button.hide()
        self.message.setText(message)
        page = QWidget()
        layout = content_layout(page)
        layout.addStretch()
        panel, body = card(padding=Space.lg)
        panel.setFixedWidth(Size.search_width)
        body.addWidget(label("Anmelden", "heading"))
        body.addWidget(label("Mehrbenutzerbetrieb", "section"))
        body.addWidget(label(self.client.server, "muted", wrap=True))
        self.username = field("Benutzername")
        self.password = field("Passwort", secret=True)
        for title, edit in (
            ("Benutzername", self.username),
            ("Passwort", self.password),
        ):
            body.addWidget(label(title, "entry"))
            body.addWidget(edit)
        self.password.returnPressed.connect(self.sign_in)
        self.username.returnPressed.connect(self.password.setFocus)
        body.addWidget(button(self, "Anmelden", self.sign_in, "user", True))
        body.addWidget(
            button(self, "Betriebsart und Server", self.configure, "settings")
        )
        layout.addWidget(panel, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch()
        self.display(page)
        self.username.setFocus()

    def sign_in(self) -> None:
        if not self.username.isEnabled():
            return
        payload = {"username": self.username.text(), "password": self.password.text()}
        self.password.clear()
        self.dispatch(lambda: self.client.login(payload), self.signed_in)

    def signed_in(self, user: dict) -> None:
        if user.get("must_change"):
            self.edit("Passwort ändern", {}, "password")
            if not self.worker.busy:
                self.logout()
            return
        self.user = user
        self.exit_button.show()
        self.collapse.show()
        self.nav.show()
        self.navigation()
        self.home()
        self.timer.start()

    def navigation(self) -> None:
        widget = QWidget()
        widget.setObjectName("navigationEntries")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(Space.xs, Space.md, Space.xs, Space.md)
        layout.setSpacing(Space.xxs)
        self.nav.setFixedWidth(Size.sidebar_compact if self.compact else Size.sidebar)
        self.buttons = {}

        def add(title: str, symbol: str, fn: Callable) -> None:
            b = button(self, title, fn, symbol)
            b.setToolTip(title)
            b.setProperty("nav", True)
            if self.compact:
                b.setText("")
            layout.addWidget(b)
            self.buttons[title] = b

        rights = self.user["permissions"]
        add("Übersicht", "home", self.home)
        for title, symbol in NAVIGATION.items():
            if title not in ("Übersicht", "Einstellungen") and any(
                r.startswith(title + ".") for r in rights
            ):
                add(title, symbol, lambda t=title: self.display(placeholder(t)))
        if "Einstellungen.Konten verwalten" in rights:
            add("Benutzerverwaltung", "employee", self.directory)
        if "Einstellungen.Rollen verwalten" in rights:
            add("Rollen", "team", self.roles)
        if "Einstellungen.Server verwalten" in rights:
            add(
                "Serververwaltung",
                "settings",
                lambda: self.call("GET", "settings", self.server_settings),
            )
        if "Einstellungen.Sicherheitsprotokoll" in rights:
            add("Sicherheitsprotokoll", "book", self.audit)
        layout.addStretch()
        add("Einstellungen", "settings", self.preferences)
        old = self.nav.takeWidget()
        if old:
            old.deleteLater()
        self.nav.setWidget(widget)

    def toggle(self) -> None:
        self.compact = not self.compact
        self.settings.setValue("darstellung/kompakte_seitenleiste", self.compact)
        self.navigation()

    def home(self) -> None:
        page = QWidget()
        layout = content_layout(page)
        layout.addWidget(label("Übersicht", "heading"))
        panel, body = card("hero", Space.lg)
        body.addWidget(label(self.user["display"], "section", wrap=True))
        body.addWidget(label(", ".join(self.user["roles"]), "entry", wrap=True))
        body.addWidget(
            label(
                self.user.get("title", "DeskFlow") + " | " + self.client.server,
                "muted",
                wrap=True,
            )
        )
        layout.addWidget(panel)
        layout.addWidget(
            label(
                "Serverkonto aktiv. Lokale Aufgaben und Termine bleiben auf diesem Gerät. Die Fachmodule im Serverbetrieb sind in Planung.",
                "muted",
                wrap=True,
            )
        )
        layout.addStretch()
        self.display(page)

    def preferences(self) -> None:
        page = QWidget()
        layout = content_layout(page)
        layout.addWidget(label("Einstellungen", "heading"))
        panel, body = card()
        body.addWidget(label(self.user["username"], "section"))
        body.addWidget(
            button(
                self,
                "Mein Profil",
                lambda: self.edit("Mein Profil", self.user, "me"),
                "user",
            )
        )
        body.addWidget(
            button(
                self,
                "Passwort ändern",
                lambda: self.edit("Passwort ändern", {}, "password"),
            )
        )
        body.addWidget(
            button(self, "Betriebsart und Server", self.configure, "settings")
        )
        dark = QCheckBox("Dunkler Darstellungsmodus")
        dark.setChecked(self.colors == DARK)
        dark.toggled.connect(self.theme)
        body.addWidget(dark)
        motion = QCheckBox("Animationen aktivieren")
        motion.setChecked(self.motion.enabled)
        motion.toggled.connect(self.motion.set_enabled)
        motion.toggled.connect(
            lambda value: self.settings.setValue("darstellung/animationen", value)
        )
        body.addWidget(motion)
        layout.addWidget(panel)
        layout.addStretch()
        self.display(page)

    def theme(self, dark: bool) -> None:
        self.settings.setValue("darstellung/dunkel", dark)
        self.colors = DARK if dark else LIGHT
        apply_theme(self, self.colors)
        for b in self.findChildren(ActionButton):
            b.set_colors(self.colors)

    def configure(self) -> None:
        dialog = ConnectionDialog(self, True, self.client.server, self.colors)
        if dialog.exec():
            if dialog.mode.currentIndex():
                self.settings.setValue("server/url", dialog.url.text())
            self.settings.setValue("server/aktiv", bool(dialog.mode.currentIndex()))
            self.switch = True
            self.close()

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
        if not dialog.exec():
            dialog.deleteLater()
            return

        def saved(_: dict) -> None:
            if path == "password":
                self.logout()
            elif path == "me":
                self.call("GET", "me", self.signed_in)
            else:
                self.directory()

        self.call("POST" if path == "users" else "PUT", path, saved, dialog.payload)
        dialog.deleteLater()

    def ping(self) -> None:
        if not self.worker.busy and not QApplication.activeModalWidget():
            self.call("GET", "me", lambda _: None)

    def call(
        self,
        method: str,
        path: str,
        callback: Callable,
        data: dict | None = None,
        params: dict | None = None,
    ) -> None:
        self.dispatch(lambda: self.client.request(method, path, data, params), callback)

    def dispatch(self, work: Callable, callback: Callable) -> None:
        if self.worker.busy:
            return
        self.centralWidget().setEnabled(False)
        self.message.setText("Verbindung wird geprüft …")

        def done(data: dict, error: ClientError | None) -> None:
            self.centralWidget().setEnabled(True)
            if error:
                if (
                    error.status == 401
                    or not self.user
                    or not error.status
                    or error.status >= 500
                ):
                    if self.client.logged:
                        self.logout(str(error))
                    else:
                        self.login_page(str(error))
                else:
                    self.message.setText(str(error))
                return
            self.message.setText("Verbunden mit " + self.client.server)
            callback(data)

        self.worker.start(work, done)

    def logout(self, notice: str = "Abgemeldet") -> None:
        self.timer.stop()
        self.login_page("Abmeldung läuft …")
        self.centralWidget().setEnabled(False)

        def done(data: dict, error: ClientError | None) -> None:
            self.centralWidget().setEnabled(True)
            self.message.setText(str(error) if error else notice)

        self.worker.start(self.client.logout, done)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.worker.busy:
            event.ignore()
            return
        if self.client.logged:
            event.ignore()
            self.timer.stop()
            self.centralWidget().setEnabled(False)

            def finish(data: dict, error: ClientError | None) -> None:
                if self.client.logged:
                    self.centralWidget().setEnabled(True)
                    self.message.setText("Anmeldespeicher prüfen.")
                    return
                self.close()

            self.worker.start(self.client.logout, finish)
            return
        self.settings.setValue("fenster/geometrie", self.saveGeometry())
        super().closeEvent(event)

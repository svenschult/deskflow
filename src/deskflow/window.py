from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import (
    QPoint,
    QSettings,
    QSize,
    QStandardPaths,
    QStringListModel,
    Qt,
    QThreadPool,
    QTimer,
)
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QKeySequence,
    QResizeEvent,
    QShortcut,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCompleter,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .components import ActionButton, SidebarFrame, card, label
from .database import Database, Snapshot
from .database_job import DatabaseJob, DatabaseResult
from .demo import Entry, demo_entries, format_date
from .icons import icon
from .models import ApplicationSetting, Appointment, Task
from .motion import Motion
from .overview import Overview
from .planner import (
    DeleteDialog,
    PlannerDialog,
    PlannerPage,
    appointment_entry,
    task_entry,
)
from .theme import DARK, LIGHT, Size, Space, apply_theme
from .views import CreateDialog, NoticesDialog, Preferences, StyledDialog, placeholder

NAVIGATION = {
    "Übersicht": "home",
    "E-Mails": "mail",
    "Tickets": "ticket",
    "Kalender": "calendar",
    "Aufgaben": "tasks",
    "Kontakte": "user",
    "Kundenverwaltung": "clients",
    "Mitarbeiter": "employee",
    "Teams": "team",
    "Zeiterfassung": "clock",
    "Messenger": "chat",
    "Projekte": "folder",
    "Dokumente": "file",
    "Wissensdatenbank": "book",
    "Auswertungen": "chart",
    "Einstellungen": "settings",
}


class OverviewScroll(QScrollArea):
    def __init__(self, overview: Overview) -> None:
        super().__init__()
        self.overview = overview
        self.setWidgetResizable(True)
        self.setWidget(overview)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.overview.set_available_width(self.viewport().width())


class MainWindow(QMainWindow):
    def __init__(
        self,
        today: date | None = None,
        settings: QSettings | None = None,
        *,
        database: Database | None = None,
    ) -> None:
        super().__init__()
        self.settings = (
            settings if settings is not None else QSettings("DeskFlow", "DeskFlow")
        )
        app_directory = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
        self.database = (
            database
            if database is not None
            else Database(Path(app_directory) / "deskflow.sqlite3")
        )
        self.today = today
        self.snapshot: Snapshot | None = None
        self.demo_entries: dict[str, list[Entry]] = {}
        self.database_result = DatabaseResult()
        self.database_result.finished.connect(
            self._database_finished, Qt.ConnectionType.QueuedConnection
        )
        self.database_busy = False
        self.pending_message = ""
        self.pending_editor: PlannerDialog | None = None
        self.setWindowTitle("DeskFlow")
        self.setMinimumSize(Size.min_width, Size.min_height)
        self.resize(Size.default_width, Size.default_height)
        self.dark = self.settings.value("darstellung/dunkel", False, type=bool)
        self.compact = self.settings.value(
            "darstellung/kompakte_seitenleiste", False, type=bool
        )
        self.colors = DARK if self.dark else LIGHT
        self.motion = Motion(
            self, self.settings.value("darstellung/animationen", True, type=bool)
        )
        self.pages: dict[str, QWidget] = {}
        self.nav_buttons: dict[str, ActionButton] = {}
        self.nav_group = QButtonGroup(self)
        self.messages: list[str] = []
        self._theme_overlay: QLabel | None = None
        self._dialog: StyledDialog | None = None
        self._ticket_number = 1043

        shell = QWidget()
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        self.sidebar = self._sidebar()
        shell_layout.addWidget(self.sidebar)
        workspace = QVBoxLayout()
        workspace.setContentsMargins(0, 0, 0, 0)
        workspace.setSpacing(0)
        workspace.addWidget(self._toolbar())
        self.database_status, status_layout = card(padding=Space.xs)
        self.database_message = label("", "muted", wrap=True)
        status_layout.addWidget(self.database_message)
        self.database_retry = ActionButton(self.motion, "Erneut versuchen")
        self.database_retry.clicked.connect(self._initialize_database)
        status_layout.addWidget(self.database_retry)
        workspace.addWidget(self.database_status)
        self.database_status.hide()
        self.stack = QStackedWidget()
        workspace.addWidget(self.stack, 1)
        shell_layout.addLayout(workspace, 1)
        self.setCentralWidget(shell)

        self.overview = Overview(today or date.today(), self.motion)
        self.overview.navigate.connect(self.open_page)
        self.preferences = Preferences()
        self.switch = False
        self.preferences.connection.clicked.connect(self.configure_server)
        self.preferences.theme_changed.connect(self.set_dark_mode)
        self.preferences.animations_changed.connect(self.set_animations)
        self.preferences.demo_changed.connect(self.set_demo)
        self.planners = {
            name: PlannerPage(name, self.motion) for name in ("Aufgaben", "Kalender")
        }
        for name, planner in self.planners.items():
            planner.create_requested.connect(lambda page=name: self.open_creation(page))
            planner.edit_requested.connect(self._edit_record)
            planner.delete_requested.connect(self._confirm_delete)
        self.planners["Aufgaben"].complete_requested.connect(self._complete_task)
        for page in NAVIGATION:
            if page == "Übersicht":
                scroll = OverviewScroll(self.overview)
            else:
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                if page == "Einstellungen":
                    scroll.setWidget(self.preferences)
                elif page in self.planners:
                    scroll.setWidget(self.planners[page])
                else:
                    scroll.setWidget(placeholder(page))
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            self.pages[page] = scroll
            self.stack.addWidget(scroll)

        self.toast, toast_layout = card("toast")
        self.toast.setParent(shell)
        self.toast.setFixedWidth(Size.toast_width)
        self.toast_shadow = QGraphicsDropShadowEffect(self.toast)
        self.toast_shadow.setBlurRadius(Space.lg)
        self.toast_shadow.setOffset(0, Space.xxs)
        self.toast.setGraphicsEffect(self.toast_shadow)
        self.toast_message = label("", "entry", wrap=True)
        toast_layout.addWidget(self.toast_message)
        self.toast.hide()
        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(self.toast.hide)
        self.search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        self.search_shortcut.activated.connect(self.focus_search)

        self._refresh_search()
        self._apply_colors()
        self._sync_sidebar()
        self.sidebar.panelWidth = Size.sidebar_compact if self.compact else Size.sidebar
        self.open_page("Übersicht")
        geometry = self.settings.value("fenster/geometrie")
        if geometry:
            self.restoreGeometry(geometry)
        self._initialize_database()
        self.day_timer = QTimer(self)
        self.day_timer.timeout.connect(self._refresh_time)
        self.day_timer.start(60_000)

    def configure_server(self) -> None:
        from .client import DEFAULT
        from .connection import ConnectionDialog

        dialog = ConnectionDialog(
            self, False, self.settings.value("server/url", DEFAULT), self.colors
        )
        if dialog.exec() and dialog.mode.currentIndex():
            self.settings.setValue("server/url", dialog.url.text())
            self.settings.setValue("server/aktiv", True)
            self.switch = True
            self.close()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._adapt_toolbar()
        self.overview.show_progress()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.settings.setValue("fenster/geometrie", self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._adapt_toolbar()
        if self.toast.isVisible():
            self.motion.cancel(self.toast, "pos")
            self.toast.move(self._toast_position())
        self._remove_theme_overlay()

    def _sidebar(self) -> SidebarFrame:
        sidebar = SidebarFrame()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(Space.sm, Space.md, Space.sm, Space.md)
        layout.setSpacing(Space.xxs)

        branding = QHBoxLayout()
        branding.setSpacing(Space.xs)
        self.logo = label("", "badge")
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setFixedSize(Size.button + Space.xxs, Size.button + Space.xxs)
        branding.addWidget(self.logo)
        self.wordmark = label("DeskFlow", "brand")
        branding.addWidget(self.wordmark, 1)
        layout.addLayout(branding)
        layout.addSpacing(Space.md)

        self.navigation_scroll = QScrollArea()
        self.navigation_scroll.setObjectName("navigation")
        self.navigation_scroll.setWidgetResizable(True)
        self.navigation_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.navigation_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        entries = QWidget()
        entries.setObjectName("navigationEntries")
        self.navigation_scroll.viewport().setObjectName("navigationViewport")
        buttons = QVBoxLayout(entries)
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(Space.xxs)
        self.navigation_scroll.setWidget(entries)
        layout.addWidget(self.navigation_scroll, 1)

        for name, symbol in NAVIGATION.items():
            button = ActionButton(self.motion, name, symbol)
            button.setProperty("nav", True)
            button.setCheckable(True)
            button.setToolTip(name)
            button.setAccessibleName(name)
            button.clicked.connect(
                lambda checked=False, page=name: self.open_page(page, focus=True)
            )
            self.nav_group.addButton(button)
            self.nav_buttons[name] = button
            if name == "Einstellungen":
                layout.addWidget(button)
            else:
                buttons.addWidget(button)
        buttons.addStretch()
        return sidebar

    def _toolbar(self) -> QFrame:
        toolbar = QFrame()
        toolbar.setObjectName("toolbar")
        layout = QHBoxLayout(toolbar)
        layout.setSpacing(Space.xs)
        layout.setContentsMargins(Space.md, Space.xs, Space.md, Space.xs)

        self.sidebar_toggle = ActionButton(self.motion, "", "sidebar")
        self.sidebar_toggle.clicked.connect(self.toggle_sidebar)
        layout.addWidget(self.sidebar_toggle)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Suchen …  (Strg+K)")
        self.search.setAccessibleName("DeskFlow durchsuchen")
        self.search.setMinimumHeight(Size.button)
        self.search.setMaximumWidth(Size.search_width)
        self.search.setClearButtonEnabled(True)
        self.search_icon = self.search.addAction(
            icon("search", self.colors.muted), QLineEdit.ActionPosition.LeadingPosition
        )
        self.search_model = QStringListModel(self)
        completer = QCompleter(self.search_model, self.search)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.activated.connect(self._open_search_result)
        self.search.setCompleter(completer)
        self.search.returnPressed.connect(self._submit_search)
        layout.addWidget(self.search, 1)
        layout.addStretch()

        self.google = label("Google · Nicht verbunden", "badge")
        self.google.setProperty("tone", "warning")
        self.google.setToolTip("Google ist nicht verbunden.")
        self.google.setAccessibleName("Google nicht verbunden")
        layout.addWidget(self.google)

        self.create = ActionButton(self.motion, "Erstellen", "plus", "primary")
        self.create.setAccessibleName("Schnellerstellung")
        self.create.setToolTip("Aufgabe oder Termin erstellen")
        self.create.clicked.connect(lambda: self.open_creation())
        layout.addWidget(self.create)
        self.notifications = ActionButton(self.motion, "", "bell")
        self.notifications.setAccessibleName("Benachrichtigungen")
        self.notifications.setToolTip("Benachrichtigungen öffnen")
        self.notifications.clicked.connect(self.open_notifications)
        layout.addWidget(self.notifications)

        self.profile = QToolButton()
        self.profile.setText("Lokal")
        self.profile.setAccessibleName("Lokales Profil")
        self.profile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.profile.setMinimumHeight(Size.button)
        self.profile.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        profile_menu = QMenu(self.profile)
        self.theme_action = profile_menu.addAction("Dunkler Darstellungsmodus")
        self.theme_action.setCheckable(True)
        self.theme_action.triggered.connect(self.set_dark_mode)
        self.animation_action = profile_menu.addAction("Animationen aktivieren")
        self.animation_action.setCheckable(True)
        self.animation_action.triggered.connect(self.set_animations)
        profile_menu.addAction(
            "Einstellungen", lambda: self.open_page("Einstellungen", focus=True)
        )
        self.profile.setMenu(profile_menu)
        layout.addWidget(self.profile)
        return toolbar

    def _adapt_toolbar(self) -> None:
        compact = self.width() < Size.toolbar_breakpoint
        self.google.setText(
            "Google · Getrennt" if compact else "Google · Nicht verbunden"
        )
        self.create.setText("" if compact else "Erstellen")
        self.profile.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonIconOnly
            if compact
            else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )

    def toggle_sidebar(self) -> None:
        self.compact = not self.compact
        self.settings.setValue("darstellung/kompakte_seitenleiste", self.compact)
        if self.compact:
            self._sync_sidebar()
        self.motion.property(
            self.sidebar,
            "panelWidth",
            self.sidebar.width(),
            Size.sidebar_compact if self.compact else Size.sidebar,
            done=self._sync_sidebar,
        )

    def _sync_sidebar(self) -> None:
        self.wordmark.setVisible(not self.compact)
        for name, button in self.nav_buttons.items():
            button.setText("" if self.compact else name)
        text = "Seitenleiste ausklappen" if self.compact else "Seitenleiste einklappen"
        self.sidebar_toggle.setAccessibleName(text)
        self.sidebar_toggle.setToolTip(text)

    def open_page(self, name: str, *, focus: bool = False) -> None:
        if name not in self.pages:
            return
        page = self.pages[name]
        if self.stack.currentWidget() is not page:
            self.stack.setCurrentWidget(page)
            if self.isVisible():
                self.motion.fade_in(page.widget())
        self.nav_buttons[name].setChecked(True)
        if name != "Einstellungen":
            self.navigation_scroll.ensureWidgetVisible(self.nav_buttons[name], 0, 0)
        self.search.clear()
        if focus:
            page.setFocus(Qt.FocusReason.OtherFocusReason)

    def focus_search(self) -> None:
        self.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.search.selectAll()

    def _refresh_search(self) -> None:
        self.search_results = {name: name for name in NAVIGATION}
        for page, entries in self.overview.entries.items():
            for entry in entries:
                self.search_results[f"{entry.title} · {page}"] = page
        self.search_model.setStringList(list(self.search_results))

    def _open_search_result(self, result: str) -> None:
        if result in self.search_results:
            self.open_page(self.search_results[result], focus=True)

    def _submit_search(self) -> None:
        text = self.search.text().strip()
        query = text.casefold()
        if not query:
            return
        exact = next(
            (name for name in self.search_results if name.casefold() == query), None
        )
        matches = [name for name in self.search_results if query in name.casefold()]
        areas = [name for name in matches if name in NAVIGATION]
        if exact:
            self._open_search_result(exact)
        elif len(areas) == 1:
            self._open_search_result(areas[0])
        elif len(matches) == 1:
            self._open_search_result(matches[0])
        else:
            self.search.completer().complete()
            if not matches:
                self.show_notice("Kein passender Eintrag gefunden.", retain=False)

    def open_creation(self, page: str | None = None) -> None:
        if self.database_busy or self.snapshot is None:
            return
        if self.snapshot.demo:
            dialog = CreateDialog(self, self.colors, self.motion)
            dialog.submitted.connect(self._create_demo_entry)
            self._open_dialog(dialog)
        else:
            self._open_editor(page)

    def _open_editor(
        self, page: str | None, record: Task | Appointment | None = None
    ) -> None:
        dialog = PlannerDialog(self, self.colors, self.motion, page, record)
        dialog.submitted.connect(self._save_record)
        self._open_dialog(dialog)

    def _edit_record(self, record: Task | Appointment) -> None:
        self._open_editor(
            "Aufgaben" if isinstance(record, Task) else "Kalender", record
        )

    def _save_record(self, record: Task | Appointment) -> None:
        editor = self._dialog
        if isinstance(editor, PlannerDialog):
            editor.set_saving(True)
            self.pending_editor = editor
        if isinstance(record, Task):
            self._run_database(
                lambda: self.database.save_task(record), "Aufgabe gespeichert."
            )
        else:
            self._run_database(
                lambda: self.database.save_appointment(record), "Termin gespeichert."
            )

    def _complete_task(self, record: Task) -> None:
        if record.id is not None:
            self._run_database(
                lambda: self.database.complete_task(record.id), "Aufgabe abgeschlossen."
            )

    def _confirm_delete(self, record: Task | Appointment) -> None:
        record_id = record.id
        if record_id is None:
            return
        dialog = DeleteDialog(self, self.colors, self.motion, record.title)
        if isinstance(record, Task):
            dialog.accepted.connect(
                lambda: self._run_database(
                    lambda: self.database.delete_task(record_id), "Aufgabe gelöscht."
                )
            )
        else:
            dialog.accepted.connect(
                lambda: self._run_database(
                    lambda: self.database.delete_appointment(record_id),
                    "Termin gelöscht.",
                )
            )
        self._open_dialog(dialog)

    def _initialize_database(self) -> None:
        message = "Lokale Daten werden geladen …"
        self.database_message.setText(message)
        self.database_status.show()
        for planner in self.planners.values():
            planner.display((), [], message)
        self._run_database(self.database.initialize)

    def _run_database(
        self, operation: Callable[[], Snapshot], message: str = ""
    ) -> None:
        if self.database_busy:
            return
        self.database_busy = True
        self.pending_message = message
        self.database_retry.hide()
        self._sync_data_controls()
        QThreadPool.globalInstance().start(DatabaseJob(operation, self.database_result))

    def _database_finished(self, snapshot: Snapshot | None, error: str) -> None:
        self.database_busy = False
        editor, self.pending_editor = self.pending_editor, None
        self.database_status.setVisible(bool(error))
        if error:
            self.database_message.setText(error)
            if self.snapshot is None:
                self.database_retry.show()
                for planner in self.planners.values():
                    planner.display((), [], "Lokale Daten sind nicht verfügbar.")
            if editor is not None:
                editor.set_saving(False)
                editor.error.setText(error)
                editor.error.show()
        elif snapshot is not None:
            if self.snapshot is not None and snapshot.demo != self.snapshot.demo:
                self.messages.clear()
                self.notifications.setAccessibleDescription("Keine Benachrichtigungen")
                self.toast_timer.stop()
                self.toast.hide()
            self.snapshot = snapshot
            self._render_data()
            if editor is not None:
                editor.set_saving(False)
                editor.accept()
            if self.pending_message:
                self.show_notice(self.pending_message)
        self.pending_message = ""
        self._sync_data_controls()

    def set_demo(self, enabled: bool) -> None:
        self._run_database(
            lambda: self.database.save_setting(
                ApplicationSetting("demonstration", str(int(enabled)))
            )
        )

    def _sync_data_controls(self) -> None:
        available = self.snapshot is not None and not self.database_busy
        demo = self.snapshot is not None and self.snapshot.demo
        previous = self.preferences.demo.blockSignals(True)
        self.preferences.demo.setChecked(demo)
        self.preferences.demo.blockSignals(previous)
        self.preferences.demo.setEnabled(available)
        self.create.setEnabled(available)
        for planner in self.planners.values():
            planner.set_available(available and not demo)

    def _refresh_time(self) -> None:
        if self.snapshot is not None and not self.snapshot.demo:
            self._render_data()

    def _render_data(self) -> None:
        snapshot = self.snapshot
        if snapshot is None:
            return
        today = self.today or date.today()
        self.overview.set_date(today)
        self.profile.setText("Sven" if snapshot.demo else "Lokal")
        self.profile.setAccessibleName(
            "Profil von Sven" if snapshot.demo else "Lokales Profil"
        )
        self.create.setToolTip(
            "Beispielaufgabe oder Beispielticket erstellen"
            if snapshot.demo
            else "Aufgabe oder Termin erstellen"
        )
        if snapshot.demo:
            if not self.demo_entries:
                self.demo_entries = {
                    name: list(entries) for name, entries in demo_entries(today).items()
                }
            self.overview.display(self.demo_entries, 2, demo=True)
            for name, planner in self.planners.items():
                planner.display(
                    (),
                    self.demo_entries[name],
                    "Demonstrationsmodus · fiktive Einträge",
                )
        else:
            self.demo_entries.clear()
            self._ticket_number = 1043
            tasks = [task_entry(task, today) for task in snapshot.tasks]
            appointments = [
                appointment_entry(appointment) for appointment in snapshot.appointments
            ]
            now = datetime.combine(today, datetime.now().time())
            upcoming = [
                entry
                for appointment, entry in zip(
                    snapshot.appointments, appointments, strict=True
                )
                if appointment.ends_at > now
            ]
            entries = {
                "Aufgaben": [entry for entry in tasks if entry.active],
                "Kalender": upcoming,
                "E-Mails": [
                    Entry(
                        email.subject,
                        f"{email.sender} · {format_date(email.received_at.date(), 'dd.MM.yyyy')}",
                        "Ungelesen" if email.unread else "Gelesen",
                        email.unread,
                    )
                    for email in snapshot.emails
                ],
                "Tickets": [
                    Entry(
                        ticket.title,
                        ticket.number,
                        {
                            "offen": "Offen",
                            "in_bearbeitung": "In Arbeit",
                            "geschlossen": "Geschlossen",
                        }[ticket.status],
                        ticket.status != "geschlossen",
                    )
                    for ticket in snapshot.tickets
                ],
            }
            overdue = sum(
                task.due_on is not None and task.due_on < today and not task.completed
                for task in snapshot.tasks
            )
            self.overview.display(
                entries,
                sum(task.completed for task in snapshot.tasks),
                demo=False,
                overdue=overdue,
            )
            self.planners["Aufgaben"].display(
                snapshot.tasks, tasks, "" if tasks else "Keine Aufgaben vorhanden."
            )
            self.planners["Kalender"].display(
                snapshot.appointments,
                appointments,
                "" if appointments else "Keine Termine vorhanden.",
            )
        self._refresh_search()

    def open_notifications(self) -> None:
        self._open_dialog(NoticesDialog(self, self.colors, self.motion, self.messages))

    def _open_dialog(self, dialog: StyledDialog) -> None:
        self._dialog = dialog
        dialog.finished.connect(dialog.deleteLater)
        dialog.finished.connect(lambda: setattr(self, "_dialog", None))
        dialog.open()

    def _create_demo_entry(self, page: str, title: str) -> None:
        if page == "Tickets":
            detail = f"#DF-{self._ticket_number} · Gerade erstellt"
            self._ticket_number += 1
            noun = "Ticket"
        else:
            detail = "Ohne Fälligkeit"
            noun = "Aufgabe"
        self.demo_entries[page].insert(0, Entry(title, detail, "Offen"))
        self._render_data()
        self.show_notice(f"{noun} erstellt · {title}")

    def _toast_position(self) -> QPoint:
        shell = self.centralWidget()
        return QPoint(
            shell.width() - self.toast.width() - Space.lg,
            shell.height() - self.toast.height() - Space.lg,
        )

    def show_notice(self, message: str, *, retain: bool = True) -> None:
        if retain:
            self.messages.insert(0, message)
            self.notifications.setAccessibleDescription(
                f"{len(self.messages)} Benachrichtigungen"
            )
        self.toast_message.setText(message)
        self.toast.adjustSize()
        target = self._toast_position()
        self.toast.move(
            target + QPoint(self.toast.width() + Space.lg, 0)
            if self.motion.enabled
            else target
        )
        self.toast.show()
        self.toast.raise_()
        self.motion.property(self.toast, "pos", self.toast.pos(), target)
        self.toast_timer.start(4200)

    def set_animations(self, enabled: bool) -> None:
        self.motion.set_enabled(enabled)
        self.settings.setValue("darstellung/animationen", enabled)
        self.animation_action.setChecked(enabled)
        self.preferences.synchronize(self.dark, enabled)

    def set_dark_mode(self, dark: bool) -> None:
        if self.dark == dark:
            return
        self._remove_theme_overlay()
        shell = self.centralWidget()
        previous = shell.grab() if self.motion.enabled and self.isVisible() else None
        self.dark = dark
        self.colors = DARK if dark else LIGHT
        self.settings.setValue("darstellung/dunkel", dark)
        self._apply_colors()
        if previous is not None:
            overlay = QLabel(shell)
            self._theme_overlay = overlay
            overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            overlay.setPixmap(previous)
            overlay.setGeometry(shell.rect())
            effect = QGraphicsOpacityEffect(overlay)
            effect.setOpacity(1.0)
            overlay.setGraphicsEffect(effect)
            overlay.show()
            overlay.raise_()
            self.motion.property(
                effect, "opacity", 1.0, 0.0, done=self._remove_theme_overlay
            )

    def _remove_theme_overlay(self) -> None:
        if self._theme_overlay is not None:
            overlay = self._theme_overlay
            self._theme_overlay = None
            self.motion.cancel(overlay.graphicsEffect(), "opacity")
            overlay.hide()
            overlay.deleteLater()

    def _apply_colors(self) -> None:
        apply_theme(self, self.colors)
        shadow = QColor(self.colors.shadow)
        shadow.setAlpha(Size.shadow_opacity)
        self.toast_shadow.setColor(shadow)
        self.theme_action.setChecked(self.dark)
        self.animation_action.setChecked(self.motion.enabled)
        self.preferences.synchronize(self.dark, self.motion.enabled)
        for button in self.findChildren(ActionButton):
            button.set_colors(self.colors)
        self.search_icon.setIcon(icon("search", self.colors.muted))
        self.profile.setIcon(icon("user", self.colors.accent_text))
        brand = icon("brand", self.colors.accent_text, Space.lg)
        self.logo.setPixmap(brand.pixmap(QSize(Space.lg, Space.lg), 2))
        self.setWindowIcon(brand)

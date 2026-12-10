from datetime import date

from PySide6.QtCore import QPoint, QSettings, QSize, QStringListModel, Qt, QTimer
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
from .demo import Entry
from .icons import icon
from .motion import Motion
from .overview import Overview
from .theme import DARK, LIGHT, Size, Space, apply_theme
from .views import CreateDialog, NoticesDialog, Preferences, placeholder

NAVIGATION = {
    "Übersicht": "home",
    "E-Mails": "mail",
    "Tickets": "ticket",
    "Kalender": "calendar",
    "Aufgaben": "tasks",
    "Kontakte": "user",
    "Kundenverwaltung": "clients",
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
        self, today: date | None = None, settings: QSettings | None = None
    ) -> None:
        super().__init__()
        self.settings = (
            settings if settings is not None else QSettings("DeskFlow", "DeskFlow")
        )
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
        self._dialog: CreateDialog | NoticesDialog | None = None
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
        self.stack = QStackedWidget()
        workspace.addWidget(self.stack, 1)
        shell_layout.addLayout(workspace, 1)
        self.setCentralWidget(shell)

        self.overview = Overview(today or date.today(), self.motion)
        self.overview.navigate.connect(self.open_page)
        self.preferences = Preferences()
        self.preferences.theme_changed.connect(self.set_dark_mode)
        self.preferences.animations_changed.connect(self.set_animations)
        for page in NAVIGATION:
            if page == "Übersicht":
                scroll = OverviewScroll(self.overview)
            else:
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setWidget(
                    self.preferences if page == "Einstellungen" else placeholder(page)
                )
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
                layout.addStretch()
            layout.addWidget(button)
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
        self.create.setToolTip("Aufgabe oder Ticket erstellen")
        self.create.clicked.connect(self.open_creation)
        layout.addWidget(self.create)
        self.notifications = ActionButton(self.motion, "", "bell")
        self.notifications.setAccessibleName("Benachrichtigungen")
        self.notifications.setToolTip("Benachrichtigungen öffnen")
        self.notifications.clicked.connect(self.open_notifications)
        layout.addWidget(self.notifications)

        self.profile = QToolButton()
        self.profile.setText("Sven")
        self.profile.setAccessibleName("Profil von Sven")
        self.profile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.profile.setMinimumHeight(Size.button)
        self.profile.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        profile_menu = QMenu(self.profile)
        profile_menu.addAction("Fiktives Demoprofil").setEnabled(False)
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

    def open_creation(self) -> None:
        dialog = CreateDialog(self, self.colors, self.motion)
        dialog.submitted.connect(self._create_entry)
        self._open_dialog(dialog)

    def open_notifications(self) -> None:
        self._open_dialog(NoticesDialog(self, self.colors, self.motion, self.messages))

    def _open_dialog(self, dialog: CreateDialog | NoticesDialog) -> None:
        self._dialog = dialog
        dialog.finished.connect(dialog.deleteLater)
        dialog.finished.connect(lambda: setattr(self, "_dialog", None))
        dialog.open()

    def _create_entry(self, page: str, title: str) -> None:
        if page == "Tickets":
            detail = f"#DF-{self._ticket_number} · Gerade erstellt"
            self._ticket_number += 1
            noun = "Ticket"
        else:
            detail = "Ohne Fälligkeit"
            noun = "Aufgabe"
        self.overview.add_entry(page, Entry(title, detail, "Offen"))
        self._refresh_search()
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

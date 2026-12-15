"""Gemeinsame Navigation mit überlagerter Ausklappbewegung."""

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QSettings, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .brand import logo
from .components import ActionButton, SidebarFrame, label
from .motion import HOVER_DELAY, Motion
from .theme import Size, Space

MODES = ("Automatisch", "Kompakt", "Angeheftet")
KEY = "darstellung/navigation"


def mode(settings: QSettings) -> str:
    if settings.contains(KEY):
        value = settings.value(KEY)
        return value if value in MODES else MODES[0]
    legacy = "darstellung/kompakte_seitenleiste"
    if settings.contains(legacy):
        return MODES[1] if settings.value(legacy, type=bool) else MODES[2]
    return MODES[0]


def selector() -> QComboBox:
    box = QComboBox()
    box.setAccessibleName("Navigationsmodus")
    box.addItems(MODES)
    return box


class Navigation(SidebarFrame):
    changed = Signal()

    def __init__(
        self, parent: QWidget, settings: QSettings, motion: Motion, toggle: ActionButton
    ) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.settings = settings
        self.motion = motion
        self.toggle = toggle
        self.mode = mode(settings)
        self.compact = self.mode != "Angeheftet"
        self.space = QWidget(parent)
        self.buttons = {}
        self.group = QButtonGroup(self)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.apply_hover)
        self.inside = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Space.xs, Space.sm, Space.xs, Space.md)
        layout.setSpacing(Space.xxs)
        branding = QHBoxLayout()
        branding.setSpacing(Space.xs)
        self.logo = logo()
        branding.addWidget(self.logo)
        self.wordmark = label("DeskFlow", "brand")
        self.wordmark.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.opacity = QGraphicsOpacityEffect(self.wordmark)
        self.wordmark.setGraphicsEffect(self.opacity)
        branding.addWidget(self.wordmark, 1)
        layout.addLayout(branding)
        layout.addSpacing(Space.sm)
        self.scroll = QScrollArea()
        self.scroll.setObjectName("navigation")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        entries = QWidget()
        entries.setObjectName("navigationEntries")
        self.scroll.viewport().setObjectName("navigationViewport")
        self.items = QVBoxLayout(entries)
        self.items.setContentsMargins(0, 0, 0, 0)
        self.items.setSpacing(Space.xxs)
        self.items.addStretch()
        self.scroll.setWidget(entries)
        layout.addWidget(self.scroll, 1)
        self.panelWidth = Size.sidebar_compact if self.compact else Size.sidebar
        self.space.setFixedWidth(self.width())
        self.toggle.clicked.connect(self.pin)
        self.update_toggle()
        self.opacity.setOpacity(float(not self.compact))
        parent.installEventFilter(self)
        self.setFixedHeight(parent.height())
        self.setAccessibleName("Seitennavigation")

    def add(
        self, title: str, symbol: str, action: Callable, active: bool = True
    ) -> ActionButton:
        b = ActionButton(self.motion, "", symbol)
        b.setProperty("nav", True)
        b.setToolTip(title)
        b.setAccessibleName(title)
        b.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        b.nav_opacity = self.opacity.opacity()
        if active:
            b.setCheckable(True)
            self.group.addButton(b)
        b.clicked.connect(lambda: action())
        self.buttons[title] = b
        if title == "Einstellungen":
            self.layout().addWidget(b)
        else:
            self.items.insertWidget(self.items.count() - 1, b)
        return b

    def clear(self) -> None:
        for b in self.buttons.values():
            self.group.removeButton(b)
            b.hide()
            b.deleteLater()
        self.buttons.clear()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Resize and obj is self.parentWidget():
            self.setFixedHeight(obj.height())
        return False

    def event(self, event: QEvent) -> bool:
        if event.type() in (QEvent.Type.Enter, QEvent.Type.Leave) and hasattr(
            self, "delay"
        ):
            self.inside = event.type() == QEvent.Type.Enter
            if self.mode == "Automatisch":
                self.delay.start(HOVER_DELAY)
        return super().event(event)

    def apply_hover(self) -> None:
        if self.mode != "Automatisch":
            return
        if QApplication.activePopupWidget() is not None:
            self.delay.start(HOVER_DELAY)
            return
        self.expand(self.inside)

    def update_toggle(self) -> None:
        text = (
            "Navigation lösen" if self.mode == "Angeheftet" else "Navigation anheften"
        )
        self.toggle.setAccessibleName(text)
        self.toggle.setToolTip(text)

    def pin(self) -> None:
        self.select("Kompakt" if self.mode == "Angeheftet" else "Angeheftet")

    def select(self, name: str) -> None:
        if name not in MODES:
            return
        self.delay.stop()
        self.mode = name
        self.settings.setValue(KEY, name)
        self.changed.emit()
        self.update_toggle()
        self.space.setFixedWidth(
            Size.sidebar if name == "Angeheftet" else Size.sidebar_compact
        )
        self.expand(name == "Angeheftet" or (name == "Automatisch" and self.inside))

    def expand(self, expanded: bool) -> None:
        self.compact = not expanded
        self.raise_()
        self.motion.property(
            self,
            "panelWidth",
            self.width(),
            Size.sidebar if expanded else Size.sidebar_compact,
        )
        self.motion.value(
            self, "labels", self.opacity.opacity(), float(expanded), self.fade
        )

    def fade(self, opacity: float) -> None:
        self.opacity.setOpacity(opacity)
        for b in self.buttons.values():
            b.nav_opacity = opacity
            b.update()

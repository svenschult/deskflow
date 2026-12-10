from PySide6.QtCore import Property, QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QEnterEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .icons import icon
from .motion import FAST, SLOW, Motion
from .theme import LIGHT, Colors, Size, Space


def label(text: str, role: str, *, wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(role)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    return widget


def card(role: str = "card", padding: int = Space.md) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName(role)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(Space.sm)
    return frame, layout


def content_layout(widget: QWidget) -> QVBoxLayout:
    layout = QVBoxLayout(widget)
    margin = Space.lg
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(Space.md)
    return layout


class ActionButton(QPushButton):
    def __init__(
        self,
        motion: Motion,
        text: str,
        symbol: str | None = None,
        role: str = "",
    ) -> None:
        super().__init__(text)
        self.motion = motion
        self.symbol = symbol
        self.colors = LIGHT
        self.hover = 0.0
        self.setObjectName(role)
        self.setProperty("animated", True)
        self.setIconSize(QSize(Size.icon, Size.icon))
        self.setMinimumHeight(Size.button)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggled.connect(self._update_icon)

    def set_colors(self, colors: Colors) -> None:
        self.colors = colors
        self._update_icon()
        self.update()

    def _update_icon(self) -> None:
        if self.symbol:
            color = self.colors.text
            if self.objectName() == "primary":
                color = self.colors.on_primary
            elif self.isChecked() or self.objectName() == "link":
                color = self.colors.accent_text
            self.setIcon(icon(self.symbol, color))

    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        self._hover_to(1.0)

    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        self._hover_to(0.0)

    def _hover_to(self, end: float) -> None:
        self.motion.value(self, "hover", self.hover, end, self._set_hover, FAST)

    def _set_hover(self, value: float) -> None:
        self.hover = value
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        colors = self.colors
        radius = Size.control_radius
        base = colors.surface
        target = colors.tint
        amount = self.hover
        if not self.isEnabled():
            base, target = colors.background, colors.background
        elif self.objectName() == "primary":
            base, target, amount = colors.primary, colors.text, self.hover * 0.14
        elif self.objectName() == "metric":
            radius = Size.card_radius
        elif self.isChecked():
            base = colors.tint
        first, second = QColor(base), QColor(target)
        fill = QColor.fromRgbF(
            first.redF() + (second.redF() - first.redF()) * amount,
            first.greenF() + (second.greenF() - first.greenF()) * amount,
            first.blueF() + (second.blueF() - first.blueF()) * amount,
        )
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
        super().paintEvent(event)


class MetricCard(ActionButton):
    def __init__(self, motion: Motion, title: str, symbol: str, number: int) -> None:
        super().__init__(motion, "", role="metric")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setAccessibleName(title)
        self.tiles = QLabel()
        self.tiles.setObjectName("badge")
        self.tiles.setProperty("tone", "accent")
        self.tiles.setFixedSize(Size.button - Space.xxs, Size.button - Space.xxs)
        self.tiles.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setProperty("metricSymbol", symbol)
        self.value = label(str(number), "value")
        self.setAccessibleDescription(str(number))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(Space.md, Space.sm, Space.md, Space.sm)
        layout.setSpacing(Space.xxs)
        layout.addWidget(self.tiles, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.value)
        layout.addWidget(label(title, "muted", wrap=True))
        for child in self.findChildren(QLabel):
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_number(self, number: int) -> None:
        self.value.setText(str(number))
        self.setAccessibleDescription(str(number))

    def set_colors(self, colors: Colors) -> None:
        super().set_colors(colors)
        glyph = icon(self.property("metricSymbol"), colors.accent_text)
        self.tiles.setPixmap(glyph.pixmap(QSize(Size.icon, Size.icon), 2))


class ResponsiveGrid(QGridLayout):
    def __init__(self, spacing: int = Space.md) -> None:
        super().__init__()
        self.setSpacing(spacing)
        self.widgets: list[QWidget] = []
        self.columns = 0

    def arrange(self, columns: int) -> None:
        if columns == self.columns:
            return
        for column in range(self.columns):
            self.setColumnStretch(column, 0)
        self.columns = columns
        for index, widget in enumerate(self.widgets):
            self.removeWidget(widget)
            self.addWidget(widget, *divmod(index, columns))
        for column in range(columns):
            self.setColumnStretch(column, 1)


class SidebarFrame(QFrame):
    def _get_width(self) -> int:
        return self.width()

    def _set_width(self, width: int) -> None:
        self.setFixedWidth(width)

    panelWidth = Property(int, _get_width, _set_width)


class Progress(QProgressBar):
    def __init__(self, motion: Motion) -> None:
        super().__init__()
        self.motion = motion
        self.setTextVisible(False)
        self.setFixedHeight(Space.xs)
        self.setValue(0)

    def update_value(self, value: int) -> None:
        self.motion.property(self, "value", max(0, self.value()), value, SLOW)


class LoadingBar(Progress):
    def __init__(self, motion: Motion) -> None:
        super().__init__(motion)
        self.setAccessibleName("Wird geladen")
        self.loading = False
        motion.enabled_changed.connect(self._sync)

    def set_loading(self, loading: bool) -> None:
        self.loading = loading
        self._sync()

    def _sync(self) -> None:
        self.setVisible(self.loading)
        if self.loading and self.motion.enabled:
            self.setRange(0, 0)
        else:
            self.setRange(0, 1)
            self.setValue(1)

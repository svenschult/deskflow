from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .components import ActionButton, LoadingBar, card, content_layout, label
from .motion import Motion
from .navigation import selector
from .theme import Colors, Space, apply_theme


def placeholder(name: str) -> QWidget:
    widget = QWidget()
    layout = content_layout(widget)
    layout.addWidget(label(name, "heading", wrap=True))
    frame, contents = card()
    contents.addWidget(label("In Planung", "section"))
    contents.addWidget(
        label(
            "Dieser Bereich wird in einer späteren Version ergänzt.", "muted", wrap=True
        )
    )
    layout.addWidget(frame)
    layout.addStretch()
    return widget


class Preferences(QWidget):
    theme_changed = Signal(bool)
    animations_changed = Signal(bool)
    demo_changed = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        layout = content_layout(self)
        layout.addWidget(label("Einstellungen", "heading"))
        frame, contents = card()
        contents.addWidget(label("Darstellung", "section"))
        self.dark = QCheckBox("Dunkler Darstellungsmodus")
        self.animations = QCheckBox("Animationen aktivieren")
        self.dark.toggled.connect(self.theme_changed.emit)
        self.animations.toggled.connect(self.animations_changed.emit)
        contents.addWidget(self.dark)
        contents.addWidget(self.animations)
        contents.addWidget(label("Navigation", "entry"))
        self.navigation = selector()
        contents.addWidget(self.navigation)
        layout.addWidget(frame)
        frame, contents = card()
        contents.addWidget(label("Demonstration", "section"))
        self.demo = QCheckBox("Demonstrationsmodus aktivieren")
        self.demo.setEnabled(False)
        self.demo.toggled.connect(self.demo_changed.emit)
        contents.addWidget(self.demo)
        contents.addWidget(
            label(
                "Zeigt fiktive Daten und blendet lokale Einträge aus.",
                "muted",
                wrap=True,
            )
        )
        layout.addWidget(frame)
        frame, contents = card()
        contents.addWidget(label("Verbindungen", "section"))
        self.connection = QPushButton("Einzelplatzbetrieb und Server einrichten")
        contents.addWidget(self.connection)
        contents.addWidget(label("Google · Nicht verbunden", "muted"))
        contents.addWidget(
            label(
                "Profil und Passwort sind im Mehrbenutzerbetrieb verfügbar. Benachrichtigungen und Datenschutz sind in Planung.",
                "muted",
                wrap=True,
            )
        )
        layout.addWidget(frame)
        layout.addStretch()

    def synchronize(self, dark: bool, animations: bool) -> None:
        for control, value in ((self.dark, dark), (self.animations, animations)):
            blocked = control.blockSignals(True)
            control.setChecked(value)
            control.blockSignals(blocked)


class StyledDialog(QDialog):
    def __init__(
        self, title: str, parent: QWidget, colors: Colors, motion: Motion
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.motion = motion
        self.colors = colors
        self.body = QWidget()
        self.contents = content_layout(self.body)
        self.contents.addWidget(label(title, "section"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.body)
        apply_theme(self, colors)

    def open(self) -> None:
        super().open()
        self.motion.fade_in(self.body)


class CreateDialog(StyledDialog):
    submitted = Signal(str, str)

    def __init__(self, parent: QWidget, colors: Colors, motion: Motion) -> None:
        super().__init__("Schnellerstellung", parent, colors, motion)
        self.setMinimumWidth(Space.xl * 12)
        form = QFormLayout()
        form.setSpacing(Space.sm)
        self.kind = QComboBox()
        self.kind.addItem("Aufgabe", "Aufgaben")
        self.kind.addItem("Ticket", "Tickets")
        self.title = QLineEdit()
        self.title.setMaxLength(100)
        self.title.setPlaceholderText("Fiktiver Beispieltitel")
        form.addRow("&Typ", self.kind)
        form.addRow("T&itel", self.title)
        self.contents.addLayout(form)
        self.contents.addWidget(
            label("Einträge gelten für diese Sitzung.", "muted", wrap=True)
        )
        self.loading = LoadingBar(motion)
        self.contents.addWidget(self.loading)
        self.loading.set_loading(False)
        self.creation_timer = QTimer(self)
        self.creation_timer.setSingleShot(True)
        self.creation_timer.timeout.connect(self._complete)
        self.finished.connect(self.creation_timer.stop)
        controls = QHBoxLayout()
        controls.addStretch()
        cancel = ActionButton(motion, "Abbrechen")
        cancel.clicked.connect(self.reject)
        self.submit = ActionButton(motion, "Erstellen", "plus", "primary")
        self.submit.setEnabled(False)
        self.submit.setDefault(True)
        self.submit.clicked.connect(self._submit)
        self.title.textChanged.connect(
            lambda text: self.submit.setEnabled(bool(text.strip()))
        )
        for button in (cancel, self.submit):
            button.set_colors(colors)
            controls.addWidget(button)
        self.contents.addLayout(controls)
        self.title.setFocus()

    def _submit(self) -> None:
        if self.title.text().strip():
            self.submit.setEnabled(False)
            self.loading.set_loading(True)
            self.creation_timer.start(0)

    def _complete(self) -> None:
        self.submitted.emit(self.kind.currentData(), self.title.text().strip())
        self.accept()


class NoticesDialog(StyledDialog):
    def __init__(
        self, parent: QWidget, colors: Colors, motion: Motion, messages: list[str]
    ) -> None:
        super().__init__("Benachrichtigungen", parent, colors, motion)
        self.setMinimumWidth(Space.xl * 12)
        if messages:
            notices = QListWidget()
            notices.setAccessibleName("Benachrichtigungen")
            notices.addItems(messages)
            self.contents.addWidget(notices)
        else:
            self.contents.addWidget(label("Keine neuen Benachrichtigungen.", "muted"))
        close = ActionButton(motion, "Schließen")
        close.set_colors(colors)
        close.clicked.connect(self.accept)
        self.contents.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)

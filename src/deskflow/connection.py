from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLineEdit, QWidget

from .client import Client, ClientError, address
from .components import ActionButton, card, content_layout, label
from .motion import Motion
from .theme import Colors, Size, apply_theme


class Dispatcher(QObject):
    done = Signal(object, object)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self.busy = False
        self.done.connect(self.finish, Qt.ConnectionType.QueuedConnection)

    def start(self, work: Callable, callback: Callable) -> None:
        if self.busy:
            return
        self.busy = True
        self.callback = callback

        def run() -> None:
            try:
                self.done.emit(work(), None)
            except ClientError as exc:
                self.done.emit({}, exc)
            except Exception:  # noqa: BLE001 - Fremdfehler ohne vertrauliche Details an Qt melden.
                self.done.emit(
                    {},
                    ClientError(
                        "Serverantwort oder Windows-Anmeldeinformationsspeicher prüfen."
                    ),
                )

        QThreadPool.globalInstance().start(QRunnable.create(run))

    def finish(self, data: dict, error: ClientError | None) -> None:
        self.busy = False
        callback = self.callback
        self.callback = None
        callback(data, error)


def button(
    parent: QWidget,
    title: str,
    action: Callable,
    symbol: str | None = None,
    primary: bool = False,
) -> ActionButton:
    b = ActionButton(parent.motion, title, symbol, "primary" if primary else "")
    b.set_colors(parent.colors)
    b.clicked.connect(lambda: action())
    b.setAccessibleName(title)
    return b


class ConnectionDialog(QDialog):
    def __init__(
        self, parent: QWidget, remote: bool, server: str, colors: Colors
    ) -> None:
        super().__init__(parent)
        self.colors = colors
        self.motion = Motion(self, parent.motion.enabled)
        self.worker = Dispatcher(self)
        self.setWindowTitle("DeskFlow | Betriebsart")
        self.setMinimumWidth(Size.search_width)
        layout = content_layout(self)
        layout.addWidget(label("Betriebsart", "heading"))
        self.mode = QComboBox()
        self.mode.addItems(["Einzelplatzbetrieb", "Mehrbenutzerbetrieb"])
        self.mode.setAccessibleName("Betriebsart")
        self.mode.setCurrentIndex(int(remote))
        layout.addWidget(self.mode)
        self.local = label(
            "Aufgaben und Termine bleiben auf diesem Gerät. Es werden keine Daten übertragen.",
            "muted",
            wrap=True,
        )
        layout.addWidget(self.local)
        self.panel, form = card()
        form.addWidget(label("Serververbindung", "section"))
        self.url = QLineEdit(server)
        self.url.setAccessibleName("Serveradresse")
        form.addWidget(self.url)
        form.addWidget(
            label(
                "HTTPS verwenden. HTTP ist nur auf diesem Gerät zulässig.",
                "muted",
                wrap=True,
            )
        )
        self.test = button(self, "Verbindung testen", self.check, "search")
        form.addWidget(self.test)
        layout.addWidget(self.panel)
        self.status = label("", "muted", wrap=True)
        layout.addWidget(self.status)
        actions = QHBoxLayout()
        actions.addWidget(button(self, "Abbrechen", self.reject))
        self.save = button(self, "Übernehmen", self.accept, None, True)
        actions.addWidget(self.save)
        layout.addLayout(actions)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.url.textChanged.connect(self.status.clear)
        self.refresh()
        apply_theme(self, colors)

    def refresh(self) -> None:
        self.local.setVisible(not self.mode.currentIndex())
        self.panel.setVisible(bool(self.mode.currentIndex()))
        self.status.clear()
        self.adjustSize()

    def check(self) -> None:
        try:
            client = Client(self.url.text())
        except ClientError as e:
            self.status.setText(str(e))
            return
        self.status.setText("Verbindung wird geprüft …")
        self.panel.setEnabled(False)
        self.mode.setEnabled(False)
        self.save.setEnabled(False)
        self.worker.start(lambda: client.request("GET", "status"), self.checked)

    def checked(self, data: dict, error: ClientError | None) -> None:
        self.status.setText(str(error) if error else "Server erreichbar.")
        self.panel.setEnabled(True)
        self.mode.setEnabled(True)
        self.save.setEnabled(True)

    def accept(self) -> None:
        if self.mode.currentIndex():
            try:
                self.url.setText(address(self.url.text()))
            except ClientError as exc:
                self.status.setText(str(exc))
                return
        super().accept()

    def reject(self) -> None:
        if not self.worker.busy:
            super().reject()

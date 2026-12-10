import sys
from importlib.metadata import version

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QApplication

from .window import MainWindow


def main() -> int:
    QLocale.setDefault(QLocale("de_DE"))
    app = QApplication(sys.argv)
    app.setApplicationName("DeskFlow")
    app.setApplicationVersion(version("deskflow"))
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()

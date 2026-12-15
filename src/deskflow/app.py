import sys
from importlib.metadata import version

from PySide6.QtCore import QLibraryInfo, QLocale, QThreadPool, QTranslator
from PySide6.QtWidgets import QApplication

from .window import MainWindow


def main() -> int:
    QLocale.setDefault(QLocale("de_DE"))
    app = QApplication(sys.argv)
    app.setApplicationName("DeskFlow")
    app.setApplicationVersion(version("deskflow"))
    app.setStyle("Fusion")
    translator = QTranslator(app)
    if translator.load(
        QLocale(),
        "qtbase",
        "_",
        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
    ):
        app.installTranslator(translator)
    window = MainWindow()
    window.show()
    result = app.exec()
    QThreadPool.globalInstance().waitForDone()
    return result

import sys
from importlib.metadata import version

from PySide6.QtCore import QLibraryInfo, QLocale, QSettings, QThreadPool, QTranslator
from PySide6.QtWidgets import QApplication

from .brand import app_icon
from .window import MainWindow


def main(settings: QSettings | None = None) -> int:
    QLocale.setDefault(QLocale("de_DE"))
    app = QApplication(sys.argv)
    app.setApplicationName("DeskFlow")
    app.setWindowIcon(app_icon())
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
    if settings is None:
        settings = QSettings(
            QSettings.defaultFormat(), QSettings.Scope.UserScope, "DeskFlow", "DeskFlow"
        )
    while True:
        if settings.value("server/aktiv", False, type=bool):
            from .remote import RemoteWindow

            window = RemoteWindow(settings)
        else:
            window = MainWindow(settings=settings)
        window.show()
        result = app.exec()
        QThreadPool.globalInstance().waitForDone()
        if not window.switch:
            break
        settings.sync()
        window.deleteLater()
    return result

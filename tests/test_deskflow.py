import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import asdict, replace
from datetime import date, datetime
from pathlib import Path
from time import monotonic

import pytest
from PySide6.QtCore import QDateTime, QEvent, QPointF, QSettings, Qt, QThreadPool
from PySide6.QtGui import QEnterEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from deskflow.components import LoadingBar
from deskflow.database import Database
from deskflow.models import ApplicationSetting, Appointment, Task
from deskflow.motion import SLOW
from deskflow.theme import DARK, LIGHT, Size
from deskflow.window import NAVIGATION, MainWindow


def wait_for(predicate: Callable[[], bool], timeout_ms: int) -> bool:
    deadline = monotonic() + timeout_ms / 1000
    while not predicate() and monotonic() < deadline:
        QTest.qWait(10)
    return predicate()


def test_mode_switch_without_data_transfer(tmp_path: Path) -> None:
    script = """
import sys
from pathlib import Path
from PySide6.QtCore import QSettings,QTimer
from deskflow.app import main
from deskflow.window import MainWindow
from deskflow.remote import RemoteWindow
from deskflow.database import Database
from deskflow.connection import ConnectionDialog
root=Path(sys.argv[1])
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,str(root))
init=MainWindow.__init__
def local(self,settings):
    init(self,settings=settings,database=Database(root/'test.sqlite3'))
MainWindow.__init__=local
seen=[]
def accept(self):
    self.mode.setCurrentIndex(0 if self.mode.currentIndex() else 1)
    self.accept()
    return self.result()
ConnectionDialog.exec=accept
show=MainWindow.show
def start_local(self):
    show(self)
    seen.append("lokal")
    QTimer.singleShot(100,self.configure_server if len(seen)==1 else self.close)
MainWindow.show=start_local
def start_remote(self):
    show(self)
    seen.append("server")
    assert not self.user and not hasattr(self,"database")
    QTimer.singleShot(100,self.configure)
RemoteWindow.show=start_remote
main(QSettings(str(root/'settings.ini'),QSettings.IniFormat))
assert seen==["lokal","server","lokal"],seen
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def check_start(
    tmp_path: Path, tasks: list[Task], appointments: list[Appointment]
) -> None:
    script = """
import json
import tomllib
from dataclasses import asdict
from runpy import run_module
from pathlib import Path
import sys

from PySide6.QtCore import QSettings, QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication

import deskflow

profile = Path(sys.argv[1])
root = Path(sys.argv[2])
assert Path(deskflow.__file__).resolve() == root / "src" / "deskflow" / "__init__.py"
version = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]["version"]
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
for scope in (QSettings.Scope.UserScope, QSettings.Scope.SystemScope):
    QSettings.setPath(QSettings.Format.IniFormat, scope, str(profile / scope.name))

from deskflow import window as desktop

class TestPaths:
    StandardLocation = QStandardPaths.StandardLocation

    @staticmethod
    def writableLocation(location):
        assert location == QStandardPaths.StandardLocation.AppLocalDataLocation
        return str(profile)

desktop.QStandardPaths = TestPaths
original_show = desktop.MainWindow.show

def show(window):
    assert window.database.path == profile / "deskflow.sqlite3"
    assert Path(window.settings.fileName()).is_relative_to(profile / "UserScope")
    assert QApplication.applicationVersion() == version
    assert not QApplication.windowIcon().pixmap(32, 32).isNull()
    original_show(window)
    assert window.isVisible()
    def wait_for_database():
        if window.database_busy:
            QTimer.singleShot(10, wait_for_database)
        else:
            assert window.snapshot is not None
            print(json.dumps([asdict(row) for row in window.snapshot.tasks], default=str))
            print(json.dumps([asdict(row) for row in window.snapshot.appointments], default=str))
            QApplication.instance().quit()
    QTimer.singleShot(0, wait_for_database)

desktop.MainWindow.show = show
run_module("deskflow", run_name="__main__")
"""

    expected = [
        json.dumps([asdict(row) for row in rows], default=str)
        for rows in (tasks, appointments)
    ]
    root = Path(__file__).resolve().parents[1]
    cwd = tmp_path / "Fremdes Arbeitsverzeichnis"
    cwd.mkdir(exist_ok=True)
    result = subprocess.run(
        [sys.executable, "-B", "-P", "-c", script, str(tmp_path), str(root)],
        cwd=cwd,
        check=False,
        env={
            **os.environ,
            "PYTHONPATH": str(root / "src"),
            "QT_QPA_PLATFORM": "offscreen",
        },
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == expected
    assert not (cwd / "deskflow.sqlite3").exists()


def test_application_starts(tmp_path: Path) -> None:
    check_start(tmp_path, [], [])
    path = tmp_path / "deskflow.sqlite3"
    assert path.is_file()
    task = Task(title="Prüfung nach Neustart")
    Database(path).save_task(task)
    check_start(tmp_path, [replace(task, id=1)], [])


@pytest.fixture(scope="module")
def application() -> QApplication:
    return QApplication.instance() or QApplication(
        ["deskflow-test", "-platform", "offscreen"]
    )


@pytest.fixture
def settings(tmp_path: Path) -> QSettings:
    return QSettings(str(tmp_path / "deskflow.ini"), QSettings.Format.IniFormat)


@pytest.fixture
def database(tmp_path: Path) -> Database:
    return Database(tmp_path / "deskflow.sqlite3")


@pytest.fixture
def window(
    application: QApplication, settings: QSettings, database: Database
) -> Iterator[MainWindow]:
    settings.setValue("darstellung/kompakte_seitenleiste", False)
    database.initialize()
    database.save_setting(ApplicationSetting("demonstration", "1"))
    widget = MainWindow(date(2026, 12, 11), settings, database=database)
    widget.show()
    application.processEvents()
    assert wait_for(lambda: not widget.database_busy, 3000)
    yield widget
    widget.close()


def test_overview_displays_german_date_and_metrics(window: MainWindow) -> None:
    content = window.stack.currentWidget()
    labels = [label.text() for label in content.findChildren(QLabel)]
    assert "Hallo, Sven!" in labels
    assert window.profile.text() == "Sven"
    assert window.profile.accessibleName() == "Profil von Sven"
    assert "Freitag, 11. Dezember 2026" in labels
    assert "Wochenplanung" in labels
    assert "Antwortvorlage überarbeiten" in labels
    assert "Rückfrage zum Projektstart" in labels
    assert "Export bleibt beim Laden stehen" in labels
    assert [label.text() for label in content.findChildren(QLabel, "value")] == [
        "2",
        "3",
        "3",
        "3",
    ]


def test_navigation_surface(window: MainWindow) -> None:
    window.set_animations(False)
    for dark in (True, False):
        window.set_dark_mode(dark)
        for compact in (True, False):
            if window.compact != compact:
                window.toggle_sidebar()
            for height in (Size.default_height, Size.min_height):
                window.resize(Size.default_width, height)
                QTest.qWait(30)
                scroll = window.navigation_scroll
                assert (scroll.verticalScrollBar().maximum() > 0) == (
                    height == Size.min_height
                )
                for child in (scroll.widget(), scroll.viewport()):
                    image = child.grab().toImage()
                    assert (
                        image.pixelColor(1, 1).name().lower()
                        == window.colors.surface.lower()
                    )
                if height == Size.default_height:
                    image = scroll.viewport().grab().toImage()
                    assert (
                        image.pixelColor(image.width() // 2, image.height() - 5)
                        .name()
                        .lower()
                        == window.colors.surface.lower()
                    )


def test_demo_shutdown(
    application: QApplication, settings: QSettings, tmp_path: Path
) -> None:
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=tmp_path) as directory:
        db = Database(Path(directory) / "demo.sqlite3")
        db.initialize()
        db.save_setting(ApplicationSetting("demonstration", "1"))
        widget = MainWindow(settings=settings, database=db)
        try:
            widget.show()
            assert wait_for(
                lambda: widget.snapshot is not None and not widget.database_busy, 5000
            )
            assert widget.snapshot.demo
        finally:
            widget.close()
            assert QThreadPool.globalInstance().waitForDone(5000)
            application.processEvents()
    assert not Path(directory).exists()


def test_automatic_overlay_and_logo(
    application: QApplication, settings: QSettings, database: Database
) -> None:
    from PySide6.QtGui import QImageReader

    from deskflow.brand import RESOURCES, app_icon
    from deskflow.motion import HOVER_DELAY
    from deskflow.navigation import mode

    widget = MainWindow(settings=settings, database=database)
    widget.show()
    try:
        assert wait_for(lambda: not widget.database_busy, 5000)
        nav = widget.sidebar
        # Die tatsächliche Mausposition beim Fensterstart ist nicht vorhersehbar.
        application.sendEvent(nav, QEvent(QEvent.Type.Leave))
        QTest.qWait(HOVER_DELAY + SLOW + 80)
        assert mode(settings) == "Automatisch" and nav.compact
        assert not nav.logo.pixmap().isNull() and nav.logo.isVisible()
        assert not app_icon().pixmap(64).isNull()
        assert QImageReader(str(RESOURCES / "deskflow.ico")).imageCount() == 8
        initial = widget.stack.geometry()
        position = QPointF()
        for _ in range(3):
            application.sendEvent(nav, QEnterEvent(position, position, position))
            application.sendEvent(nav, QEvent(QEvent.Type.Leave))
        application.sendEvent(nav, QEnterEvent(position, position, position))
        QTest.qWait(HOVER_DELAY + SLOW + 80)
        assert nav.width() == Size.sidebar and nav.opacity.opacity() == 1.0
        assert widget.stack.geometry() == initial
        application.sendEvent(widget.nav_buttons["Tickets"], QEvent(QEvent.Type.Leave))
        assert not nav.delay.isActive()
        application.sendEvent(nav, QEvent(QEvent.Type.Leave))
        QTest.qWait(HOVER_DELAY + 60)
        widget.set_animations(False)
        assert nav.width() == Size.sidebar_compact and nav.opacity.opacity() == 0.0
        nav.pin()
        assert mode(settings) == "Angeheftet"
        assert widget.preferences.navigation.currentText() == nav.mode
        assert all(a.text() != "Einstellungen" for a in widget.profile.menu().actions())
        nav.pin()
        assert mode(settings) == "Kompakt"
        assert all(b.toolTip() == n for n, b in nav.buttons.items())
        assert not widget.motion._running
    finally:
        widget.close()


def test_navigation_and_placeholders(window: MainWindow) -> None:
    assert len(window.nav_buttons) == 16
    for name in NAVIGATION:
        button = window.nav_buttons[name]
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        assert window.stack.currentWidget() is window.pages[name]
        assert button.isChecked()
        if name not in ("Übersicht", "Einstellungen", "Aufgaben", "Kalender"):
            assert window.pages[name].findChild(QLabel, "heading").text() == name
            assert (
                window.pages[name].findChild(QLabel, "section").text() == "In Planung"
            )


def test_company_navigation_in_small_window(window: MainWindow) -> None:
    window.resize(Size.min_width, Size.min_height)
    QTest.qWait(30)
    scroll = window.navigation_scroll
    assert scroll.verticalScrollBar().maximum() > 0
    for name in (
        "Mitarbeiter",
        "Teams",
        "Zeiterfassung",
        "Messenger",
        "Projekte",
        "Dokumente",
    ):
        button = window.nav_buttons[name]
        assert button.accessibleName() == name
        assert window.search_results[name] == name
        window.open_page(name)
        assert button.visibleRegion().contains(button.rect().center())
        assert window.pages[name].findChild(QLabel, "section").text() == "In Planung"
    assert window.nav_buttons["Einstellungen"].isVisible()


def test_search_and_quick_link(window: MainWindow) -> None:
    overview = window.pages["Übersicht"]
    button = next(
        item for item in overview.findChildren(QPushButton) if item.text() == "Aufgaben"
    )
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    assert window.stack.currentWidget() is window.pages["Aufgaben"]
    window.search.setText("wisse")
    QTest.keyClick(window.search, Qt.Key.Key_Return)
    assert window.stack.currentWidget() is window.pages["Wissensdatenbank"]


def test_theme_can_be_toggled(window: MainWindow) -> None:
    light = window.palette().window().color()
    window.theme_action.trigger()
    assert window.dark
    assert window.colors == DARK
    assert window.palette().window().color() != light
    window.theme_action.trigger()
    assert not window.dark
    assert window.colors == LIGHT
    assert window.palette().window().color() == light


def test_overview_remains_accessible_at_minimum_size(
    window: MainWindow, application: QApplication
) -> None:
    window.resize(window.minimumSize())
    application.processEvents()
    overview = window.pages["Übersicht"]
    scrollbar = overview.verticalScrollBar()
    assert scrollbar.maximum() > 0
    scrollbar.setValue(scrollbar.maximum())
    assert scrollbar.value() == scrollbar.maximum()
    assert window.overview.metric_grid.columns == 2
    assert window.overview.section_grid.columns == 1


def test_keyboard_shortcut_searches_demo_entries_and_metrics_navigate(
    window: MainWindow, application: QApplication
) -> None:
    window.activateWindow()
    application.processEvents()
    QTest.keyClick(window, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    assert window.search.hasFocus()
    window.search.setText("Wochenplanung")
    QTest.keyClick(window.search, Qt.Key.Key_Return)
    assert window.stack.currentWidget() is window.pages["Kalender"]
    window.open_page("Übersicht")
    metric = window.overview.metrics["E-Mails"]
    metric.setFocus()
    QTest.keyClick(metric, Qt.Key.Key_Space)
    assert window.stack.currentWidget() is window.pages["E-Mails"]


def test_disabling_motion_finishes_transitions_and_loading_stays_static(
    window: MainWindow, application: QApplication
) -> None:
    window.toggle_sidebar()
    window.open_page("Tickets")
    window.set_dark_mode(True)
    window.show_notice("Fiktiver Hinweis")
    loading = LoadingBar(window.motion)
    loading.set_loading(True)
    assert (loading.minimum(), loading.maximum()) == (0, 0)
    assert window.pages["Tickets"].widget().graphicsEffect() is not None
    assert window._theme_overlay is not None
    window.set_animations(False)
    application.processEvents()
    assert window.sidebar.width() == Size.sidebar_compact
    assert window.pages["Tickets"].widget().graphicsEffect() is None
    assert window._theme_overlay is None
    assert window.toast.pos() == window._toast_position()
    assert loading.value() == 1
    assert window.overview.progress.value() == 40
    window.open_page("Kalender")
    assert window.pages["Kalender"].widget().graphicsEffect() is None
    window.toggle_sidebar()
    assert window.sidebar.width() == Size.sidebar
    button = window.nav_buttons["Kalender"]
    application.sendEvent(button, QEvent(QEvent.Type.Leave))
    assert button.hover == 0


def test_demo_creation_and_notifications(
    window: MainWindow, application: QApplication
) -> None:
    window.open_creation()
    dialog = window._dialog
    dialog.title.setText("Fiktive Prüfliste anlegen")
    dialog.submit.click()
    application.processEvents()
    assert window._dialog is None
    assert window.overview.metrics["Aufgaben"].value.text() == "4"
    assert "Fiktive Prüfliste anlegen · Aufgaben" in window.search_results
    assert window.messages == ["Aufgabe erstellt · Fiktive Prüfliste anlegen"]
    window.open_notifications()
    assert window._dialog.windowTitle() == "Benachrichtigungen"
    window._dialog.close()


def test_enabled_animations_finish_without_delaying_navigation(
    window: MainWindow, application: QApplication
) -> None:
    window.toggle_sidebar()
    window.open_page("Tickets")
    assert window.stack.currentWidget() is window.pages["Tickets"]
    window.open_creation()
    dialog = window._dialog
    assert dialog.body.graphicsEffect() is not None
    position = QPointF()
    button = window.nav_buttons["Tickets"]
    application.sendEvent(button, QEnterEvent(position, position, position))
    QTest.qWait(SLOW + 70)
    assert dialog.body.graphicsEffect() is None
    assert window.pages["Tickets"].widget().graphicsEffect() is None
    assert window.sidebar.width() == Size.sidebar_compact
    assert button.hover == 1
    dialog.close()


def test_settings_and_geometry_are_restored(
    window: MainWindow, application: QApplication, settings: QSettings
) -> None:
    window.open_page("Einstellungen")
    window.preferences.animations.setChecked(False)
    window.preferences.dark.setChecked(True)
    window.toggle_sidebar()
    window.resize(780, 700)
    window.close()
    restored = MainWindow(settings=settings, database=window.database)
    restored.show()
    application.processEvents()
    try:
        assert restored.dark
        assert not restored.motion.enabled
        assert restored.sidebar.width() == Size.sidebar_compact
        assert (restored.width(), restored.height()) == (780, 700)
    finally:
        restored.close()


def test_local_planner_workflows(
    window: MainWindow, application: QApplication, settings: QSettings
) -> None:
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    assert window.profile.text() == "Lokal"
    assert window.overview.metrics["Aufgaben"].value.text() == "0"
    assert "Wochenplanung · Kalender" not in window.search_results

    tasks = window.planners["Aufgaben"]
    window.open_page("Aufgaben")
    tasks.create.click()
    dialog = window._dialog
    dialog.title.setText("Lokale Prüfung")
    dialog.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert tasks.list.count() == 1
    assert window.overview.metrics["Aufgaben"].value.text() == "1"
    tasks.list.setCurrentRow(0)
    tasks.edit.click()
    dialog = window._dialog
    dialog.title.setText("Überarbeitete Prüfung")
    dialog.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert tasks.list.currentItem().text().startswith("Überarbeitete Prüfung")
    tasks.complete.click()
    assert wait_for(lambda: not window.database_busy, 3000)
    assert "Erledigt" in tasks.list.currentItem().text()
    assert window.overview.metrics["Aufgaben"].value.text() == "0"

    calendar = window.planners["Kalender"]
    window.open_page("Kalender")
    calendar.create.click()
    dialog = window._dialog
    dialog.title.setText("Lokaler Termin")
    dialog.start.setDateTime(QDateTime(datetime(2026, 12, 12, 10, 0)))
    dialog.end.setDateTime(dialog.start.dateTime())
    dialog.submit.click()
    assert dialog.error.isVisible()
    dialog.end.setDateTime(dialog.start.dateTime().addSecs(3600))
    dialog.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert window.overview.metrics["Kalender"].value.text() == "1"
    calendar.list.setCurrentRow(0)
    calendar.edit.click()
    dialog = window._dialog
    dialog.title.setText("Verschobener Termin")
    dialog.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert calendar.list.currentItem().text().startswith("Verschobener Termin")

    window.close()
    restored = MainWindow(date(2026, 12, 11), settings, database=window.database)
    restored.show()
    try:
        assert wait_for(lambda: not restored.database_busy, 3000)
        assert not restored.preferences.demo.isChecked()
        for name in ("Kalender", "Aufgaben"):
            restored.open_page(name)
            page = restored.planners[name]
            assert page.list.count() == 1
            page.list.setCurrentRow(0)
            page.delete.click()
            restored._dialog.reject()
            application.processEvents()
            assert page.list.count() == 1
            page.delete.click()
            restored._dialog.accept()
            assert wait_for(lambda: not restored.database_busy, 3000)
            assert page.list.count() == 0
    finally:
        restored.close()


def test_planner_privacy(
    application: QApplication, settings: QSettings, database: Database
) -> None:
    database.initialize()
    for person in ("A", "B"):
        database.save_task(
            Task(title=f"Person {person} Aufgabe", due_on=date(2026, 12, 15))
        )
        database.save_appointment(
            Appointment(
                title=f"Person {person} Termin",
                starts_at=datetime(2026, 12, 15, 10),
                ends_at=datetime(2026, 12, 15, 11),
            )
        )
    initial = database.snapshot()
    task, other_task = initial.tasks
    meeting, other_meeting = initial.appointments
    corrected_task = replace(task, title="Person A Aufgabe korrigiert")
    corrected_meeting = replace(meeting, title="Person A Termin korrigiert")
    completed = replace(corrected_task, completed=True)

    for action in ("Abbrechen", "Löschen"):
        window = MainWindow(settings=settings, database=Database(database.path))
        window.show()
        try:
            assert wait_for(lambda window=window: not window.database_busy, 3000)
            for name, corrected in (
                ("Aufgaben", corrected_task),
                ("Kalender", corrected_meeting),
            ):
                window.open_page(name)
                page = window.planners[name]
                matches = page.list.findItems("Person A ", Qt.MatchFlag.MatchStartsWith)
                assert len(matches) == 1
                page.list.setCurrentItem(matches[0])
                assert page.list.currentItem().text().startswith("Person A ")
                if action == "Abbrechen":
                    page.edit.click()
                    window._dialog.title.setText(corrected.title)
                    window._dialog.submit.click()
                    assert wait_for(lambda window=window: window._dialog is None, 3000)
                    if name == "Aufgaben":
                        assert database.snapshot().tasks == (corrected_task, other_task)
                        page.complete.click()
                        assert wait_for(
                            lambda window=window: not window.database_busy, 3000
                        )
                page.delete.click()
                dialog = window._dialog
                assert any(
                    corrected.title in label.text()
                    for label in dialog.findChildren(QLabel)
                )
                buttons = {b.text(): b for b in dialog.findChildren(QPushButton)}
                assert buttons["Abbrechen"].isDefault()
                buttons[action].click()
                assert wait_for(
                    lambda window=window: (
                        window._dialog is None and not window.database_busy
                    ),
                    3000,
                )
        finally:
            window.close()
        tasks = [other_task]
        meetings = [other_meeting]
        if action == "Abbrechen":
            tasks.append(completed)
            meetings.insert(0, corrected_meeting)
        saved = database.snapshot()
        assert list(saved.tasks) == tasks
        assert list(saved.appointments) == meetings
        check_start(database.path.parent, tasks, meetings)


def test_database_startup_error_can_be_retried(
    application: QApplication, settings: QSettings, database: Database
) -> None:
    database.path.write_bytes(b"keine SQLite-Datenbank")
    widget = MainWindow(settings=settings, database=database)
    widget.show()
    try:
        assert wait_for(lambda: not widget.database_busy, 3000)
        assert widget.database_status.isVisible()
        assert widget.database_retry.isVisible()
        assert not widget.create.isEnabled()
        database.path.unlink()
        widget.database_retry.click()
        assert wait_for(lambda: not widget.database_busy, 3000)
        assert not widget.database_status.isVisible()
        assert widget.create.isEnabled()
        assert not widget.preferences.demo.isChecked()
    finally:
        widget.close()


def test_demo_mode_hides_local_data_and_does_not_save_examples(
    window: MainWindow,
) -> None:
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    window.open_creation("Aufgaben")
    window._dialog.title.setText("Lokale Inventarliste")
    window._dialog.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    window.preferences.demo.setChecked(True)
    assert wait_for(lambda: not window.database_busy, 3000)
    assert "Lokale Inventarliste · Aufgaben" not in window.search_results
    assert not window.planners["Aufgaben"].create.isEnabled()
    window.open_creation()
    window._dialog.title.setText("Fiktiver Nachtrag")
    window._dialog.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert "Fiktiver Nachtrag · Aufgaben" in window.search_results
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    assert "Fiktiver Nachtrag · Aufgaben" not in window.search_results
    assert "Lokale Inventarliste · Aufgaben" in window.search_results
    assert len(window.database.snapshot().tasks) == 1
    assert not window.messages


@pytest.mark.parametrize(
    ("source_table", "expected"),
    [
        ("emails", {"subject", "sender", "received_at", "unread", "id"}),
        ("tickets", {"number", "title", "status", "id"}),
    ],
)
def test_overview_columns(
    database: Database, source_table: str, expected: set[str]
) -> None:
    database.initialize()
    # Beide Abfragen lesen die interne ID für die Sortierung.
    columns = set()

    def observe(action, table, column, schema, source):
        if action == sqlite3.SQLITE_READ and table == source_table:
            columns.add(column)
        return sqlite3.SQLITE_OK

    with database.transaction() as connection:
        connection.set_authorizer(observe)
        database._snapshot(connection)
    assert columns == expected


def test_overview_reads_local_metrics(
    application: QApplication,
    settings: QSettings,
    database: Database,
    caplog: pytest.LogCaptureFixture,
) -> None:
    marker = "Synthetischer Volltext"
    caplog.set_level("DEBUG")
    database.initialize()
    database.save_task(Task(title="Prüfung", due_on=date(2026, 12, 10)))
    with database.transaction(write=True) as connection:
        email_id = connection.execute(
            """INSERT INTO emails (subject, sender, received_at, body, provider, account_id, collection_id, external_id)
            VALUES (?, ?, ?, ?, 'test', 'konto', 'ordner', 'extern')""",
            (
                "Fiktive Rückfrage",
                "kontakt@example.invalid",
                "2026-12-11T08:30:00",
                marker,
            ),
        ).lastrowid
        connection.execute("INSERT INTO customers (id, name) VALUES (41, 'Testfirma')")
        connection.execute("""INSERT INTO contacts (id, name, email, customer_id)
                            VALUES (52, 'Testkontakt', 'probe@example.invalid', 41)""")
        connection.execute(
            """INSERT INTO tickets (number, title, status, customer_id, contact_id, email_id)
            VALUES ('DF-1', 'Fiktive Anfrage', 'in_bearbeitung', 41, 52, ?)""",
            (email_id,),
        )
    widget = MainWindow(date(2026, 12, 11), settings, database=database)
    widget.show()
    try:
        assert wait_for(lambda: not widget.database_busy, 3000)
        assert widget.overview.metrics["E-Mails"].value.text() == "1"
        assert widget.overview.metrics["Tickets"].value.text() == "1"
        assert widget.overview.metrics["Aufgaben"].value.text() == "1"
        assert "1 überfällig" in widget.overview.summary.text()
        assert "Fiktive Rückfrage · E-Mails" in widget.search_results
        assert "Fiktive Anfrage · Tickets" in widget.search_results
        (ticket,) = widget.snapshot.tickets
        assert ticket.number == "DF-1" and ticket.status == "in_bearbeitung"
        assert (ticket.customer_id, ticket.contact_id, ticket.email_id) == (
            None,
            None,
            None,
        )
        assert ticket.id is None
        (mail,) = widget.snapshot.emails
        assert mail.sender == "kontakt@example.invalid"
        assert mail.received_at == datetime(2026, 12, 11, 8, 30)
        assert mail.unread is True
        assert mail.id is None and mail.external_id is None
        assert marker not in repr(widget.snapshot)
        assert marker not in caplog.text
        with database.transaction() as connection:
            row = connection.execute("SELECT body, external_id FROM emails").fetchone()
            assert tuple(row) == (marker, "extern")
            links = connection.execute(
                "SELECT customer_id, contact_id, email_id FROM tickets"
            ).fetchone()
            assert tuple(links) == (41, 52, email_id)
    finally:
        widget.close()


def test_database_lock_does_not_block_navigation(
    application: QApplication, settings: QSettings, database: Database
) -> None:
    database.initialize()
    with database.transaction(write=True):
        widget = MainWindow(settings=settings, database=database)
        widget.show()
        try:
            application.processEvents()
            QTest.mouseClick(widget.nav_buttons["Kalender"], Qt.MouseButton.LeftButton)
            assert widget.stack.currentWidget() is widget.pages["Kalender"]
            assert widget.database_busy
        except BaseException:
            widget.close()
            raise
    try:
        assert wait_for(lambda: not widget.database_busy, 3000)
        assert widget.snapshot is not None
    finally:
        widget.close()


def test_local_editor_retries_only_on_submit(window, monkeypatch):
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    original = window.database.save_task
    attempts = []

    def save(record):
        attempts.append(record.title)
        if len(attempts) == 1:
            raise OSError("Interner Testmarker")
        return original(record)

    monkeypatch.setattr(window.database, "save_task", save)
    window.open_creation("Aufgaben")
    editor = window._dialog
    editor.title.setText("Erster Entwurf")
    editor.submit.click()
    assert wait_for(lambda: not window.database_busy, 3000)
    assert editor.isVisible() and editor.submit.isEnabled()
    assert editor.title.text() == "Erster Entwurf"
    assert editor.error.isVisible() and "Testmarker" not in editor.error.text()
    assert attempts == ["Erster Entwurf"] and not window.database.snapshot().tasks
    editor.title.setText("Geprüfter Entwurf")
    editor.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert [t.title for t in window.database.snapshot().tasks] == ["Geprüfter Entwurf"]
    assert attempts == ["Erster Entwurf", "Geprüfter Entwurf"]


@pytest.mark.parametrize(
    ("area", "field"), [("Aufgaben", "tasks"), ("Kalender", "appointments")]
)
def test_planner_preserves_long_title(window, area, field):
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    window.open_page(area)
    page = window.planners[area]
    page.create.click()
    editor = window._dialog
    title = "A" * 99 + "📅"
    editor.title.insert(title + "B")
    editor.submit.click()
    assert wait_for(lambda: not window.database_busy, 3000)
    assert not getattr(window.database.snapshot(), field)
    assert page.list.count() == 0
    assert editor.isVisible() and editor.title.text() == title + "B"
    assert editor.error.isVisible() and "100" in editor.error.text()
    editor.title.backspace()
    editor.submit.click()
    editor.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert [item.title for item in getattr(window.database.snapshot(), field)] == [
        title
    ]
    assert page.list.count() == 1


def test_task_filter(window, monkeypatch):
    window.open_page("Aufgaben")
    page = window.planners["Aufgaben"]
    selector = page.task_filter
    assert selector.isHidden()
    yesterday = date(2026, 12, 10)
    for task in (
        Task(title="Gleich", due_on=yesterday),
        Task(title="Heute", due_on=window.today),
        Task(title="Morgen", due_on=date(2026, 12, 12)),
        Task(title="Ohne"),
        Task(title="Gleich", due_on=yesterday, completed=True),
    ):
        window.database.save_task(task)
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    before = window.database.snapshot()
    assert selector.isVisible() and selector.currentText() == "Alle"
    assert page.records == before.tasks
    page.list.setCurrentRow(4)
    with monkeypatch.context() as guard:
        guard.setattr(
            window.database, "transaction", lambda **kw: pytest.fail("Datenbankzugriff")
        )
        for mode, expected in [
            ("Erledigt", before.tasks[4:]),
            ("Offen", before.tasks[:4]),
            ("Überfällig", before.tasks[:1]),
            ("Alle", before.tasks),
        ]:
            selector.setCurrentText(mode)
            assert page.records == expected and page.list.count() == len(expected)
            assert window.overview.metrics["Aufgaben"].value.text() == "4"
            if mode == "Erledigt":
                assert page.list.currentRow() == 0 and not page.complete.isEnabled()
            else:
                assert page.list.currentRow() == -1
                assert not any(
                    b.isEnabled() for b in (page.edit, page.delete, page.complete)
                )
    assert window.database.snapshot() == before
    selector.setCurrentText("Erledigt")
    page.list.setCurrentRow(0)
    page.edit.click()
    assert window._dialog.record.id == before.tasks[4].id
    window._dialog.reject()
    page.delete.click()
    next(
        b for b in window._dialog.findChildren(QPushButton) if b.text() == "Löschen"
    ).click()
    assert wait_for(lambda: not window.database_busy, 3000)
    assert window.database.snapshot().tasks == before.tasks[:4]
    assert page.list.count() == 0 and page.status.isVisible()
    selector.setCurrentText("Überfällig")
    page.list.setCurrentRow(0)
    page.complete.click()
    assert wait_for(lambda: not window.database_busy, 3000)
    assert page.list.count() == 0 and page.list.currentRow() == -1
    assert not any(b.isEnabled() for b in (page.edit, page.delete, page.complete))
    selector.setCurrentText("Erledigt")
    assert page.records == (replace(before.tasks[0], completed=True),)
    assert window.overview.metrics["Aufgaben"].value.text() == "3"


def test_appointment_filter(window, monkeypatch):
    window.open_page("Kalender")
    page = window.planners["Kalender"]
    selector = page.appointment_filter
    assert selector.isHidden() and page.list.count() > 0
    for start, end in [
        ((9, 12), (13, 12)),
        ((10, 12), (11, 0)),
        ((10, 23), (11, 1)),
        ((11, 0), (12, 0)),
        ((11, 23), (12, 2)),
        ((12, 0), (12, 1)),
    ]:
        window.database.save_appointment(
            Appointment(
                title="Gleicher Titel",
                starts_at=datetime(2026, 12, *start),
                ends_at=datetime(2026, 12, *end),
            )
        )
    window.preferences.demo.setChecked(False)
    assert wait_for(lambda: not window.database_busy, 3000)
    before = window.database.snapshot()
    items = before.appointments
    metric = window.overview.metrics["Kalender"].value
    count = metric.text()
    assert selector.isVisible() and selector.currentText() == "Alle"
    assert page.records == items
    page.list.setCurrentRow(2)
    with monkeypatch.context() as guard:
        guard.setattr(
            window.database, "transaction", lambda **kw: pytest.fail("Datenbankzugriff")
        )
        selector.setCurrentText("Heute")
        assert page.records == (items[0], *items[2:5])
        assert page.list.currentRow() == 1 and page.edit.isEnabled()
        selector.setCurrentText("Vergangen")
        assert page.records == (items[1],)
        assert page.list.currentRow() == -1
        assert not page.edit.isEnabled() and not page.delete.isEnabled()
        selector.setCurrentText("Zukünftig")
        assert page.records == (items[5],)
        assert metric.text() == count
    assert window.database.snapshot() == before

    page.list.setCurrentRow(0)
    page.edit.click()
    editor = window._dialog
    assert editor.record.id == items[5].id
    editor.start.setDateTime(datetime(2026, 12, 11, 14))
    editor.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert selector.currentText() == "Zukünftig"
    assert page.list.count() == 0 and page.status.isVisible()
    assert not page.edit.isEnabled() and not page.delete.isEnabled()
    page.create.click()
    editor = window._dialog
    editor.title.setText("Gleicher Titel")
    editor.start.setDateTime(datetime(2026, 12, 13, 10))
    editor.end.setDateTime(datetime(2026, 12, 13, 11))
    editor.submit.click()
    assert wait_for(lambda: window._dialog is None, 3000)
    assert len(page.records) == 1 and page.records[0].id not in {
        item.id for item in items
    }
    page.list.setCurrentRow(0)
    page.delete.click()
    next(
        b for b in window._dialog.findChildren(QPushButton) if b.text() == "Löschen"
    ).click()
    assert wait_for(lambda: not window.database_busy, 3000)
    assert page.list.count() == 0 and not page.delete.isEnabled()
    selector.setCurrentText("Alle")
    assert set(page.records) == {
        *items[:5],
        replace(items[5], starts_at=datetime(2026, 12, 11, 14)),
    }
    selector.setCurrentText("Zukünftig")
    assert page.list.count() == 0
    window.preferences.demo.setChecked(True)
    assert wait_for(lambda: not window.database_busy, 3000)
    assert selector.isHidden() and not page.records and page.list.count() > 0

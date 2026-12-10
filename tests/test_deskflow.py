import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPointF, QSettings, Qt
from PySide6.QtGui import QEnterEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from deskflow.components import LoadingBar
from deskflow.motion import SLOW
from deskflow.theme import DARK, LIGHT, Size
from deskflow.window import NAVIGATION, MainWindow


def test_application_starts(tmp_path: Path) -> None:
    script = """
from runpy import run_module
import sys

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication

from deskflow.window import MainWindow

QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, sys.argv[1])
original_show = MainWindow.show

def show(window):
    original_show(window)
    assert window.isVisible()
    QTimer.singleShot(0, QApplication.instance().quit)

MainWindow.show = show
run_module("deskflow", run_name="__main__")
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        check=False,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr


@pytest.fixture(scope="module")
def application() -> QApplication:
    return QApplication.instance() or QApplication(
        ["deskflow-test", "-platform", "offscreen"]
    )


@pytest.fixture
def settings(tmp_path: Path) -> QSettings:
    return QSettings(str(tmp_path / "deskflow.ini"), QSettings.Format.IniFormat)


@pytest.fixture
def window(application: QApplication, settings: QSettings) -> Iterator[MainWindow]:
    widget = MainWindow(date(2026, 12, 11), settings)
    widget.show()
    application.processEvents()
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


def test_navigation_and_placeholders(window: MainWindow) -> None:
    assert len(window.nav_buttons) == 10
    for name in NAVIGATION:
        button = window.nav_buttons[name]
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        assert window.stack.currentWidget() is window.pages[name]
        assert button.isChecked()
        if name not in ("Übersicht", "Einstellungen"):
            assert window.pages[name].findChild(QLabel, "heading").text() == name
            assert (
                window.pages[name].findChild(QLabel, "section").text() == "In Planung"
            )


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
    restored = MainWindow(settings=settings)
    restored.show()
    application.processEvents()
    try:
        assert restored.dark
        assert not restored.motion.enabled
        assert restored.sidebar.width() == Size.sidebar_compact
        assert (restored.width(), restored.height()) == (780, 700)
    finally:
        restored.close()

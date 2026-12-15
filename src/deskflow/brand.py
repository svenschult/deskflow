"""Skalierbare Originalmarke und Windows-Symbol."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QLabel

from .theme import Size

RESOURCES = Path(__file__).with_name("resources")


def app_icon() -> QIcon:
    result = QIcon(str(RESOURCES / "deskflow.ico"))
    for n in (32, 64, 128, 256):
        result.addFile(str(RESOURCES / f"deskflow-logo-{n}.png"), QSize(n, n))
    result.addFile(str(RESOURCES / "deskflow-logo.png"))
    return result


def logo(size: int = Size.logo) -> QLabel:
    image = QLabel()
    image.setFixedSize(size, size)
    image.setAccessibleName("DeskFlow")
    image.setAlignment(Qt.AlignmentFlag.AlignCenter)
    image.setPixmap(app_icon().pixmap(QSize(size, size), 2))
    return image

"""Einheitliche SVG-Liniensymbole mit gemeinsamem Raster."""

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from .theme import Size

PATHS = {
    "lock": '<rect x="4" y="10" width="16" height="11" rx="3"/><path d="M7 10V7a5 5 0 0 1 10 0v3M12 14v3"/>',
    "employee": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M12 3v4M6 17q3-5 6 0m3-6h3m-3 4h3"/><circle cx="9" cy="11" r="2"/>',
    "team": '<circle cx="9" cy="8" r="3"/><path d="M2 20a7 7 0 0 1 14 0M15 5a3 3 0 0 1 0 6m2 3q5 1 5 6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    "chat": '<path d="M5 4h14q2 0 2 2v10q0 2-2 2H9l-5 3v-3q-1 0-1-2V6q0-2 2-2zM7 9h10M7 13h6"/>',
    "folder": '<path d="M3 6q0-2 2-2h5l3 3h6q2 0 2 2v9q0 2-2 2H5q-2 0-2-2zM3 10h18"/>',
    "file": '<path d="M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4"/>',
    "home": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "ticket": '<path d="M4 5h16v4a3 3 0 0 0 0 6v4H4v-4a3 3 0 0 0 0-6zM14 5v2m0 4v2m0 4v2"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4m8-4v4m-8 7h3m3 0h2m-8 3h3"/>',
    "tasks": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="m8 12 3 3 5-6"/>',
    "user": '<circle cx="12" cy="8" r="3.5"/><path d="M5 21v-2a7 7 0 0 1 14 0v2"/>',
    "clients": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M3 12h18m-11 0v2h4v-2"/>',
    "book": '<path d="M5 3h14v18H7a2 2 0 0 1 0-4h12M5 3v16m4-12h6m-6 4h6"/>',
    "chart": '<path d="M4 4v16h16M8 16v-4m5 4V8m5 8v-6"/>',
    "settings": '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2" fill="COLOR"/><circle cx="15" cy="12" r="2" fill="COLOR"/><circle cx="10" cy="18" r="2" fill="COLOR"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 5-2 6-2 8h16c0-2-2-3-2-8m-8 11a2 2 0 0 0 4 0"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "search": '<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4 4"/>',
    "sidebar": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
    "arrow": '<path d="M5 12h14m-5-5 5 5-5 5"/>',
    "back": '<path d="M19 12H5m5-5-5 5 5 5"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "brand": '<path d="M4 5h7a7 7 0 0 1 0 14H4zm0 7h8m4-7h4m-2 7h3"/>',
}


@lru_cache(maxsize=128)
def icon(name: str, color: str, size: int = Size.icon) -> QIcon:
    shape = PATHS[name].replace("COLOR", color)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
        f'<g fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" '
        f'stroke-linejoin="round">{shape}</g></svg>'
    )
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(pixmap)

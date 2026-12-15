from dataclasses import dataclass

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QWidget


@dataclass(frozen=True)
class Colors:
    background: str
    surface: str
    primary: str
    success: str
    warning: str
    error: str
    text: str
    muted: str
    border: str
    tint: str
    accent_text: str
    success_text: str
    warning_text: str
    error_text: str
    hero_end: str
    shadow: str
    secondary: str
    accent: str
    glass: str
    reflection: str
    rim: str
    mist: str
    on_primary: str = "#FFFFFF"


LIGHT = Colors(
    "#EFF3FC",
    "#FFFFFF",
    "#4F46E5",
    "#059669",
    "#D97706",
    "#DC2626",
    "#18223A",
    "#505D75",
    "#DCE3EF",
    "#EAE9FF",
    "#3A31AF",
    "#047857",
    "#92400E",
    "#B91C1C",
    "#F8F9FF",
    "#293247",
    "#7254CE",
    "#0369A1",
    "rgba(255,255,255,204)",
    "rgba(255,255,255,252)",
    "rgba(99,113,172,46)",
    "#DDECFD",
)
DARK = Colors(
    "#0C1424",
    "#141F35",
    "#6366F1",
    "#34D399",
    "#FB923C",
    "#EF4444",
    "#F1F4FC",
    "#ABB8CF",
    "#354660",
    "#292D56",
    "#C5C6FF",
    "#6EE7B7",
    "#FDBA74",
    "#FCA5A5",
    "#143452",
    "#000000",
    "#A78BFA",
    "#38BDF8",
    "rgba(20,31,53,208)",
    "rgba(52,70,105,202)",
    "rgba(169,196,255,53)",
    "#172747",
    "#080C18",
)


class Space:
    xxs = 4
    xs = 8
    sm = 12
    md = 16
    lg = 24
    xl = 32


class Type:
    small = 9
    body = 10
    section = 12
    brand = 15
    value = 24
    title = 28


class Size:
    logo = 48
    login_logo = 80
    tile_width = 274
    tile_height = 130
    shine = 0.075
    hover_strength = 0.14
    button_alpha = 224
    card_shadow = 28
    glint = 68
    glow = 104
    shade = 36
    sheen = 0.16
    backend_idle = 300000
    backend_limit = 900000
    icon = 18
    button = 38
    control_radius = 9
    card_radius = 15
    sidebar = 238
    sidebar_compact = 72
    min_width = 760
    min_height = 530
    default_width = 1320
    default_height = 900
    search_width = 420
    toast_width = 356
    shadow_opacity = 95
    metric_breakpoint = 900
    section_breakpoint = 680
    toolbar_breakpoint = 1030


def apply_theme(widget: QWidget, colors: Colors) -> None:
    c, s, t = colors, Space, Type
    palette = QPalette()
    for role, color in {
        QPalette.ColorRole.Window: c.surface,
        QPalette.ColorRole.WindowText: c.text,
        QPalette.ColorRole.Base: c.surface,
        QPalette.ColorRole.Text: c.text,
        QPalette.ColorRole.Button: c.surface,
        QPalette.ColorRole.ButtonText: c.text,
        QPalette.ColorRole.Highlight: c.primary,
        QPalette.ColorRole.HighlightedText: c.on_primary,
        QPalette.ColorRole.PlaceholderText: c.muted,
    }.items():
        palette.setColor(role, QColor(color))
    widget.setPalette(palette)
    widget.setStyleSheet(f"""
        QWidget {{ color: {c.text}; font: {t.body}pt "Segoe UI"; }}
        QMainWindow {{ background: {c.background}; }}
        QStackedWidget, QScrollArea, QWidget#overview, QWidget#serverPage, QWidget#workspacePage {{
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {c.mist},stop:0.46 {c.background},stop:1 {c.tint}); border: 0;
        }}
        QWidget#navigationEntries, QWidget#navigationViewport,
        QScrollArea#navigation, QFrame#sidebar, QFrame#toolbar,
        QFrame#card, QFrame#toast, QDialog {{
            background: {c.surface};
        }}
        QFrame#sidebar {{ border-right: 1px solid {c.border}; }}
        QFrame#toolbar, QDialog {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {c.reflection},stop:1 {c.surface}); border-bottom: 1px solid {c.rim}; }}
        QFrame#card, QFrame#toast {{
            background:qlineargradient(x1:0,y1:0,x2:0.45,y2:1,stop:0 {c.reflection},stop:0.32 {c.glass},stop:1 {c.surface});
            border: 1px solid {c.rim}; border-top-color:{c.reflection};
            border-radius: {Size.card_radius}px;
        }}
        QFrame#hero {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 {c.reflection},stop:0.42 {c.tint}, stop:1 {c.hero_end});
            border: 1px solid {c.rim}; border-radius: {Size.card_radius}px;
        }}
        QLabel#brand {{ font-size: {t.brand}pt; font-weight: 700; }}
        QLabel#heading {{ font-size: {t.title}pt; font-weight: 700; }}
        QLabel#section {{ font-size: {t.section}pt; font-weight: 650; }}
        QLabel#value {{ font-size: {t.value}pt; font-weight: 700; }}
        QLabel#entry {{ font-weight: 600; }}
        QLabel#muted {{ color: {c.muted}; }}
        QLabel#badge {{
            color: {c.accent_text}; background: {c.tint};
            font-size: {t.small}pt; font-weight: 600;
            border-radius: {Size.control_radius}px; padding: {s.xxs}px {s.xs}px;
        }}
        QLabel#badge[tone="success"] {{ background: {c.background}; color: {c.success_text}; }}
        QLabel#badge[tone="warning"] {{ background: {c.background}; color: {c.warning_text}; }}
        QLabel#badge[tone="error"] {{ background: {c.background}; color: {c.error_text}; }}
        QFrame#divider {{ background: {c.border}; }}
        QPushButton, QToolButton, QLineEdit, QComboBox, QDateTimeEdit, QSpinBox {{
            background: {c.surface}; border: 1px solid {c.border};
            border-radius: {Size.control_radius}px;
            padding: {s.xs}px {s.sm}px;
        }}
        QPushButton[animated="true"], QToolButton[animated="true"] {{
            background: transparent;
        }}
        QPushButton:checked {{ color: {c.accent_text}; font-weight: 650; }}
        QPushButton:focus, QToolButton:focus, QLineEdit:focus, QComboBox:focus, QDateTimeEdit:focus, QSpinBox:focus {{
            border: 1px solid {c.primary};
        }}
        QPushButton[nav="true"] {{ text-align: left; }}
        QPushButton[nav="true"]:!focus {{ border-color: transparent; }}
        QPushButton#metric {{ border-radius: {Size.card_radius}px; padding: 0; }}
        QPushButton#primary {{
            color: {c.on_primary}; font-weight: 650; border-color: {c.primary};
        }}
        QPushButton#primary:focus {{ border: 2px solid {c.text}; }}
        QPushButton#primary:disabled {{ color: {c.muted}; border-color: {c.border}; }}
        QPushButton#link {{ color: {c.accent_text}; padding: {s.xxs}px {s.xs}px; }}
        QToolButton::menu-indicator {{ image: none; width: 0; }}
        QMenu, QAbstractItemView {{
            background: {c.surface}; border: 1px solid {c.border};
            padding: {s.xxs}px; selection-background-color: {c.tint};
            selection-color: {c.accent_text};
        }}
        QHeaderView::section, QTableCornerButton::section {{
            background: {c.tint}; color: {c.text}; padding: {s.xs}px; border: none;
        }}
        QTableWidget::item, QListWidget::item {{ padding: {s.xxs}px; }}
        QMenu::item {{ padding: {s.xs}px {s.md}px; }}
        QMenu::item:selected {{ background: {c.tint}; color: {c.accent_text}; }}
        QProgressBar {{
            background: {c.border}; border: 0; border-radius: {s.xxs}px;
        }}
        QProgressBar::chunk {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {c.secondary},stop:0.5 {c.primary},stop:1 {c.accent}); border-radius: {s.xxs}px; }}
        QScrollBar:vertical {{
            background: {c.background}; width: {s.sm}px; margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background: {c.border}; border-radius: {s.xxs}px; min-height: {s.lg}px;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    """)

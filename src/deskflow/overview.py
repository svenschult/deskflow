from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .components import (
    ActionButton,
    MetricCard,
    Progress,
    ResponsiveGrid,
    card,
    content_layout,
    label,
)
from .demo import Entry, format_date
from .motion import Motion
from .theme import Colors, Size, Space

METRICS = (
    ("E-Mails", "Ungelesene E-Mails", "Neueste E-Mails", "mail"),
    ("Tickets", "Offene Tickets", "Aktuelle Supporttickets", "ticket"),
    ("Kalender", "Bevorstehende Termine", "Bevorstehende Termine", "calendar"),
    ("Aufgaben", "Offene Aufgaben", "Offene Aufgaben", "tasks"),
)


class Overview(QWidget):
    navigate = Signal(str)

    def __init__(self, today: date, motion: Motion) -> None:
        super().__init__()
        self.setObjectName("overview")
        self.motion = motion
        self.entries: dict[str, list[Entry]] = {page: [] for page, *_ in METRICS}
        self.completed_tasks = 0
        self.metrics: dict[str, MetricCard] = {}
        self.rows: dict[str, QVBoxLayout] = {}

        layout = content_layout(self)
        hero, intro = card("hero", Space.lg)
        intro.setSpacing(Space.xxs)
        date_text = format_date(today, "dddd, d. MMMM yyyy")
        self.date_label = label(date_text, "muted")
        intro.addWidget(self.date_label)
        self.greeting = label("Dein Arbeitsbereich", "heading", wrap=True)
        intro.addWidget(self.greeting)
        self.summary = label("", "muted", wrap=True)
        intro.addWidget(self.summary)
        layout.addWidget(hero)

        self.metric_grid = ResponsiveGrid()
        for page, title, _, symbol in METRICS:
            metric = MetricCard(motion, title, symbol, self._count(page))
            metric.clicked.connect(
                lambda checked=False, name=page: self.navigate.emit(name)
            )
            self.metrics[page] = metric
            self.metric_grid.widgets.append(metric)
        layout.addLayout(self.metric_grid)

        layout.addWidget(label("Schnellzugriffe", "section"))
        self.links_grid = ResponsiveGrid(Space.xs)
        for page, _, _, symbol in METRICS:
            self.links_grid.widgets.append(self._link(page, page, symbol))
        layout.addLayout(self.links_grid)

        self.section_grid = ResponsiveGrid()
        for page, _, title, _ in (*METRICS[2:], *METRICS[:2]):
            self.section_grid.widgets.append(self._section(page, title))
        layout.addLayout(self.section_grid)
        layout.addStretch()

        self.set_available_width(Size.default_width - Size.sidebar)
        self._refresh_summary()

    def set_date(self, today: date) -> None:
        self.date_label.setText(format_date(today, "dddd, d. MMMM yyyy"))

    def set_available_width(self, width: int) -> None:
        self.metric_grid.arrange(4 if width >= Size.metric_breakpoint else 2)
        self.section_grid.arrange(2 if width >= Size.section_breakpoint else 1)
        self.links_grid.arrange(4 if width >= Size.section_breakpoint else 2)

    def set_colors(self, colors: Colors) -> None:
        for button in self.findChildren(ActionButton):
            button.set_colors(colors)

    def show_progress(self) -> None:
        self.progress.update_value(self._progress_value())

    def display(
        self,
        entries: dict[str, list[Entry]],
        completed: int,
        *,
        demo: bool,
        overdue: int = 0,
    ) -> None:
        self.entries = entries
        self.completed_tasks = completed
        self.greeting.setText("Hallo, Sven!" if demo else "Dein Arbeitsbereich")
        for page, rows in self.rows.items():
            while rows.count():
                widget = rows.takeAt(0).widget()
                widget.hide()
                widget.deleteLater()
            visible = entries[page][:5]
            if not visible:
                rows.addWidget(label("Keine Einträge vorhanden.", "muted"))
            for index, entry in enumerate(visible):
                rows.addWidget(self._row(entry, divider=index < len(visible) - 1))
            self.metrics[page].set_number(self._count(page))
        self._refresh_summary(overdue)
        self.show_progress()

    def _count(self, page: str) -> int:
        return sum(entry.active for entry in self.entries[page])

    def _progress_value(self) -> int:
        total = self.completed_tasks + self._count("Aufgaben")
        return round(100 * self.completed_tasks / total) if total else 0

    def _refresh_summary(self, overdue: int = 0) -> None:
        self.summary.setText(
            f"{self._count('Kalender')} bevorstehende Termine"
            f" · {self._count('Aufgaben')} offene Aufgaben"
            + (f" · {overdue} überfällig" if overdue else "")
        )
        self.progress_caption.setText(
            f"{self.completed_tasks} von {self.completed_tasks + self._count('Aufgaben')} erledigt"
        )

    def _link(self, text: str, page: str, symbol: str | None = None) -> ActionButton:
        button = ActionButton(self.motion, text, symbol, "link")
        button.setAccessibleName(f"Bereich {page} öffnen")
        button.clicked.connect(lambda: self.navigate.emit(page))
        return button

    def _section(self, page: str, title: str) -> QFrame:
        frame, contents = card()
        header = QHBoxLayout()
        header.addWidget(label(title, "section", wrap=True), 1)
        header.addWidget(self._link("Öffnen", page, "arrow"))
        contents.addLayout(header)

        if page == "Aufgaben":
            self.progress_caption = label("", "muted")
            self.progress = Progress(self.motion)
            self.progress.setAccessibleName("Fortschritt der Aufgaben")
            contents.addWidget(self.progress_caption)
            contents.addWidget(self.progress)

        rows = QVBoxLayout()
        rows.setSpacing(0)
        self.rows[page] = rows
        entries = self.entries[page]
        for index, entry in enumerate(entries):
            rows.addWidget(self._row(entry, divider=index < len(entries) - 1))
        contents.addLayout(rows)
        contents.addStretch()
        return frame

    @staticmethod
    def _row(entry: Entry, *, divider: bool) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, Space.xs, 0, 0)
        layout.setSpacing(Space.xs)
        row = QHBoxLayout()
        row.setSpacing(Space.sm)
        description = QVBoxLayout()
        description.setSpacing(Space.xxs)
        description.addWidget(label(entry.title, "entry", wrap=True))
        description.addWidget(label(entry.detail, "muted", wrap=True))
        row.addLayout(description, 1)
        tone = {"Erledigt": "success", "In Arbeit": "warning", "Hoch": "warning"}
        badge: QLabel = label(entry.badge, "badge")
        badge.setProperty("tone", tone.get(entry.badge, "accent"))
        row.addWidget(badge, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(row)
        if divider:
            line = QFrame()
            line.setObjectName("divider")
            line.setFixedHeight(1)
            layout.addWidget(line)
        return widget

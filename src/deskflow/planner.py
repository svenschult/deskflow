"""Ansichten und Dialoge für die lokale Aufgaben- und Terminverwaltung."""

from datetime import date, datetime, timedelta

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QWidget,
)

from .components import ActionButton, LoadingBar, card, content_layout, label
from .demo import Entry, format_date
from .models import Appointment, Task
from .motion import Motion
from .theme import Colors, Space
from .views import StyledDialog


def task_entry(task: Task, today: date) -> Entry:
    detail = "Ohne Fälligkeit"
    overdue = task.due_on is not None and task.due_on < today
    if task.due_on:
        prefix = "Überfällig seit" if overdue and not task.completed else "Fällig am"
        detail = f"{prefix} {format_date(task.due_on, 'dd.MM.yyyy')}"
    return Entry(
        task.title,
        detail,
        "Erledigt" if task.completed else "Offen",
        not task.completed,
    )


def appointment_entry(appointment: Appointment) -> Entry:
    start, end = appointment.starts_at, appointment.ends_at
    start_day = format_date(start.date(), "dd.MM.yyyy")
    end_day = (
        ""
        if start.date() == end.date()
        else f"{format_date(end.date(), 'dd.MM.yyyy')} · "
    )
    return Entry(
        appointment.title,
        f"{start_day} · {start:%H:%M} bis {end_day}{end:%H:%M} Uhr",
        "Lokal",
    )


class PlannerPage(QWidget):
    create_requested = Signal()
    edit_requested = Signal(object)
    complete_requested = Signal(object)
    delete_requested = Signal(object)

    def __init__(self, name: str, motion: Motion) -> None:
        super().__init__()
        self.is_tasks = name == "Aufgaben"
        self.records: tuple[Task | Appointment, ...] = ()
        self.available = False
        layout = content_layout(self)
        layout.addWidget(label(name, "heading"))
        frame, contents = card()
        self.status = label("Lokale Daten werden geladen …", "muted", wrap=True)
        if self.is_tasks:
            self.task_filter = QComboBox()
            self.task_filter.setAccessibleName("Aufgaben filtern")
            self.task_filter.addItems(["Alle", "Offen", "Erledigt", "Überfällig"])
            self.task_filter.hide()
            contents.addWidget(self.task_filter)
        else:
            self.appointment_filter = QComboBox()
            self.appointment_filter.setAccessibleName("Termine filtern")
            self.appointment_filter.addItems(
                ["Alle", "Heute", "Zukünftig", "Vergangen"]
            )
            self.appointment_filter.hide()
            contents.addWidget(self.appointment_filter)
        contents.addWidget(self.status)
        self.list = QListWidget()
        self.list.setAccessibleName(name)
        self.list.currentRowChanged.connect(self._selection_changed)
        self.list.itemSelectionChanged.connect(self._selection_changed)
        self.list.itemActivated.connect(lambda: self.edit.click())
        contents.addWidget(self.list)
        actions = QHBoxLayout()
        self.create = ActionButton(motion, "Erstellen", "plus", "primary")
        self.edit = ActionButton(motion, "Bearbeiten")
        self.complete = ActionButton(motion, "Abschließen")
        self.delete = ActionButton(motion, "Löschen")
        self.create.clicked.connect(self.create_requested.emit)
        self.edit.clicked.connect(lambda: self.edit_requested.emit(self._selected()))
        self.complete.clicked.connect(
            lambda: self.complete_requested.emit(self._selected())
        )
        self.delete.clicked.connect(
            lambda: self.delete_requested.emit(self._selected())
        )
        for button in (self.create, self.edit, self.complete, self.delete):
            actions.addWidget(button)
        self.complete.setVisible(self.is_tasks)
        contents.addLayout(actions)
        layout.addWidget(frame, 1)
        self.set_available(False)

    def display(
        self,
        records: tuple[Task | Appointment, ...],
        entries: list[Entry],
        message: str,
    ) -> None:
        selected = self._selected()
        self.records = records
        self.list.clear()
        for entry in entries:
            self.list.addItem(
                QListWidgetItem(f"{entry.title} · {entry.detail} · {entry.badge}")
            )
        if selected is not None:
            for index, record in enumerate(records):
                if record.id == selected.id:
                    self.list.setCurrentRow(index)
                    break
        self.status.setText(message)
        self.status.setVisible(bool(message))
        self._selection_changed()

    def set_available(self, available: bool) -> None:
        self.available = available
        if self.is_tasks:
            self.task_filter.setEnabled(available)
        else:
            self.appointment_filter.setEnabled(available)
        self.create.setEnabled(available)
        self._selection_changed()

    def _selected(self) -> Task | Appointment | None:
        if self.list.currentItem() is None or not self.list.currentItem().isSelected():
            return None
        index = self.list.currentRow()
        return self.records[index] if 0 <= index < len(self.records) else None

    def _selection_changed(self) -> None:
        selected = self._selected()
        self.edit.setEnabled(self.available and selected is not None)
        self.delete.setEnabled(self.available and selected is not None)
        self.complete.setEnabled(
            self.available and isinstance(selected, Task) and not selected.completed
        )


class PlannerDialog(StyledDialog):
    submitted = Signal(object)

    def __init__(
        self,
        parent: QWidget,
        colors: Colors,
        motion: Motion,
        kind: str | None,
        record: Task | Appointment | None,
    ) -> None:
        super().__init__(
            "Eintrag bearbeiten" if record else "Eintrag erstellen",
            parent,
            colors,
            motion,
        )
        self.setMinimumWidth(Space.xl * 12)
        self.record = record
        form = QFormLayout()
        form.setSpacing(Space.sm)
        self.kind = QComboBox()
        self.kind.addItem("Aufgabe", "Aufgaben")
        self.kind.addItem("Termin", "Kalender")
        if kind is not None:
            self.kind.setCurrentIndex(self.kind.findData(kind))
            self.kind.setEnabled(False)
        form.addRow("&Typ", self.kind)
        self.title = QLineEdit(record.title if record else "")
        form.addRow("T&itel", self.title)

        self.has_due = QCheckBox("Fälligkeitsdatum festlegen")
        self.due = QDateEdit(calendarPopup=True)
        self.due.setDisplayFormat("dd.MM.yyyy")
        due_on = record.due_on if isinstance(record, Task) else None
        self.due.setDate(due_on or QDate.currentDate())
        self.has_due.setChecked(due_on is not None)
        self.has_due.toggled.connect(self.due.setEnabled)
        self.due.setEnabled(self.has_due.isChecked())
        form.addRow(self.has_due)
        form.addRow("&Fällig am", self.due)

        now = datetime.now().replace(second=0, microsecond=0)
        start = record.starts_at if isinstance(record, Appointment) else now
        end = (
            record.ends_at
            if isinstance(record, Appointment)
            else now + timedelta(hours=1)
        )
        self.start = QDateTimeEdit(start, calendarPopup=True)
        self.end = QDateTimeEdit(end, calendarPopup=True)
        for control in (self.start, self.end):
            control.setDisplayFormat("dd.MM.yyyy HH:mm")
        form.addRow("&Beginn", self.start)
        form.addRow("&Ende", self.end)
        self.contents.addLayout(form)

        self.error = label("", "muted", wrap=True)
        self.contents.addWidget(self.error)
        self.error.hide()
        self.loading = LoadingBar(motion)
        self.contents.addWidget(self.loading)
        self.loading.set_loading(False)
        controls = QHBoxLayout()
        controls.addStretch()
        cancel = ActionButton(motion, "Abbrechen")
        cancel.clicked.connect(self.reject)
        self.submit = ActionButton(motion, "Speichern", role="primary")
        self.submit.setDefault(True)
        self.submit.setEnabled(bool(self.title.text().strip()))
        self.title.textChanged.connect(
            lambda value: self.submit.setEnabled(bool(value.strip()))
        )
        self.submit.clicked.connect(self._submit)
        for button in (cancel, self.submit):
            button.set_colors(colors)
            controls.addWidget(button)
        self.contents.addLayout(controls)
        self.kind.currentIndexChanged.connect(lambda: self._update_fields(form))
        self._update_fields(form)
        self.title.setFocus()

    def set_saving(self, saving: bool) -> None:
        self.body.setEnabled(not saving)
        self.loading.set_loading(saving)
        if saving:
            self.error.hide()

    def reject(self) -> None:
        if not self.loading.loading:
            super().reject()

    def _update_fields(self, form: QFormLayout) -> None:
        task = self.kind.currentData() == "Aufgaben"
        for widget in (self.has_due, self.due):
            form.setRowVisible(widget, task)
        for widget in (self.start, self.end):
            form.setRowVisible(widget, not task)
        self.error.hide()

    def _submit(self) -> None:
        title = self.title.text().strip()
        record_id = self.record.id if self.record else None
        if self.kind.currentData() == "Aufgaben":
            due = self.due.date().toPython() if self.has_due.isChecked() else None
            record = Task(title=title, id=record_id, due_on=due)
        else:
            start = self.start.dateTime().toPython()
            end = self.end.dateTime().toPython()
            if end <= start:
                self.error.setText("Das Ende muss nach dem Beginn liegen.")
                self.error.show()
                self.end.setFocus()
                return
            record = Appointment(
                title=title, id=record_id, starts_at=start, ends_at=end
            )
        self.submitted.emit(record)


class DeleteDialog(StyledDialog):
    def __init__(
        self, parent: QWidget, colors: Colors, motion: Motion, title: str
    ) -> None:
        super().__init__("Eintrag löschen", parent, colors, motion)
        self.contents.addWidget(
            label(f"„{title}“ dauerhaft löschen?", "entry", wrap=True)
        )
        controls = QHBoxLayout()
        controls.addStretch()
        cancel = ActionButton(motion, "Abbrechen")
        cancel.setDefault(True)
        delete = ActionButton(motion, "Löschen")
        cancel.clicked.connect(self.reject)
        delete.clicked.connect(self.accept)
        for button in (cancel, delete):
            button.set_colors(colors)
            controls.addWidget(button)
        self.contents.addLayout(controls)
        cancel.setFocus()

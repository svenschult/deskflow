"""SQLite-Verbindungen, Migrationen und Zugriff auf lokale Daten."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .migrations import MIGRATIONS
from .models import ApplicationSetting, Appointment, Email, SupportTicket, Task


class DatabaseError(Exception):
    """Verständlicher Datenbankfehler für die Oberfläche."""


@dataclass(frozen=True)
class Snapshot:
    tasks: tuple[Task, ...]
    appointments: tuple[Appointment, ...]
    emails: tuple[Email, ...]
    tickets: tuple[SupportTicket, ...]
    demo: bool


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def transaction(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        try:
            with closing(sqlite3.connect(self.path, timeout=3)) as connection:
                connection.row_factory = sqlite3.Row
                connection.execute("PRAGMA foreign_keys = ON")
                with connection:
                    connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                    yield connection
        except sqlite3.Error as error:
            if getattr(error, "sqlite_errorcode", None) in (
                sqlite3.SQLITE_BUSY,
                sqlite3.SQLITE_LOCKED,
            ):
                raise DatabaseError(
                    "Die Datenbank ist belegt. Bitte erneut versuchen."
                ) from error
            raise DatabaseError(
                "Die lokale Datenbank konnte nicht verarbeitet werden."
            ) from error

    def initialize(self) -> Snapshot:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise DatabaseError(
                "Das lokale Anwendungsverzeichnis konnte nicht erstellt werden."
            ) from error

        # Die Versionsprüfung erfolgt unter derselben Schreibsperre wie die Migration.
        with self.transaction(write=True) as connection:
            current = connection.execute("PRAGMA user_version").fetchone()[0]
            if current > len(MIGRATIONS):
                raise DatabaseError(
                    "Die Datenbank benötigt eine neuere DeskFlow-Version."
                )
            for version, statements in enumerate(
                MIGRATIONS[current:], start=current + 1
            ):
                for statement in statements:
                    connection.execute(statement)
                connection.execute(f"PRAGMA user_version = {version}")
        return self.snapshot()

    def save_setting(self, setting: ApplicationSetting) -> Snapshot:
        with self.transaction(write=True) as connection:
            connection.execute(
                """INSERT INTO settings (key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (setting.key, setting.value),
            )
            return self._snapshot(connection)

    def save_task(self, task: Task) -> Snapshot:
        values = (
            self._title(task.title),
            task.due_on.isoformat() if task.due_on else None,
        )
        with self.transaction(write=True) as connection:
            if task.id is None:
                connection.execute(
                    "INSERT INTO tasks (title, due_on, completed) VALUES (?, ?, ?)",
                    (*values, task.completed),
                )
            else:
                self._require_row(
                    connection.execute(
                        "UPDATE tasks SET title = ?, due_on = ? WHERE id = ?",
                        (*values, task.id),
                    )
                )
            return self._snapshot(connection)

    def complete_task(self, task_id: int) -> Snapshot:
        with self.transaction(write=True) as connection:
            self._require_row(
                connection.execute(
                    "UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,)
                )
            )
            return self._snapshot(connection)

    def delete_task(self, task_id: int) -> Snapshot:
        with self.transaction(write=True) as connection:
            self._require_row(
                connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            )
            return self._snapshot(connection)

    def save_appointment(self, appointment: Appointment) -> Snapshot:
        if appointment.ends_at <= appointment.starts_at:
            raise DatabaseError("Das Ende muss nach dem Beginn liegen.")
        values = (
            self._title(appointment.title),
            appointment.starts_at.isoformat(),
            appointment.ends_at.isoformat(),
        )
        with self.transaction(write=True) as connection:
            if appointment.id is None:
                connection.execute(
                    "INSERT INTO appointments (title, starts_at, ends_at) VALUES (?, ?, ?)",
                    values,
                )
            else:
                self._require_row(
                    connection.execute(
                        "UPDATE appointments SET title = ?, starts_at = ?, ends_at = ? WHERE id = ?",
                        (*values, appointment.id),
                    )
                )
            return self._snapshot(connection)

    def delete_appointment(self, appointment_id: int) -> Snapshot:
        with self.transaction(write=True) as connection:
            self._require_row(
                connection.execute(
                    "DELETE FROM appointments WHERE id = ?", (appointment_id,)
                )
            )
            return self._snapshot(connection)

    def snapshot(self) -> Snapshot:
        with self.transaction() as connection:
            return self._snapshot(connection)

    @staticmethod
    def _snapshot(connection: sqlite3.Connection) -> Snapshot:
        try:
            tasks = tuple(
                Task(
                    **(
                        dict(row)
                        | {
                            "due_on": date.fromisoformat(row["due_on"])
                            if row["due_on"]
                            else None,
                            "completed": bool(row["completed"]),
                        }
                    )
                )
                for row in connection.execute(
                    "SELECT * FROM tasks ORDER BY completed, due_on IS NULL, due_on, id"
                )
            )
            appointments = tuple(
                Appointment(
                    **(
                        dict(row)
                        | {
                            "starts_at": datetime.fromisoformat(row["starts_at"]),
                            "ends_at": datetime.fromisoformat(row["ends_at"]),
                        }
                    )
                )
                for row in connection.execute(
                    "SELECT * FROM appointments ORDER BY starts_at, id"
                )
            )
            emails = tuple(
                Email(
                    **(
                        dict(row)
                        | {
                            "received_at": datetime.fromisoformat(row["received_at"]),
                            "unread": bool(row["unread"]),
                        }
                    )
                )
                for row in connection.execute(
                    """SELECT subject, sender, received_at, unread
                       FROM emails ORDER BY received_at DESC, id DESC"""
                )
            )
        except (ValueError, TypeError) as error:
            raise DatabaseError(
                "Die lokale Datenbank enthält ungültige Datensätze."
            ) from error
        tickets = tuple(
            SupportTicket(**dict(row))
            for row in connection.execute(
                "SELECT number, title, status FROM tickets ORDER BY id DESC"
            )
        )
        demo = connection.execute(
            "SELECT value FROM settings WHERE key = ?", ("demonstration",)
        ).fetchone()
        return Snapshot(
            tasks, appointments, emails, tickets, demo is not None and demo[0] == "1"
        )

    @staticmethod
    def _title(value: str) -> str:
        value = value.strip()
        if not 1 <= len(value) <= 100:
            raise DatabaseError("Der Titel muss zwischen 1 und 100 Zeichen enthalten.")
        return value

    @staticmethod
    def _require_row(cursor: sqlite3.Cursor) -> None:
        if cursor.rowcount != 1:
            raise DatabaseError("Der Eintrag ist nicht mehr vorhanden.")

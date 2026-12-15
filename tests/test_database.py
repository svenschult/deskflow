import sqlite3
from datetime import date, datetime
from pathlib import Path

import pytest

from deskflow import database as storage
from deskflow.database import Database, DatabaseError
from deskflow.migrations import MIGRATIONS
from deskflow.models import ApplicationSetting, Appointment, Task


def test_local_records_and_settings_survive_reopening(tmp_path: Path) -> None:
    path = tmp_path / "DeskFlow" / "deskflow.sqlite3"
    database = Database(path)
    assert not database.initialize().demo
    task = database.save_task(
        Task(title=" Inventarliste 'Nord' ", due_on=date(2027, 1, 5))
    ).tasks[0]
    appointment = database.save_appointment(
        Appointment(
            title="Planung",
            starts_at=datetime(2027, 1, 5, 10),
            ends_at=datetime(2027, 1, 5, 11),
        )
    ).appointments[0]
    database.save_setting(ApplicationSetting("demonstration", "1"))

    restarted = Database(path)
    snapshot = restarted.initialize()
    assert snapshot.demo
    assert snapshot.tasks == (
        Task(id=task.id, title="Inventarliste 'Nord'", due_on=date(2027, 1, 5)),
    )
    assert snapshot.appointments == (appointment,)
    assert task.id is not None
    assert appointment.id is not None
    assert restarted.complete_task(task.id).tasks[0].completed
    edited_task = restarted.save_task(Task(id=task.id, title="Ablage")).tasks[0]
    assert edited_task.title == "Ablage"
    assert edited_task.completed
    assert edited_task.due_on is None
    moved = restarted.save_appointment(
        Appointment(
            id=appointment.id,
            title="Planung im Februar",
            starts_at=datetime(2027, 2, 5, 10),
            ends_at=datetime(2027, 2, 5, 11),
        )
    ).appointments[0]
    assert moved.id == appointment.id
    assert moved.starts_at.month == 2

    assert not restarted.delete_task(task.id).tasks
    assert not restarted.delete_appointment(appointment.id).appointments
    assert not restarted.save_setting(ApplicationSetting("demonstration", "0")).demo
    assert Database(path).initialize() == restarted.snapshot()


def test_migration_preserves_existing_records(tmp_path: Path) -> None:
    database = Database(tmp_path / "deskflow.sqlite3")
    with database.transaction(write=True) as connection:
        for statement in MIGRATIONS[0]:
            connection.execute(statement)
        connection.execute("PRAGMA user_version = 1")
        connection.execute("INSERT INTO tasks (title) VALUES (?)", ("Vor dem Update",))
    assert database.initialize().tasks[0].title == "Vor dem Update"
    assert database.initialize().tasks[0].title == "Vor dem Update"
    with database.transaction() as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(
            MIGRATIONS
        )
        assert connection.execute("SELECT COUNT(*) FROM sync_status").fetchone()[0] == 0


def test_failed_migration_rolls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = Database(tmp_path / "deskflow.sqlite3")
    database.initialize()
    database.save_task(Task(title="Bleibt erhalten"))
    invalid_migration = (
        "CREATE TABLE intermediate (id INTEGER)",
        "CREATE TABLE tasks (id INTEGER)",
    )
    monkeypatch.setattr(storage, "MIGRATIONS", (*MIGRATIONS, invalid_migration))
    with pytest.raises(DatabaseError):
        database.initialize()
    with database.transaction() as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(
            MIGRATIONS
        )
        assert (
            connection.execute(
                "SELECT name FROM sqlite_master WHERE name = ?", ("intermediate",)
            ).fetchone()
            is None
        )
    assert database.snapshot().tasks[0].title == "Bleibt erhalten"


def test_rejects_newer_schema_without_changes(tmp_path: Path) -> None:
    database = Database(tmp_path / "deskflow.sqlite3")
    with database.transaction(write=True) as connection:
        connection.execute("PRAGMA user_version = 999")
    with pytest.raises(DatabaseError, match="neuere DeskFlow-Version"):
        database.initialize()
    with database.transaction() as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 999


def test_sql_constraints_and_validation_roll_back(tmp_path: Path) -> None:
    database = Database(tmp_path / "deskflow.sqlite3")
    database.initialize()
    with (
        pytest.raises(DatabaseError) as error,
        database.transaction(write=True) as connection,
    ):
        connection.execute("INSERT INTO customers (name) VALUES (?)", ("Beispiel",))
        connection.execute(
            "INSERT INTO contacts (name, email, customer_id) VALUES (?, ?, ?)",
            ("Beispiel", "kontakt@example.invalid", 99),
        )
    assert isinstance(error.value.__cause__, sqlite3.IntegrityError)
    with database.transaction() as connection:
        assert connection.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0
    with pytest.raises(DatabaseError, match="Titel"):
        database.save_task(Task(title=" "))
    with pytest.raises(DatabaseError, match="nicht mehr vorhanden"):
        database.delete_task(999)
    with pytest.raises(DatabaseError, match="Ende"):
        now = datetime(2027, 1, 5, 10)
        database.save_appointment(
            Appointment(title="Prüftermin", starts_at=now, ends_at=now)
        )
    assert not database.snapshot().tasks
    assert not database.snapshot().appointments


def test_external_identifiers_are_scoped_to_account_and_collection(
    tmp_path: Path,
) -> None:
    database = Database(tmp_path / "deskflow.sqlite3")
    database.initialize()
    query = """INSERT INTO tasks (title, provider, account_id, collection_id, external_id)
               VALUES (?, ?, ?, ?, ?)"""
    with database.transaction(write=True) as connection:
        connection.execute(query, ("A", "google", "konto-a", "liste-a", "abc"))
        connection.execute(query, ("B", "google", "konto-b", "liste-a", "abc"))
        connection.execute(query, ("C", "google", "konto-a", "liste-b", "abc"))
    with pytest.raises(DatabaseError), database.transaction(write=True) as connection:
        connection.execute(query, ("D", "google", "konto-a", "liste-a", "abc"))
    assert [task.external_id for task in database.snapshot().tasks] == ["abc"] * 3


def test_unusable_database_directory_reports_error(tmp_path: Path) -> None:
    file = tmp_path / "blockiert"
    file.touch()
    with pytest.raises(DatabaseError, match="Anwendungsverzeichnis"):
        Database(file / "deskflow.sqlite3").initialize()

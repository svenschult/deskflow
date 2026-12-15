"""Führt SQLite-Operationen außerhalb des Qt-Oberflächenthreads aus."""

from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, Signal

from .database import DatabaseError, Snapshot


class DatabaseResult(QObject):
    finished = Signal(object, str)


class DatabaseJob(QRunnable):
    def __init__(
        self, operation: Callable[[], Snapshot], result: DatabaseResult
    ) -> None:
        super().__init__()
        self.operation = operation
        self.result = result

    def run(self) -> None:
        try:
            snapshot = self.operation()
        except DatabaseError as error:
            self.result.finished.emit(None, str(error))
        except Exception:  # noqa: BLE001 - Fehlergrenze des Hintergrundauftrags
            self.result.finished.emit(
                None, "Beim Verarbeiten der lokalen Daten ist ein Fehler aufgetreten."
            )
        else:
            self.result.finished.emit(snapshot, "")

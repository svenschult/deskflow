"""Isolierter Wiederherstellungstest ohne Freigabe für den Benutzerbetrieb."""

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Never

import sqlalchemy as sa
from fastapi import FastAPI, HTTPException

from .api import create_app
from .quarantine import QuarantineError, quarantined_fixture
from .schema_v1 import accounts, membership, roles, sessions
from .schema_v2 import approvals, credentials


class _ClosedDatabase:
    """Der API wird nie eine Zielverbindung oder die Standarddatenbank übergeben."""

    def connect(self) -> Never:
        raise HTTPException(503, "Wiederherstellung gesperrt.")

    begin = connect


@dataclass(frozen=True)
class QuarantineReport:
    blocked_accounts: int


def _inspect(target: sa.Engine) -> QuarantineReport:
    # Nach dem Commit unabhängig vom Inhalt einer möglichen Freigabemarkierung prüfen.
    with target.connect() as c:
        rows = c.execute(
            sa.select(
                accounts.c.active, accounts.c.must_change, accounts.c.change_until
            )
        ).all()
        if not rows or any(
            active or not change or until is not None for active, change, until in rows
        ):
            raise QuarantineError("Testziel bleibt gesperrt.")
        if any(
            c.scalar(sa.select(sa.func.count()).select_from(table))
            for table in (membership, sessions, approvals, credentials)
        ):
            raise QuarantineError("Testziel bleibt gesperrt.")
        if any(rights != [] for rights in c.scalars(sa.select(roles.c.permissions))):
            raise QuarantineError("Testziel bleibt gesperrt.")
        return QuarantineReport(len(rows))


class RestoreController:
    """Nur für fiktive Quellen und vertrauenswürdige Testadapter im Speicher."""

    def __init__(self) -> None:
        self.api: FastAPI = create_app(_ClosedDatabase())

    @contextmanager
    def restore_fixture(
        self,
        source: sqlite3.Connection,
        *,
        importer: Callable[[sqlite3.Connection, sqlite3.Connection], None],
        verify: Callable[[QuarantineReport], bool],
    ) -> Iterator[QuarantineReport]:
        """Das private Ziel bleibt nur während des Prüfkontexts bestehen."""
        with quarantined_fixture(source, importer=importer) as target:
            report = _inspect(target)
            if verify(report) is not True:
                raise QuarantineError("Testziel bleibt gesperrt.")
            yield report

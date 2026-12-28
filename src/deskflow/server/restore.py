"""Isolierter Wiederherstellungstest ohne Freigabe für den Benutzerbetrieb."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from typing import Never

import sqlalchemy as sa
from fastapi import FastAPI, HTTPException

from deskflow.permissions import BASE, ROLES, STAFF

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

    def check_plan(
        self,
        source: sqlite3.Connection,
        *,
        expected: Confirmation,
        load: Callable[[], Plan],
    ) -> Plan:
        """Prüft nur fiktive Sollentscheidungen. Es gibt keinen Aktivierungsschritt."""
        try:
            with quarantined_fixture(source) as target:
                _inspect(target)
                with target.connect() as c:
                    identities = dict(
                        c.execute(sa.select(accounts.c.id, accounts.c.username)).all()
                    )
                snapshot = hashlib.sha256(source.serialize()).hexdigest()
                plan = load()
                if (
                    type(expected) is Confirmation
                    and type(plan) is Plan
                    and type(expected.checksum) is str
                    and type(plan.snapshot)
                    is type(plan.run)
                    is type(expected.run)
                    is str
                    and plan.snapshot == snapshot
                    and plan.run == expected.run
                    and re.fullmatch("[0-9a-f]{32}", plan.run)
                    and type(plan.generation) is type(expected.generation) is int
                    and plan.generation == expected.generation > 0
                    and _complete(plan, identities)
                    and plan.checksum() == expected.checksum
                ):
                    return plan
        except Exception:  # noqa: BLE001, S110
            # Keine Adapterdetails in die öffentliche Fehlerkette übernehmen.
            pass
        raise QuarantineError("Freigabeplan nicht bestätigt. Testziel bleibt gesperrt.")


@dataclass(frozen=True)
class Confirmation:
    run: str
    generation: int
    checksum: str


@dataclass(frozen=True)
class Decision:
    account: int
    username: str
    status: str
    roles: tuple[str, ...] = ()
    rights: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    snapshot: str
    run: str
    generation: int
    decisions: tuple[Decision, ...]

    def checksum(self) -> str:
        data = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(data.encode()).hexdigest()


def _complete(plan: Plan, identities: dict[int, str]) -> bool:
    if type(plan.decisions) is not tuple or len(plan.decisions) != len(identities):
        return False
    names = set()
    for item in plan.decisions:
        if (
            type(item) is not Decision
            or type(item.account) is not int
            or type(item.username) is not str
            or not item.username.strip()
            or identities.pop(item.account, None) != item.username
            or item.username.casefold() in names
            or type(item.status) is not str
            or type(item.roles) is not tuple
            or type(item.rights) is not tuple
            or any(type(value) is not str for value in (*item.roles, *item.rights))
        ):
            return False
        names.add(item.username.casefold())
        # Einziges aktives Testprofil mit explizit bestätigten effektiven Rechten.
        if item.status == "aktiv":
            if item.roles != (STAFF,) or item.rights != tuple(
                sorted(BASE | ROLES[STAFF])
            ):
                return False
        elif item.status not in ("gesperrt", "gelöscht") or item.roles or item.rights:
            return False
    return not identities

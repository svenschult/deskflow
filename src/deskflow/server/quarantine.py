"""Isolierter Quarantäneversuch für fiktive SQLite-Serverdaten der Fassung 0002."""

import secrets
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import sqlalchemy as sa

from .schema_v1 import accounts, membership, roles, sessions
from .schema_v2 import approvals, credentials
from .security import hasher, revoke


class QuarantineError(RuntimeError):
    """Das Ziel darf nicht übergeben werden."""


def _block(c: sa.Connection) -> None:
    ids = c.scalars(sa.select(accounts.c.id)).all()
    if not ids:
        raise QuarantineError("Keine Testkonten vorhanden.")
    c.execute(approvals.delete())
    c.execute(credentials.delete())
    c.execute(membership.delete())
    c.execute(roles.update().values(permissions=[]))
    for uid in ids:
        revoke(c, uid)
        c.execute(
            accounts.update()
            .where(accounts.c.id == uid)
            .values(
                active=False,
                must_change=True,
                change_until=None,
                password_hash=hasher.hash(secrets.token_urlsafe(32)),
            )
        )
    for table in (approvals, credentials, membership, sessions):
        if c.scalar(sa.select(sa.func.count()).select_from(table)):
            raise QuarantineError("Verbliebene Zugriffsrechte.")
    if c.scalar(
        sa.select(sa.func.count()).select_from(accounts).where(accounts.c.active)
    ):
        raise QuarantineError("Aktives Konto verblieben.")


@contextmanager
def quarantined_fixture(
    source: sqlite3.Connection,
    *,
    importer: Callable[
        [sqlite3.Connection, sqlite3.Connection], None
    ] = sqlite3.Connection.backup,
) -> Iterator[sa.Engine]:
    """Nur ruhende synthetische Quellen. Das private Ziel dient ausschließlich Sperrtests."""
    target = sa.create_engine(
        "sqlite://",
        poolclass=sa.pool.StaticPool,
        connect_args={"check_same_thread": False},
        hide_parameters=True,
    )
    try:
        try:
            if (
                not isinstance(source, sqlite3.Connection)
                or source.in_transaction
                or [tuple(row) for row in source.execute("PRAGMA database_list")]
                not in ([(0, "main", "")], [(0, "main", ""), (1, "temp", "")])
            ):
                raise QuarantineError("Unzulässige Testquelle.")
            with target.begin() as conn:
                raw = conn.connection.driver_connection
                importer(source, raw)
                raw.execute("PRAGMA foreign_keys=ON")
                raw.execute("PRAGMA trusted_schema=OFF")
                raw.execute("BEGIN IMMEDIATE")
                if raw.execute(
                    "SELECT 1 FROM sqlite_schema WHERE type='trigger'"
                ).fetchone():
                    raise QuarantineError("Unerwartete Teststruktur.")
                _block(conn)
                if raw.execute("PRAGMA foreign_key_check").fetchone():
                    raise QuarantineError("Ungültige Verknüpfung.")
        except (sqlite3.Error, sa.exc.SQLAlchemyError, QuarantineError):
            failed = True
        else:
            failed = False
        if failed:
            raise QuarantineError("Testziel bleibt gesperrt.")
        yield target
    finally:
        target.dispose()

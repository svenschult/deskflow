"""Lokale Wiederherstellung durch den befugten Serverbetreiber."""

from getpass import getpass

from fastapi import HTTPException
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import Connection, delete, select
from sqlalchemy.exc import SQLAlchemyError

from .backend import bucket, require_admin, save_password
from .db import database
from .forms import Reset, Username
from .schema_v1 import accounts, attempts
from .security import event, lock, revoke, verify


def recover(c: Connection, name: str, current: str, new: Reset) -> None:
    lock(c, "verwaltung")
    user = c.execute(
        select(accounts).where(
            accounts.c.username == name,
            accounts.c.active.is_(True),
            accounts.c.must_change.is_(False),
        )
    ).first()
    value = new.password.get_secret_value()
    if (
        not user
        or not verify(user.password_hash, current)
        or verify(user.password_hash, value)
    ):
        raise ValueError
    require_admin(c, user)
    save_password(c, user.id, value)
    revoke(c, user.id)
    c.execute(delete(attempts).where(attempts.c.bucket == bucket(user.id)))
    event(c, "Backend-Passwort über Serverkonsole wiederhergestellt", user.id)


def main() -> None:
    try:
        name = TypeAdapter(Username).validate_python(input("Administratorkonto: "))
        personal = getpass("Persönliches Anmeldepasswort: ")
        new = Reset(password=getpass("Neues Backend-Passwort: "))
        if new.password.get_secret_value() != getpass("Wiederholen: "):
            raise ValueError
        with database().begin() as c:
            recover(c, name, personal, new)
    except (ValueError, HTTPException, ValidationError, SQLAlchemyError):
        raise SystemExit(
            "Wiederherstellung abgelehnt. Konto, Passwörter und Datenbank prüfen."
        ) from None
    print("Backend-Passwort ersetzt. Alle Sitzungen des Kontos wurden beendet.")


if __name__ == "__main__":
    main()

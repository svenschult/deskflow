import hashlib
import secrets
import time
from typing import Any

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError
from fastapi import HTTPException
from sqlalchemy import Connection, delete, insert, select, text, update

from deskflow.permissions import ADMIN, BASE, ROLES

from .schema_v1 import accounts as users
from .schema_v1 import attempts, audit, roles, sessions, settings
from .schema_v1 import membership as links

hasher = PasswordHasher(type=Type.ID)
_dummy = hasher.hash(secrets.token_urlsafe(32))
INVALID = "Anmeldung nicht möglich. Bitte Eingaben prüfen oder später erneut versuchen."
DENIED = "Keine Berechtigung für diese Aktion."


def now() -> int:
    return int(time.time())


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def lock(c: Connection, key: str) -> None:
    if c.dialect.name == "postgresql":
        c.execute(text("select pg_advisory_xact_lock(hashtext(:key))"), {"key": key})


def event(
    c: Connection, action: str, actor: int | None = None, target: int | None = None
) -> None:
    c.execute(insert(audit).values(at=now(), event=action, actor=actor, target=target))


def verify(encoded: str, password: str) -> bool:
    try:
        return hasher.verify(encoded, password)
    except VerificationError:
        return False


def grants(c: Connection, uid: int) -> tuple[list[str], set[str]]:
    rows = c.execute(
        select(roles).join(links).where(links.c.account == uid).order_by(roles.c.name)
    ).all()
    return [r.name for r in rows], BASE.union(
        *(r.permissions for r in rows)
    ) if rows else set()


def public(c: Connection, row: Any) -> dict:
    names, rights = grants(c, row.id)
    return {
        k: getattr(row, k)
        for k in (
            "id",
            "username",
            "display",
            "email",
            "active",
            "created",
            "last_login",
            "must_change",
        )
    } | {"roles": names, "permissions": sorted(rights)}


def revoke(c: Connection, uid: int) -> None:
    c.execute(delete(sessions).where(sessions.c.account == uid))


def assign(c: Connection, uid: int, names: set[str], actor: int | None) -> None:
    if not names or not names <= ROLES.keys():
        raise HTTPException(422, "Ungültige Rollenauswahl.")
    old = set(grants(c, uid)[0])
    c.execute(delete(links).where(links.c.account == uid))
    c.execute(insert(links), [{"account": uid, "role": n} for n in names])
    event(
        c,
        "Rollen: " + ", ".join(sorted(old)) + " → " + ", ".join(sorted(names)),
        actor,
        uid,
    )
    revoke(c, uid)


def bootstrap(c: Connection, name: str, password: str) -> None:
    lock(c, "verwaltung")
    if c.scalar(select(users.c.id).limit(1)) is not None:
        raise ValueError("Einrichtung bereits abgeschlossen.")
    uid = c.scalar(
        insert(users)
        .values(
            username=name,
            display=name,
            password_hash=hasher.hash(password),
            active=True,
            must_change=False,
            created=now(),
        )
        .returning(users.c.id)
    )
    assign(c, uid, {ADMIN}, None)
    event(c, "Ersteinrichtung", target=uid)


def login(c: Connection, name: str, password: str, host: str) -> str | None:
    stamp = now()
    buckets = {digest("konto/" + name): 5, digest("quelle/" + host): 30}
    for key in sorted(buckets):
        lock(c, key)
    c.execute(delete(attempts).where(attempts.c.until <= stamp))
    counts = {
        r.bucket: r.count
        for r in c.execute(select(attempts).where(attempts.c.bucket.in_(buckets)))
    }
    if any(counts.get(k, 0) >= limit for k, limit in buckets.items()):
        event(c, "Anmeldung gedrosselt")
        return None
    row = c.execute(
        select(users).where(users.c.username == name).with_for_update()
    ).first()
    if (
        not verify(row.password_hash if row else _dummy, password)
        or not row
        or not row.active
        or (row.must_change and (row.change_until or 0) <= stamp)
    ):
        for key in buckets:
            if key in counts:
                c.execute(
                    update(attempts)
                    .where(attempts.c.bucket == key)
                    .values(count=counts[key] + 1)
                )
            else:
                c.execute(
                    insert(attempts).values(bucket=key, count=1, until=stamp + 900)
                )
        event(c, "Anmeldung fehlgeschlagen", target=row.id if row else None)
        return None
    c.execute(delete(attempts).where(attempts.c.bucket == digest("konto/" + name)))
    c.execute(delete(sessions).where(sessions.c.expires <= stamp))
    token = secrets.token_urlsafe(32)
    hours = c.scalar(select(settings.c.hours).where(settings.c.id == 1)) or 8
    c.execute(
        insert(sessions).values(
            digest=digest(token), account=row.id, expires=stamp + 3600 * hours
        )
    )
    c.execute(update(users).where(users.c.id == row.id).values(last_login=stamp))
    event(c, "Anmeldung erfolgreich", row.id)
    return token


def authorize(
    c: Connection, header: str, permission: str = "", allow_reset: bool = False
) -> Any:
    if not header.startswith("Bearer ") or len(header) > 128:
        raise HTTPException(401, "Anmeldung erforderlich.")
    token = digest(header[7:])
    row = c.execute(
        select(users)
        .join(sessions)
        .where(
            sessions.c.digest == token,
            sessions.c.expires > now(),
            users.c.active.is_(True),
        )
    ).first()
    if not row or (row.must_change and (row.change_until or 0) <= now()):
        raise HTTPException(401, "Sitzung ungültig oder abgelaufen.")
    if row.must_change and not allow_reset:
        raise HTTPException(403, "Bitte zuerst das Passwort ändern.")
    if permission and permission not in grants(c, row.id)[1]:
        raise HTTPException(403, DENIED)
    return row

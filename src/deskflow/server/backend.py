"""Zusätzliche Authentifizierung für administrative Anfragen."""

import secrets
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import Connection, Engine, delete, insert, select, update

from deskflow.permissions import ADMIN, SYSTEM

from .forms import Change, Reset
from .schema_v1 import attempts
from .schema_v2 import approvals, credentials
from .security import authorize, digest, event, grants, hasher, lock, now, verify

IDLE = 300
MAX_AGE = 900
LIMIT = 5


def stored(c: Connection, uid: int) -> str | None:
    return c.scalar(
        select(credentials.c.password_hash).where(credentials.c.account == uid)
    )


def require_admin(c: Connection, actor: Any) -> None:
    names, rights = grants(c, actor.id)
    if ADMIN not in names or not rights.intersection(SYSTEM):
        raise HTTPException(403, "Kein Backend-Zugriff.")


def session_id(request: Request) -> str:
    return digest(request.headers["authorization"][7:])


def require_approval(c: Connection, request: Request, actor: Any) -> None:
    require_admin(c, actor)
    key = request.headers.get("X-DeskFlow-Backend", "")
    stamp = now()
    valid = c.execute(
        update(approvals)
        .where(
            approvals.c.session == session_id(request),
            approvals.c.digest == digest(key),
            approvals.c.expires > stamp,
            approvals.c.idle_until > stamp,
        )
        .values(idle_until=stamp + IDLE)
        .returning(approvals.c.session)
    ).first()
    if not valid:
        raise HTTPException(403, "Backend gesperrt.")


def ensure_distinct(c: Connection, uid: int, value: str) -> None:
    encoded = stored(c, uid)
    if encoded and verify(encoded, value):
        raise HTTPException(409, "Passwort nicht zulässig.")


def bucket(uid: int) -> str:
    return digest(f"backend/{uid}")


def authenticate(
    c: Connection, actor: Any, action: str, value: str, current: str | None
) -> bool:
    stamp = now()
    key = bucket(actor.id)
    row = c.execute(select(attempts).where(attempts.c.bucket == key)).first()
    count = row.count if row and row.until > stamp else 0
    if count >= LIMIT:
        event(c, "Backend-Anmeldung gedrosselt", actor.id)
        return False
    encoded = stored(c, actor.id)
    if action == "login":
        ok = encoded is not None and verify(encoded, value)
    elif action == "setup":
        ok = (
            encoded is None
            and verify(actor.password_hash, current or "")
            and not verify(actor.password_hash, value)
        )
    else:
        ok = (
            encoded is not None
            and verify(encoded, current or "")
            and current != value
            and not verify(actor.password_hash, value)
        )
    c.execute(delete(attempts).where(attempts.c.bucket == key))
    if not ok:
        c.execute(
            insert(attempts).values(
                bucket=key, count=count + 1, until=row.until if count else stamp + 900
            )
        )
        event(c, "Backend-Authentifizierung fehlgeschlagen", actor.id)
        return False
    if action != "login":
        save_password(c, actor.id, value)
        event(
            c,
            "Backend-Passwort eingerichtet"
            if action == "setup"
            else "Backend-Passwort geändert",
            actor.id,
        )
    event(c, "Backend-Anmeldung erfolgreich", actor.id)
    return True


def save_password(c: Connection, uid: int, value: str) -> None:
    from .schema_v1 import sessions

    c.execute(
        delete(approvals).where(
            approvals.c.session.in_(
                select(sessions.c.digest).where(sessions.c.account == uid)
            )
        )
    )
    c.execute(delete(credentials).where(credentials.c.account == uid))
    c.execute(insert(credentials).values(account=uid, password_hash=hasher.hash(value)))


def routes(db: Engine) -> APIRouter:
    router = APIRouter(prefix="/backend")

    def grant(request: Request, data: Reset, action: str) -> JSONResponse:
        with db.begin() as c:
            lock(c, "verwaltung")
            actor = authorize(c, request.headers.get("authorization", ""))
            require_admin(c, actor)
            if action == "change":
                require_approval(c, request, actor)
            if not authenticate(
                c,
                actor,
                action,
                data.password.get_secret_value(),
                data.current.get_secret_value() if isinstance(data, Change) else None,
            ):
                return JSONResponse(
                    {"detail": "Backend-Anmeldung abgelehnt."}, status_code=403
                )
            sid = session_id(request)
            c.execute(delete(approvals).where(approvals.c.session == sid))
            token = secrets.token_urlsafe(32)
            c.execute(
                insert(approvals).values(
                    session=sid,
                    digest=digest(token),
                    expires=now() + MAX_AGE,
                    idle_until=now() + IDLE,
                )
            )
            return JSONResponse(
                {"approval": token, "permissions": sorted(grants(c, actor.id)[1])}
            )

    @router.post("/setup")
    def setup(request: Request, data: Change) -> JSONResponse:
        return grant(request, data, "setup")

    @router.post("/login")
    def login(request: Request, data: Reset) -> JSONResponse:
        return grant(request, data, "login")

    @router.put("/password")
    def change(request: Request, data: Change) -> JSONResponse:
        return grant(request, data, "change")

    @router.post("/lock")
    def close(request: Request) -> dict:
        with db.begin() as c:
            lock(c, "verwaltung")
            actor = authorize(c, request.headers.get("authorization", ""))
            require_approval(c, request, actor)
            c.execute(
                delete(approvals).where(approvals.c.session == session_id(request))
            )
            event(c, "Backend gesperrt", actor.id)
        return {}

    return router

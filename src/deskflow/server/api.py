import logging
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import Connection, Engine, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from deskflow.permissions import ADMIN, BASE, CATALOG, ROLES, SYSTEM

from . import backend
from .db import database
from .forms import Account, Change, Create, Login, Profile, Reset, Rights, Settings
from .schema_v1 import accounts as users
from .schema_v1 import audit, roles, sessions, settings
from .schema_v1 import membership as links
from .security import (
    INVALID,
    assign,
    authorize,
    digest,
    event,
    hasher,
    lock,
    login,
    now,
    public,
    revoke,
    verify,
)


def error(status: int, msg: str) -> JSONResponse:
    return JSONResponse(
        {"detail": msg}, status_code=status, headers={"Cache-Control": "no-store"}
    )


def create_app(engine: Engine | None = None) -> FastAPI:
    db = engine if engine is not None else database()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api = APIRouter(prefix="/api/v1")

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error(
            422, "Eingaben prüfen. Passwörter benötigen mindestens 15 Zeichen."
        )

    @app.exception_handler(IntegrityError)
    async def duplicate(request: Request, exc: IntegrityError) -> JSONResponse:
        return error(409, "Konto konnte nicht gespeichert werden.")

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return error(503, "Datenbank vorübergehend nicht verfügbar.")

    @app.middleware("http")
    async def protect(request: Request, call_next):
        try:
            response = await call_next(request)
        except Exception:  # noqa: BLE001 - letzte Grenze vor dem ASGI-Server
            # Ausnahmetexte können Eingaben enthalten und im Serverprotokoll landen.
            logging.getLogger(__name__).error(
                "Unerwarteter Fehler bei einer API-Anfrage."
            )
            return error(500, "Anfrage konnte nicht verarbeitet werden.")
        response.headers["Cache-Control"] = "no-store"
        return response

    @contextmanager
    def access(
        request: Request,
        permission: str = "",
        change: bool = False,
        restricted: bool = False,
    ) -> Iterator:
        with db.begin() as c:
            administrative = "Einstellungen." + permission in SYSTEM
            if change or administrative:
                lock(c, "verwaltung")
            actor = authorize(
                c,
                request.headers.get("authorization", ""),
                "Einstellungen." + permission if permission else "",
                restricted,
            )
            if administrative:
                backend.require_approval(c, request, actor)
            yield c, actor

    @api.get("/status")
    def status() -> dict:
        with db.connect() as c:
            c.execute(select(users.c.id).limit(1))
        return {"status": "ok"}

    @api.post("/login")
    def sign_in(data: Login, request: Request) -> dict:
        with db.begin() as c:
            token = login(
                c,
                data.username,
                data.password.get_secret_value(),
                request.client.host if request.client else "lokal",
            )
        if not token:
            raise HTTPException(401, INVALID)
        return {"token": token}

    @api.post("/logout")
    def logout(request: Request) -> dict:
        with access(request, change=True, restricted=True) as (c, a):
            c.execute(
                delete(sessions).where(
                    sessions.c.digest == digest(request.headers["authorization"][7:])
                )
            )
            event(c, "Abmeldung", a.id)
        return {}

    @api.get("/me")
    def me(request: Request) -> dict:
        with access(request, "eigenes Profil", restricted=True) as (c, a):
            if a.must_change:
                return {"must_change": True}
            return public(c, a) | {
                "backend_configured": backend.stored(c, a.id) is not None,
                "title": c.scalar(select(settings.c.title).where(settings.c.id == 1))
                or "DeskFlow",
            }

    @api.put("/me")
    def profile(request: Request, data: Profile) -> dict:
        with access(request, "eigenes Profil", True) as (c, a):
            c.execute(
                update(users).where(users.c.id == a.id).values(**data.model_dump())
            )
            event(c, "Profil geändert", a.id)
        return {}

    @api.put("/password")
    def password(request: Request, data: Change) -> dict:
        with access(request, "Passwort ändern", True, True) as (c, a):
            old = data.current.get_secret_value()
            new = data.password.get_secret_value()
            if old == new or not verify(a.password_hash, old):
                raise HTTPException(400, "Bisheriges und neues Passwort prüfen.")
            replace_password(c, a.id, new, False, a.id)
        return {}

    @api.get("/users")
    def accounts(
        request: Request,
        q: str = "",
        active: bool | None = None,
        role: str | None = None,
    ) -> dict:
        with access(request, "Konten verwalten") as (c, _):
            stmt = select(users).order_by(users.c.username)
            if q:
                stmt = stmt.where(
                    users.c.username.icontains(q, autoescape=True)
                    | users.c.display.icontains(q, autoescape=True)
                )
            if active is not None:
                stmt = stmt.where(users.c.active == active)
            if role:
                stmt = stmt.join(links).where(links.c.role == role)
            return {"users": [public(c, r) for r in c.execute(stmt)]}

    @api.post("/users")
    def create(request: Request, data: Create) -> dict:
        with access(request, "Konten verwalten", True) as (c, a):
            uid = c.scalar(
                insert(users)
                .values(
                    **data.model_dump(exclude={"roles", "password"}),
                    password_hash=hasher.hash(data.password.get_secret_value()),
                    created=now(),
                    must_change=True,
                    change_until=now() + 86400,
                )
                .returning(users.c.id)
            )
            assign(c, uid, set(data.roles), a.id)
            event(c, "Konto erstellt", a.id, uid)
            return {"id": uid}

    @api.put("/users/{uid}")
    def edit(request: Request, uid: int, data: Account) -> dict:
        with access(request, "Konten verwalten", True) as (c, a):
            require_user(c, uid)
            c.execute(
                update(users)
                .where(users.c.id == uid)
                .values(**data.model_dump(exclude={"roles"}))
            )
            assign(c, uid, set(data.roles), a.id)
            if not c.scalar(
                select(func.count())
                .select_from(users.join(links))
                .where(
                    users.c.active.is_(True),
                    users.c.must_change.is_(False),
                    links.c.role == ADMIN,
                )
            ):
                raise HTTPException(
                    409, "Mindestens ein aktiver Systemadministrator ist erforderlich."
                )
            event(
                c, "Konto bearbeitet" if data.active else "Konto deaktiviert", a.id, uid
            )
        return {}

    @api.post("/users/{uid}/revoke")
    def revoke_user(request: Request, uid: int) -> dict:
        with access(request, "Konten verwalten", True) as (c, a):
            require_user(c, uid)
            revoke(c, uid)
            event(c, "Sitzungen widerrufen", a.id, uid)
        return {}

    @api.put("/users/{uid}/reset")
    def reset(request: Request, uid: int, data: Reset) -> dict:
        with access(request, "Konten verwalten", True) as (c, a):
            if uid == a.id:
                raise HTTPException(409, "Bitte die eigene Passwortänderung verwenden.")
            require_user(c, uid)
            replace_password(c, uid, data.password.get_secret_value(), True, a.id)
        return {}

    @api.get("/roles")
    def list_roles(request: Request) -> dict:
        with access(request, "Rollen verwalten") as (c, _):
            return {
                "roles": {
                    r.name: r.permissions
                    for r in c.execute(select(roles).order_by(roles.c.name))
                },
                "catalog": sorted(CATALOG),
                "base": sorted(BASE),
                "system": sorted(SYSTEM),
            }

    @api.put("/roles/{name}")
    def edit_role(request: Request, name: str, data: Rights) -> dict:
        with access(request, "Rollen verwalten", True) as (c, a):
            rights = set(data.permissions)
            if (
                name not in ROLES
                or name == ADMIN
                or not rights <= CATALOG - SYSTEM - BASE
            ):
                raise HTTPException(409, "Reservierte oder ungültige Berechtigung.")
            old = set(c.scalar(select(roles.c.permissions).where(roles.c.name == name)))
            c.execute(
                update(roles)
                .where(roles.c.name == name)
                .values(permissions=sorted(rights))
            )
            c.execute(
                delete(sessions).where(
                    sessions.c.account.in_(
                        select(links.c.account).where(links.c.role == name)
                    )
                )
            )
            event(
                c,
                f"{name} hinzugefügt {sorted(rights - old)}, entfernt {sorted(old - rights)}",
                a.id,
            )
        return {}

    @api.get("/settings")
    def configuration(request: Request) -> dict:
        with access(request, "Server verwalten") as (c, _):
            row = c.execute(select(settings).where(settings.c.id == 1)).first()
            return (
                {"title": row.title, "hours": row.hours}
                if row
                else {"title": "DeskFlow", "hours": 8}
            )

    @api.put("/settings")
    def configure(request: Request, data: Settings) -> dict:
        with access(request, "Server verwalten", True) as (c, a):
            authorize(
                c,
                request.headers["authorization"],
                "Einstellungen.System konfigurieren",
            )
            c.execute(delete(settings).where(settings.c.id == 1))
            c.execute(insert(settings).values(id=1, **data.model_dump()))
            c.execute(delete(sessions))
            event(
                c, f"Serverkonfiguration geändert, Sitzungsdauer {data.hours} h", a.id
            )
        return {}

    @api.get("/audit")
    def events(request: Request) -> dict:
        with access(request, "Sicherheitsprotokoll") as (c, _):
            return {
                "events": [
                    dict(row)
                    for row in c.execute(
                        select(audit).order_by(audit.c.id.desc()).limit(100)
                    ).mappings()
                ]
            }

    api.include_router(backend.routes(db))
    app.include_router(api)
    return app


def require_user(c: Connection, uid: int) -> None:
    if not c.scalar(select(users.c.id).where(users.c.id == uid)):
        raise HTTPException(404, "Konto nicht gefunden.")


def replace_password(
    c: Connection, uid: int, value: str, reset: bool, actor: int
) -> None:
    backend.ensure_distinct(c, uid, value)
    c.execute(
        update(users)
        .where(users.c.id == uid)
        .values(
            password_hash=hasher.hash(value),
            must_change=reset,
            change_until=now() + 86400 if reset else None,
        )
    )
    revoke(c, uid)
    event(c, "Passwort zurückgesetzt" if reset else "Passwort geändert", actor, uid)

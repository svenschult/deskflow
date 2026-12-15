"""Unveränderliche Tabellendefinitionen der ersten Servermigration."""

import sqlalchemy as sa
from sqlalchemy import Column as C
from sqlalchemy import Integer as I
from sqlalchemy import String as S

metadata = sa.MetaData()
settings = sa.Table(
    "system_settings",
    metadata,
    C("id", I, primary_key=True),
    C("title", S(60), nullable=False),
    C("hours", I, nullable=False),
    sa.CheckConstraint("hours BETWEEN 1 AND 8"),
)
accounts = sa.Table(
    "accounts",
    metadata,
    C("id", I, primary_key=True),
    C("username", S(64), unique=True, nullable=False),
    C("display", S(100), nullable=False),
    C("email", S(254)),
    C("password_hash", S, nullable=False),
    C("active", sa.Boolean, nullable=False),
    C("must_change", sa.Boolean, nullable=False),
    C("change_until", sa.BigInteger),
    C("created", sa.BigInteger, nullable=False),
    C("last_login", sa.BigInteger),
)
roles = sa.Table(
    "roles",
    metadata,
    C("name", S, primary_key=True),
    C("permissions", sa.JSON, nullable=False),
)
membership = sa.Table(
    "membership",
    metadata,
    C("account", sa.ForeignKey("accounts.id"), primary_key=True),
    C("role", sa.ForeignKey("roles.name"), primary_key=True),
)
sessions = sa.Table(
    "sessions",
    metadata,
    C("digest", S(64), primary_key=True),
    C("account", sa.ForeignKey("accounts.id"), nullable=False, index=True),
    C("expires", sa.BigInteger, nullable=False),
)
audit = sa.Table(
    "audit",
    metadata,
    C("id", I, primary_key=True),
    C("at", sa.BigInteger, nullable=False),
    C("actor", I),
    C("event", S, nullable=False),
    C("target", I),
)
attempts = sa.Table(
    "attempts",
    metadata,
    C("bucket", S(64), primary_key=True),
    C("until", sa.BigInteger, nullable=False),
    C("count", I, nullable=False),
)

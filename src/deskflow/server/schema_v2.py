"""Ergänzungen für die persönliche Backend-Freigabe."""

import sqlalchemy as sa

from .schema_v1 import accounts, sessions

metadata = sa.MetaData()
credentials = sa.Table(
    "backend_credentials",
    metadata,
    sa.Column(
        "account",
        sa.Integer,
        sa.ForeignKey(accounts.c.id, ondelete="CASCADE"),
        primary_key=True,
    ),
    sa.Column("password_hash", sa.String, nullable=False),
)
approvals = sa.Table(
    "backend_approvals",
    metadata,
    sa.Column(
        "session",
        sa.String(64),
        sa.ForeignKey(sessions.c.digest, ondelete="CASCADE"),
        primary_key=True,
    ),
    sa.Column("digest", sa.String(64), nullable=False),
    sa.Column("expires", sa.BigInteger, nullable=False),
    sa.Column("idle_until", sa.BigInteger, nullable=False),
)

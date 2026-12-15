"""Separate Backend-Prüfwerte und kurzlebige Freigaben."""

from alembic import op

from deskflow.server.schema_v2 import metadata

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    metadata.create_all(op.get_bind(), checkfirst=False)


def downgrade() -> None:
    raise RuntimeError("Rücknahme nur über geprüfte Sicherung.")

"""Konten, Rollen, Sitzungen und Sicherheitsereignisse."""

from alembic import op

from deskflow.permissions import ROLES
from deskflow.server.schema_v1 import metadata, roles

revision = "0001"
down_revision = None


def upgrade() -> None:
    metadata.create_all(op.get_bind(), checkfirst=False)
    op.bulk_insert(
        roles,
        [
            {"name": name, "permissions": sorted(values)}
            for name, values in ROLES.items()
        ],
    )


def downgrade() -> None:
    raise RuntimeError("Rücknahme nur über geprüfte Sicherung.")

from alembic import context

from deskflow.server.db import database
from deskflow.server.schema_v1 import metadata
from deskflow.server.schema_v2 import metadata as backend_metadata

engine = database()
try:
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=[metadata, backend_metadata])
        with context.begin_transaction():
            context.run_migrations()
finally:
    engine.dispose()

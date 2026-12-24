from alembic import context
from sqlalchemy import text

from src.core.db import make_engine
from src.core.models import Base


def migrate(connection):
    # Both jobs can start on a fresh database at the same time.
    if connection.dialect.name == "postgresql":
        connection.execute(text("SELECT pg_advisory_xact_lock(42190871)"))
    context.configure(connection=connection, target_metadata=Base.metadata)
    context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is None:
    with make_engine().begin() as connection:
        migrate(connection)
else:
    migrate(connection)

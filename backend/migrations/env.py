from alembic import context

from backend import repository
from backend.models import metadata

engine = context.config.attributes.get('engine', repository.engine)
with engine.connect() as connection:
    # Acquire the SQLite write lock before checking the revision, including DDL.
    connection.exec_driver_sql('BEGIN IMMEDIATE')
    context.configure(connection=connection, target_metadata=metadata, render_as_batch=True)
    context.run_migrations()
    connection.commit()

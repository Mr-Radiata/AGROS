from alembic import context
from database import engine
import experience
import support
import pilot_store

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=pilot_store.meta)
    with context.begin_transaction():
        context.run_migrations()

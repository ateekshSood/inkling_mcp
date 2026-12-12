from alembic import context
from sqlalchemy import create_engine

from app.database import database_url, schema

url = context.config.attributes.get("url") or database_url()
if context.is_offline_mode():
    context.configure(url=url, target_metadata=schema, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=schema)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()

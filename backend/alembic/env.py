from sqlalchemy.engine import Connection

from alembic import context
from app.core.config import get_settings
from app.core.database import Database
from app.models import Project


def migrate() -> None:
    def run(connection: Connection) -> None:
        context.configure(connection=connection, target_metadata=Project.metadata)
        with context.begin_transaction():
            context.run_migrations()

    connection = context.config.attributes.get("connection")
    if connection is not None:
        run(connection)
        return

    database = Database(get_settings())
    try:
        if context.is_offline_mode():
            context.configure(
                url=database.engine.url,
                target_metadata=Project.metadata,
                literal_binds=True,
            )
            with context.begin_transaction():
                context.run_migrations()
        else:
            database.path.parent.mkdir(parents=True, exist_ok=True)
            with database.engine.connect() as connection:
                run(connection)
    finally:
        database.close_database()


migrate()

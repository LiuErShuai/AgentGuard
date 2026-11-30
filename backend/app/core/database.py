from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from sqlite3 import Connection

from fastapi import Request
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Connection as SQLConnection
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

from app.core.config import Settings


class Base(DeclarativeBase):
    pass


MIGRATION_COMMAND = r".\.venv\Scripts\python.exe -m alembic upgrade head"


def project_schema_available(connection: SQLConnection) -> bool:
    tables_exist = {"projects", "alembic_version"}.issubset(
        inspect(connection).get_table_names()
    )
    return (
        tables_exist
        and connection.scalar(text("SELECT 1 FROM alembic_version LIMIT 1")) == 1
    )


def enable_foreign_keys(connection: Connection, _record: ConnectionPoolEntry) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON")
    finally:
        cursor.close()


class Database:
    def __init__(self, settings: Settings) -> None:
        url = make_url(settings.database_url)
        self.path = Path(url.database or "")
        self.engine = create_engine(
            url, connect_args={"check_same_thread": False}, hide_parameters=True
        )
        event.listen(self.engine, "connect", enable_foreign_keys)
        self.session_factory = sessionmaker(self.engine)

    def init_database(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.check_database()

    def check_database(self) -> None:
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()

    def close_database(self) -> None:
        self.engine.dispose()

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self.session_factory() as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise


def get_db(request: Request) -> Iterator[Session]:
    database: Database = request.app.state.database
    with database.session() as session:
        yield session

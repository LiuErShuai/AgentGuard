from collections.abc import Iterator
from unittest.mock import call, patch

import pytest
from fastapi import Request
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.application import create_app
from app.core.config import Settings
from app.core.database import Database, get_db


@pytest.fixture
def database(settings: Settings) -> Iterator[Database]:
    database = Database(settings)
    try:
        database.init_database()
        yield database
    finally:
        database.close_database()


def test_file_query_and_foreign_keys(database: Database) -> None:
    assert database.path.is_file()
    with database.engine.connect() as connection:
        assert connection.scalar(text("PRAGMA foreign_keys")) == 1
    with patch.object(
        database.engine.dialect, "do_execute", wraps=database.engine.dialect.do_execute
    ) as execute:
        database.check_database()
    assert execute.call_args.args[1] == "SELECT 1"


def test_get_db_closes_session(database: Database, settings: Settings) -> None:
    app = create_app(settings)
    app.state.database = database
    request = Request({"type": "http", "app": app})
    session = database.session_factory()
    dependency = get_db(request)
    with (
        patch.object(database, "session_factory", return_value=session),
        patch.object(session, "close", wraps=session.close) as close,
    ):
        try:
            assert next(dependency).scalar(text("SELECT 1")) == 1
        finally:
            dependency.close()
    assert close.call_args_list == [call()]
    assert not session.in_transaction()


def test_session_rolls_back_on_database_error(database: Database) -> None:
    with database.engine.begin() as connection:
        connection.execute(text("CREATE TABLE sample (value INTEGER)"))

    with pytest.raises(OperationalError), database.session() as session:
        session.execute(text("INSERT INTO sample VALUES (1)"))
        session.execute(text("SELECT * FROM missing_table"))

    with database.session() as session:
        assert session.scalar(text("SELECT COUNT(*) FROM sample")) == 0


def test_engine_releases_connections(database: Database) -> None:
    pool = database.engine.pool
    assert pool.checkedin() == 1
    database.close_database()
    assert pool.checkedin() == 0
    assert database.engine.pool is not pool

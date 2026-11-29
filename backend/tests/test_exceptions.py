from collections.abc import Iterator

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.application import create_app
from app.core.config import Settings
from app.core.exceptions import AppError


@pytest.fixture
def error_client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)

    @app.get("/example/{value}")
    def example(value: int) -> None:
        if value == 1:
            raise AppError("CONFLICT", "操作冲突", 409)
        if value == 2:
            raise HTTPException(401, "private detail", {"WWW-Authenticate": "Bearer"})
        raise RuntimeError("private detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/missing", 404, "HTTP_404"),
        ("/example/invalid", 422, "VALIDATION_ERROR"),
        ("/example/1", 409, "CONFLICT"),
        ("/example/2", 401, "HTTP_401"),
        ("/example/3", 500, "INTERNAL_ERROR"),
    ],
)
def test_error_response(
    error_client: TestClient, path: str, status: int, code: str
) -> None:
    response = error_client.get(path)
    assert response.status_code == status
    assert response.json().keys() == {"code", "message"}
    assert response.json()["code"] == code
    assert "private detail" not in response.text
    assert "Traceback" not in response.text
    if status == 401:
        assert response.headers["WWW-Authenticate"] == "Bearer"

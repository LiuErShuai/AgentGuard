from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DisconnectionError, OperationalError
from starlette.exceptions import HTTPException


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def error_response(
    status_code: int, code: str, message: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "message": message},
        headers=headers,
    )


async def app_error(_request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message)


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    try:
        message = HTTPStatus(exc.status_code).phrase
    except ValueError:
        message = "HTTP error"
    if exc.status_code >= 500:
        request.app.state.logger.error("HTTP error: %s", exc.status_code)
    return error_response(
        exc.status_code, f"HTTP_{exc.status_code}", message, exc.headers
    )


async def validation_error(
    _request: Request, _exc: RequestValidationError
) -> JSONResponse:
    return error_response(422, "VALIDATION_ERROR", "请求参数校验失败")


async def database_error(request: Request, exc: Exception) -> JSONResponse:
    request.app.state.logger.error("Database unavailable (%s)", type(exc).__name__)
    return error_response(503, "DATABASE_UNAVAILABLE", "数据库暂时不可用")


async def internal_error(request: Request, exc: Exception) -> JSONResponse:
    request.app.state.logger.error(
        "Unhandled application error (%s)", type(exc).__name__
    )
    return error_response(500, "INTERNAL_ERROR", "服务器内部错误")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(OperationalError, database_error)
    app.add_exception_handler(DisconnectionError, database_error)
    app.add_exception_handler(Exception, internal_error)

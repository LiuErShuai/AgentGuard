from typing import Literal

from pydantic import BaseModel


class ApplicationStatus(BaseModel):
    application: str
    version: str
    status: Literal["running"] = "running"


class ServiceHealth(BaseModel):
    status: Literal["healthy"] = "healthy"
    service: str


class DatabaseHealth(BaseModel):
    status: Literal["healthy"] = "healthy"
    database: Literal["SQLite"] = "SQLite"
    connected: Literal[True] = True


class ErrorResponse(BaseModel):
    code: str
    message: str

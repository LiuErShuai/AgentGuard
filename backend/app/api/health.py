from platform import python_version
from tempfile import TemporaryFile

from fastapi import APIRouter, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import project_schema_available
from app.core.exceptions import AppError
from app.llm.model_manager import MISSING_CONFIGURATION
from app.schemas.health import (
    DatabaseHealth,
    ErrorResponse,
    ReadinessHealth,
    ServiceHealth,
)

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
def service_health(request: Request) -> ServiceHealth:
    return ServiceHealth(service=f"{request.app.state.settings.app_name} Backend")


@router.get("/database", responses={503: {"model": ErrorResponse}})
def database_health(request: Request) -> DatabaseHealth:
    request.app.state.database.check_database()
    return DatabaseHealth()


def core_checks(request: Request) -> dict[str, str]:
    state = request.app.state
    try:
        with state.database.engine.connect() as connection:
            database = project_schema_available(connection)
    except (SQLAlchemyError, OSError):
        database = False
    return {
        "fastapi": "ready",
        "sqlite": "ready" if database else "unavailable",
        "tasks": "ready" if state.tasks.enabled else "unavailable",
    }


@router.get("/ready", responses={503: {"model": ReadinessHealth}})
def readiness(request: Request, response: Response) -> ReadinessHealth:
    checks = core_checks(request)
    ready = all(value == "ready" for value in checks.values())
    if not ready:
        response.status_code = 503
    return ReadinessHealth(status="ready" if ready else "unavailable", checks=checks)


@router.get("/dependencies")
def dependencies(request: Request) -> ReadinessHealth:
    state = request.app.state
    checks = core_checks(request)
    try:
        state.knowledge.store.client().heartbeat()
        checks["chroma"] = "ready"
    except Exception as error:
        state.logger.warning("Chroma health check failed (%s)", type(error).__name__)
        checks["chroma"] = "unavailable"
    try:
        directory = state.settings.agentguard_report_output_dir
        directory.mkdir(parents=True, exist_ok=True)
        with TemporaryFile(dir=directory):
            pass
        checks["report_storage"] = "ready"
    except OSError:
        checks["report_storage"] = "unavailable"
    try:
        state.llm.manager.require()
        checks["model_configuration"] = "ready"
    except AppError as error:
        checks["model_configuration"] = (
            "unconfigured" if error.code in MISSING_CONFIGURATION else "unavailable"
        )
    return ReadinessHealth(
        status="ready"
        if all(value == "ready" for value in checks.values())
        else "degraded",
        checks=checks,
    )


@router.get("/runtime")
def runtime(request: Request) -> dict[str, str]:
    state = request.app.state
    return {
        "application": state.settings.app_name,
        "version": state.settings.app_version,
        "python": python_version(),
        "agent": "ready" if state.workflows.graph is not None else "unavailable",
        "sandbox": "static_only",
    }

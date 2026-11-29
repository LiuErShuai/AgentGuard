from fastapi import APIRouter, Request

from app.schemas.health import DatabaseHealth, ErrorResponse, ServiceHealth

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
def service_health(request: Request) -> ServiceHealth:
    return ServiceHealth(service=f"{request.app.state.settings.app_name} Backend")


@router.get("/database", responses={503: {"model": ErrorResponse}})
def database_health(request: Request) -> DatabaseHealth:
    request.app.state.database.check_database()
    return DatabaseHealth()

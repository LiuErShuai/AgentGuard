from fastapi import APIRouter, Request

from app.api.health import router as health_router
from app.core.config import Settings
from app.schemas.health import ApplicationStatus

root_router = APIRouter()
api_router = APIRouter()
api_router.include_router(health_router)


@root_router.get("/", tags=["Application"])
def application_status(request: Request) -> ApplicationStatus:
    settings: Settings = request.app.state.settings
    return ApplicationStatus(
        application=settings.app_name, version=settings.app_version
    )

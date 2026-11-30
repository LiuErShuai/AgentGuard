from fastapi import APIRouter, Request

from app.api.dependencies import router as dependency_router
from app.api.git_history import router as git_history_router
from app.api.health import router as health_router
from app.api.knowledge import router as knowledge_router
from app.api.llm import router as llm_router
from app.api.projects import router as project_router
from app.api.structures import router as structure_router
from app.core.config import Settings
from app.schemas.health import ApplicationStatus

root_router = APIRouter()
api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(project_router)
api_router.include_router(git_history_router)
api_router.include_router(structure_router)
api_router.include_router(dependency_router)
api_router.include_router(knowledge_router)
api_router.include_router(llm_router)


@root_router.get("/", tags=["Application"])
def application_status(request: Request) -> ApplicationStatus:
    settings: Settings = request.app.state.settings
    return ApplicationStatus(
        application=settings.app_name, version=settings.app_version
    )

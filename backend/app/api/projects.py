from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.database import get_db, project_schema_available
from app.core.exceptions import AppError
from app.models.project import Project
from app.schemas.health import ErrorResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectQuery,
    ProjectResponse,
    ProjectStatisticsResponse,
    ProjectUpdate,
    ProjectValidationRequest,
    ProjectValidationResponse,
)
from app.services.knowledge_service import KnowledgeService
from app.services.project_service import ProjectService

router = APIRouter(
    prefix="/projects", tags=["Projects"], responses={503: {"model": ErrorResponse}}
)


def get_project_service(session: Annotated[Session, Depends(get_db)]) -> ProjectService:
    if not project_schema_available(session.connection()):
        raise AppError(
            "DATABASE_MIGRATION_REQUIRED",
            "项目表尚未迁移，请在 backend 目录运行 python -m alembic upgrade head。",
            503,
        )
    return ProjectService(session)


Service = Annotated[ProjectService, Depends(get_project_service)]
ProjectId = Annotated[int, Path(ge=1, le=2**63 - 1)]
not_found = {404: {"model": ErrorResponse}}


@router.post("/validate")
def validate(payload: ProjectValidationRequest) -> ProjectValidationResponse:
    return ProjectService.validate(payload.repository_path)


@router.post(
    "",
    status_code=201,
    response_model=ProjectResponse,
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def create(payload: ProjectCreate, service: Service) -> Project:
    return service.create(payload)


@router.get("")
def list_projects(
    query: Annotated[ProjectQuery, Query()], service: Service
) -> ProjectListResponse:
    return service.list(query)


@router.get("/statistics")
def statistics(service: Service) -> ProjectStatisticsResponse:
    return service.statistics()


@router.get("/{project_id}", response_model=ProjectResponse, responses=not_found)
def get(project_id: ProjectId, service: Service) -> Project:
    return service.get(project_id)


@router.patch("/{project_id}", response_model=ProjectResponse, responses=not_found)
def update(project_id: ProjectId, payload: ProjectUpdate, service: Service) -> Project:
    return service.update(project_id, payload)


@router.delete("/{project_id}", status_code=204, responses=not_found)
def delete(
    project_id: ProjectId,
    service: Service,
    request: Request,
    session: Annotated[Session, Depends(get_db)],
) -> Response:
    runtime = request.app.state.knowledge
    with runtime.guard:
        if inspect(session.connection()).has_table("knowledge_bases"):
            KnowledgeService(session, runtime).clear_project(project_id)
        service.delete(project_id)
    return Response(status_code=204)


@router.post(
    "/{project_id}/refresh", response_model=ProjectResponse, responses=not_found
)
def refresh(project_id: ProjectId, service: Service) -> Project:
    return service.refresh(project_id)

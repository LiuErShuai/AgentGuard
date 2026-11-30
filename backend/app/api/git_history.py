from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.database import get_db, project_schema_available
from app.core.exceptions import AppError
from app.schemas.git_history import (
    BranchResponse,
    ChangedFileDetail,
    ChangedFilePage,
    CommitListResponse,
    CommitQuery,
    CommitResponse,
    ComparisonCreate,
    ComparisonPage,
    ComparisonResponse,
    FileQuery,
    PageQuery,
    ParentsResponse,
)
from app.services.git_history import GitHistoryService

router = APIRouter(tags=["Git history"])
EntityId = Annotated[int, Path(ge=1, le=2**63 - 1)]
Reference = Annotated[str, Path(min_length=1, max_length=255)]


def history_service(
    request: Request, session: Annotated[Session, Depends(get_db)]
) -> GitHistoryService:
    conn = session.connection()
    if not project_schema_available(conn) or not {
        "commits",
        "change_comparisons",
        "change_files",
    }.issubset(inspect(conn).get_table_names()):
        raise AppError(
            "DATABASE_MIGRATION_REQUIRED",
            "请在 backend 目录运行 python -m alembic upgrade head。",
            503,
        )
    return GitHistoryService(session, request.app.state.settings)


Service = Annotated[GitHistoryService, Depends(history_service)]


@router.get("/projects/{project_id}/branches")
def branches(project_id: EntityId, service: Service) -> BranchResponse:
    return service.branches(project_id)


@router.get("/projects/{project_id}/commits")
def commits(
    project_id: EntityId, query: Annotated[CommitQuery, Query()], service: Service
) -> CommitListResponse:
    return service.commits(project_id, query)


@router.get("/projects/{project_id}/commits/{sha}/parents")
def parents(project_id: EntityId, sha: Reference, service: Service) -> ParentsResponse:
    return service.parents(project_id, sha)


@router.get("/projects/{project_id}/commits/{sha}")
def commit(project_id: EntityId, sha: Reference, service: Service) -> CommitResponse:
    return service.commit(project_id, sha)


@router.post("/projects/{project_id}/comparisons", status_code=201)
def create_comparison(
    project_id: EntityId, payload: ComparisonCreate, service: Service
) -> ComparisonResponse:
    return service.create(project_id, payload)


@router.get("/projects/{project_id}/comparisons")
def project_history(
    project_id: EntityId, query: Annotated[PageQuery, Query()], service: Service
) -> ComparisonPage:
    return service.history(query, project_id)


@router.get("/comparisons")
def history(
    query: Annotated[PageQuery, Query()],
    service: Service,
    project_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
) -> ComparisonPage:
    return service.history(query, project_id)


@router.get("/comparisons/{comparison_id}")
def comparison(comparison_id: EntityId, service: Service) -> ComparisonResponse:
    return service.comparison_detail(comparison_id)


@router.get("/comparisons/{comparison_id}/files")
def files(
    comparison_id: EntityId, query: Annotated[FileQuery, Query()], service: Service
) -> ChangedFilePage:
    return service.files(comparison_id, query)


@router.get("/comparisons/{comparison_id}/files/{file_id}")
def file(
    comparison_id: EntityId, file_id: EntityId, service: Service
) -> ChangedFileDetail:
    return service.file(comparison_id, file_id)


@router.delete("/comparisons/{comparison_id}", status_code=204)
def delete(comparison_id: EntityId, service: Service) -> Response:
    service.delete(comparison_id)
    return Response(status_code=204)

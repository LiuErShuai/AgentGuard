from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.api.git_history import EntityId
from app.core.database import get_db
from app.core.exceptions import AppError
from app.schemas.git_history import PageQuery
from app.schemas.structure import (
    AnalysisSummary,
    ChangesQuery,
    DetailQuery,
    FileQuery,
    Page,
)
from app.services.structure_service import StructureService

router = APIRouter(tags=["Code structure"])


def structure_service(
    request: Request, session: Annotated[Session, Depends(get_db)]
) -> StructureService:
    if not {"structure_analyses", "code_symbols", "symbol_changes"}.issubset(
        inspect(session.connection()).get_table_names()
    ):
        raise AppError(
            "DATABASE_MIGRATION_REQUIRED",
            "请在 backend 目录运行 python -m alembic upgrade head。",
            503,
        )
    return StructureService(session, request.app.state.settings)


Service = Annotated[StructureService, Depends(structure_service)]


@router.post("/comparisons/{comparison_id}/structure-analyses", status_code=201)
def create(comparison_id: EntityId, service: Service) -> AnalysisSummary:
    return service.create(comparison_id)


@router.get("/comparisons/{comparison_id}/structure-analyses")
def comparison_history(
    comparison_id: EntityId, query: Annotated[PageQuery, Query()], service: Service
) -> Page:
    return service.repo.list_analyses(query, comparison_id)


@router.get("/comparisons/{comparison_id}/structure-availability")
def availability(comparison_id: EntityId, service: Service) -> dict[str, int | bool]:
    return service.availability(comparison_id)


@router.get("/structure-analyses")
def recent(query: Annotated[PageQuery, Query()], service: Service) -> Page:
    return service.repo.list_analyses(query)


@router.get("/structure-analyses/{analysis_id}")
def detail(analysis_id: EntityId, service: Service) -> AnalysisSummary:
    return service.repo.detail(analysis_id)


@router.get("/structure-analyses/{analysis_id}/files")
def files(
    analysis_id: EntityId, query: Annotated[FileQuery, Query()], service: Service
) -> Page:
    return service.repo.files(analysis_id, query)


@router.get("/structure-analyses/{analysis_id}/symbols")
def symbols(
    analysis_id: EntityId, query: Annotated[DetailQuery, Query()], service: Service
) -> Page:
    return service.repo.symbols(analysis_id, query)


@router.get("/structure-analyses/{analysis_id}/files/{file_id}")
def file(analysis_id: EntityId, file_id: EntityId, service: Service) -> dict:
    return service.repo.file(analysis_id, file_id)


@router.get("/structure-analyses/{analysis_id}/symbols/{symbol_id}")
def symbol(analysis_id: EntityId, symbol_id: EntityId, service: Service) -> dict:
    return service.repo.symbol(analysis_id, symbol_id)


@router.get("/structure-analyses/{analysis_id}/changes")
def changes(
    analysis_id: EntityId, query: Annotated[ChangesQuery, Query()], service: Service
) -> Page:
    return service.repo.changes(analysis_id, query)


@router.get("/structure-analyses/{analysis_id}/changes/{change_id}")
def change(analysis_id: EntityId, change_id: EntityId, service: Service) -> dict:
    return service.repo.change(analysis_id, change_id)


@router.get("/structure-analyses/{analysis_id}/imports")
def imports(
    analysis_id: EntityId, query: Annotated[DetailQuery, Query()], service: Service
) -> Page:
    return service.repo.references(analysis_id, query, "imports")


@router.get("/structure-analyses/{analysis_id}/calls")
def calls(
    analysis_id: EntityId, query: Annotated[DetailQuery, Query()], service: Service
) -> Page:
    return service.repo.references(analysis_id, query, "calls")


@router.delete("/structure-analyses/{analysis_id}", status_code=204)
def delete(analysis_id: EntityId, service: Service) -> Response:
    service.delete(analysis_id)
    return Response(status_code=204)

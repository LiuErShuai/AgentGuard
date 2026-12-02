from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import Field
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.api.git_history import EntityId
from app.core.database import get_db
from app.core.exceptions import AppError
from app.repositories.dependency_repository import DependencyRepository, pack_node
from app.schemas.dependency import (
    DependencyCreate,
    DependencySummary,
    GraphQuery,
    ImpactQuery,
    NodeKey,
    PathQuery,
    Side,
)
from app.schemas.git_history import PageQuery
from app.schemas.structure import Page
from app.services.dependency_service import DependencyService
from app.services.impact_service import ImpactService

router = APIRouter(tags=["Dependencies and static impact"])
RESOURCE = "/dependency-analyses/{analysis_id}"


def ready(
    request: Request, session: Annotated[Session, Depends(get_db)]
) -> DependencyRepository:
    if not inspect(session.connection()).has_table("dependency_analyses"):
        raise AppError(
            "DATABASE_MIGRATION_REQUIRED",
            "请在 backend 目录运行 python -m alembic upgrade head。",
            503,
        )
    return DependencyRepository(
        session, request.app.state.settings.agentguard_graph_max_response_nodes
    )


Repository = Annotated[DependencyRepository, Depends(ready)]
PageParams = Annotated[PageQuery, Query()]
GraphParams = Annotated[GraphQuery, Query()]


class ProjectHistoryQuery(PageQuery):
    project_id: int | None = Field(default=None, ge=1, le=2**63 - 1)


HistoryParams = Annotated[ProjectHistoryQuery, Query()]


def analysis_service(request: Request, repo: Repository) -> ImpactService:
    return ImpactService(repo.session, request.app.state.settings, repo)


Impact = Annotated[ImpactService, Depends(analysis_service)]


@router.post("/structure-analyses/{structure_id}/dependency-analyses", status_code=201)
def create(
    structure_id: EntityId,
    request: Request,
    repo: Repository,
    options: DependencyCreate | None = None,
) -> DependencySummary:
    service = DependencyService(repo.session, request.app.state.settings)
    row = service.create(
        structure_id, options or DependencyCreate(), request.app.state.graph_slots
    )
    return repo.summary(row)


@router.get("/structure-analyses/{structure_id}/dependency-analyses")
def structure_history(
    structure_id: EntityId, repo: Repository, query: PageParams
) -> Page[DependencySummary]:
    return repo.history(query, structure_id=structure_id)


@router.get("/comparisons/{comparison_id}/dependency-analyses")
def comparison_history(
    comparison_id: EntityId, repo: Repository, query: PageParams
) -> Page[DependencySummary]:
    from app.models.git_history import ComparisonRecord

    if not repo.session.get(ComparisonRecord, comparison_id):
        raise AppError("COMPARISON_NOT_FOUND", "找不到该 Git 比较。", 404)
    return repo.history(query, comparison_id=comparison_id)


@router.get("/dependency-analyses")
def recent(repo: Repository, query: HistoryParams) -> Page[DependencySummary]:
    return repo.history(query, project_id=query.project_id)


@router.get("/dependency-impacts")
def recent_impacts(repo: Repository, query: HistoryParams) -> Page[dict]:
    return repo.impact_history(query, project_id=query.project_id)


@router.get(RESOURCE)
def detail(analysis_id: EntityId, repo: Repository) -> DependencySummary:
    return repo.summary(repo.find(analysis_id))


@router.get(RESOURCE + "/graph")
def graph(analysis_id: EntityId, repo: Repository, query: GraphParams) -> dict:
    row = repo.find(analysis_id)
    return {**repo.subgraph(row.id, query), "warnings": row.warnings}


@router.get(RESOURCE + "/nodes")
def nodes(analysis_id: EntityId, repo: Repository, query: GraphParams) -> Page[dict]:
    return repo.list_nodes(repo.find(analysis_id).id, query)


@router.get(RESOURCE + "/edges")
def edges(analysis_id: EntityId, repo: Repository, query: GraphParams) -> Page[dict]:
    return repo.list_edges(repo.find(analysis_id).id, query)


@router.get(RESOURCE + "/statistics")
def statistics(analysis_id: EntityId, repo: Repository) -> dict:
    return repo.find(analysis_id).graph_statistics


@router.get(RESOURCE + "/cycles")
def cycles(analysis_id: EntityId, service: Impact, query: GraphParams) -> dict:
    return service.cycles(analysis_id, query)


@router.get(RESOURCE + "/nodes/{node_key}")
def node_detail(
    analysis_id: EntityId, node_key: NodeKey, repo: Repository, side: Side = "target"
) -> dict:
    return pack_node(repo.node(repo.find(analysis_id).id, side, node_key))


@router.get(RESOURCE + "/nodes/{node_key}/dependencies")
def dependencies(
    analysis_id: EntityId, node_key: NodeKey, repo: Repository, query: GraphParams
) -> dict:
    return repo.neighborhood(repo.find(analysis_id).id, node_key, False, query)


@router.get(RESOURCE + "/nodes/{node_key}/dependents")
def dependents(
    analysis_id: EntityId, node_key: NodeKey, repo: Repository, query: GraphParams
) -> dict:
    return repo.neighborhood(repo.find(analysis_id).id, node_key, True, query)


@router.post(RESOURCE + "/impact/direct")
def direct_impact(analysis_id: EntityId, query: ImpactQuery, service: Impact) -> dict:
    return service.analyze(analysis_id, query, direct=True)


@router.post(RESOURCE + "/impact/transitive")
def transitive_impact(
    analysis_id: EntityId, query: ImpactQuery, service: Impact
) -> dict:
    return service.analyze(analysis_id, query, direct=False)


@router.post(RESOURCE + "/paths")
def paths(analysis_id: EntityId, query: PathQuery, service: Impact) -> dict:
    return service.paths(analysis_id, query)


@router.get(RESOURCE + "/change-impact")
def change_impact(analysis_id: EntityId, repo: Repository) -> dict:
    row = repo.find(analysis_id)
    return {**repo.result(row.id), "warnings": row.warnings}


@router.get(RESOURCE + "/impacts")
def impact_history(
    analysis_id: EntityId, repo: Repository, query: PageParams
) -> Page[dict]:
    return repo.impact_history(query, repo.find(analysis_id).id)


@router.get(RESOURCE + "/impacts/{impact_id}")
def impact_detail(analysis_id: EntityId, impact_id: EntityId, repo: Repository) -> dict:
    row = repo.find(analysis_id)
    return {**repo.result(row.id, impact_id), "warnings": row.warnings}


@router.delete(RESOURCE, status_code=204)
def delete(analysis_id: EntityId, repo: Repository) -> Response:
    repo.session.delete(repo.find(analysis_id))
    repo.session.commit()
    return Response(status_code=204)

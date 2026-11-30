from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.api.git_history import EntityId
from app.core.database import get_db
from app.core.exceptions import AppError
from app.knowledge.retrieval import retrieve
from app.schemas.git_history import PageQuery
from app.schemas.knowledge import (
    SHA,
    DocumentQuery,
    DocumentResponse,
    IndexRequest,
    JobResponse,
    KnowledgeCreate,
    KnowledgeQuery,
    KnowledgeResponse,
    KnowledgeUpdate,
    SearchRequest,
)
from app.schemas.structure import Page
from app.services.knowledge_service import KnowledgeService

router = APIRouter(tags=["Project knowledge"])
KB = "/knowledge-bases"
RESOURCE = KB + "/{kb_id}"
JOB = "/knowledge-index-jobs/{job_id}"


def service(request: Request, session: Annotated[Session, Depends(get_db)]):
    if not inspect(session.connection()).has_table("knowledge_bases"):
        raise AppError("DATABASE_MIGRATION_REQUIRED", "请迁移数据库后使用知识库。", 503)
    return KnowledgeService(session, request.app.state.knowledge)


Service = Annotated[KnowledgeService, Depends(service)]


@router.post(KB, status_code=201, response_model=KnowledgeResponse)
def create(payload: KnowledgeCreate, service: Service):
    return service.create(payload)


@router.get(KB, response_model=Page[KnowledgeResponse])
def list_bases(query: Annotated[KnowledgeQuery, Query()], service: Service):
    return service.list(query)


@router.get(RESOURCE, response_model=KnowledgeResponse)
def detail(kb_id: EntityId, service: Service):
    return service.get(kb_id, allow_deleting=True)


@router.patch(RESOURCE, response_model=KnowledgeResponse)
def update(kb_id: EntityId, payload: KnowledgeUpdate, service: Service):
    return service.update(kb_id, payload)


@router.delete(RESOURCE, status_code=204)
def delete(kb_id: EntityId, service: Service):
    service.delete(kb_id)
    return Response(status_code=204)


@router.get(RESOURCE + "/statistics")
def stats(kb_id: EntityId, service: Service, commit_sha: SHA | None = None):
    return service.stats(kb_id, commit_sha)


@router.get(RESOURCE + "/documents", response_model=Page[DocumentResponse])
def documents(
    kb_id: EntityId, query: Annotated[DocumentQuery, Query()], service: Service
):
    return service.documents(kb_id, query)


@router.get(RESOURCE + "/documents/{doc_id}", response_model=DocumentResponse)
def document(kb_id: EntityId, doc_id: EntityId, service: Service):
    return service.document(kb_id, doc_id)


@router.delete(RESOURCE + "/documents/{doc_id}", status_code=204)
def delete_document(kb_id: EntityId, doc_id: EntityId, service: Service):
    service.delete_document(kb_id, doc_id)
    return Response(status_code=204)


@router.get(RESOURCE + "/documents/{doc_id}/chunks/{chunk_id}")
def evidence(
    kb_id: EntityId,
    doc_id: EntityId,
    chunk_id: Annotated[str, Path(pattern=r"^[0-9a-f]{64}$")],
    service: Service,
):
    return service.evidence(kb_id, doc_id, chunk_id)


@router.post(RESOURCE + "/index", status_code=202, response_model=JobResponse)
def start(kb_id: EntityId, payload: IndexRequest, service: Service):
    return service.start(kb_id, {**payload.model_dump(), "force": False})


@router.post(RESOURCE + "/rebuild", status_code=202, response_model=JobResponse)
def rebuild(kb_id: EntityId, payload: IndexRequest, service: Service):
    return service.start(kb_id, {**payload.model_dump(), "force": True})


@router.get(RESOURCE + "/index-jobs", response_model=Page[JobResponse])
def jobs(kb_id: EntityId, query: Annotated[PageQuery, Query()], service: Service):
    return service.jobs(kb_id, query)


@router.get(JOB, response_model=JobResponse)
@router.get(JOB + "/statistics", response_model=JobResponse)
def job(job_id: EntityId, service: Service):
    return service.job(job_id)


@router.post(JOB + "/cancel", response_model=JobResponse)
def cancel(job_id: EntityId, service: Service):
    return service.cancel(job_id)


@router.post(JOB + "/retry", status_code=202, response_model=JobResponse)
def retry(job_id: EntityId, service: Service, allow_external: bool = False):
    return service.retry(job_id, allow_external)


@router.post(RESOURCE + "/search")
def search(kb_id: EntityId, payload: SearchRequest, service: Service):
    return retrieve(
        service.session,
        service.runtime.store,
        service.runtime.settings,
        service.get(kb_id),
        payload,
    )

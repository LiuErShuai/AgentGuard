from contextlib import aclosing
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.api.git_history import EntityId
from app.core.database import get_db
from app.core.exceptions import AppError
from app.llm.prompts import PromptRegistry, preview, prompt_data
from app.llm.service import LLMService
from app.llm.tools import json_text, resolve_scope
from app.models.llm import LLMCallLog, ToolExecutionLog
from app.schemas.llm import (
    CallLogResponse,
    CallQuery,
    CallResponse,
    ChatRequest,
    Scope,
    StructuredRequest,
)

router = APIRouter(prefix="/llm", tags=["Language model"])


def runtime(request: Request) -> LLMService:
    return request.app.state.llm


def session_ready(session: Annotated[Session, Depends(get_db)]) -> Session:
    if not inspect(session.connection()).has_table("llm_call_logs"):
        raise AppError("DATABASE_MIGRATION_REQUIRED", "请先执行数据库迁移。", 503)
    return session


SessionReady = Annotated[Session, Depends(session_ready)]
Runtime = Annotated[LLMService, Depends(runtime)]


@router.get("/health")
async def health(service: Runtime, probe: bool = False):
    return await service.manager.health(probe)


@router.get("/models")
def models(service: Runtime):
    data = service.manager.metadata()
    return {"items": [data] if data["model"] else []}


async def invoke(service, payload, mode):
    async with aclosing(service.events(payload, mode)) as events:
        async for event, data in events:
            if event == "error":
                raise AppError(data["code"], data["message"], data["status_code"])
            if event == "done":
                return data
    raise AppError("LLM_EMPTY_RESPONSE", "模型未返回结果。", 502)


@router.post("/chat", response_model=CallResponse)
async def chat(payload: ChatRequest, service: Runtime):
    return await invoke(service, payload, "chat")


@router.post("/structured", response_model=CallResponse)
async def structured(payload: StructuredRequest, service: Runtime):
    return await invoke(service, payload, "structured")


@router.post("/tool-calling/run", response_model=CallResponse)
async def tool_calling(payload: ChatRequest, service: Runtime):
    return await invoke(service, payload, "tools")


@router.post("/chat/stream")
async def stream(payload: ChatRequest, service: Runtime):
    async def events():
        async with aclosing(service.events(payload, stream=True)) as generator:
            async for event, data in generator:
                yield f"event: {event}\ndata: {json_text(data)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/tools")
def tools(service: Runtime):
    return {"items": [rule.public() for rule in service.registry.rules.values()]}


@router.get("/tools/{name}")
def tool_detail(name: str, service: Runtime):
    return service.registry.get(name).public()


class ToolValidation(BaseModel):
    arguments: dict = Field(max_length=15)
    scope: Scope | None = None


@router.post("/tools/{name}/validate")
def validate_tool(
    name: str, payload: ToolValidation, service: Runtime, session: SessionReady
):
    scope = resolve_scope(session, payload.scope) if payload.scope else None
    rule, _ = service.registry.validate(name, payload.arguments, scope)
    return {"valid": True, "name": rule.name}


@router.get("/prompts")
def prompts(session: SessionReady):
    items = {}
    for item in PromptRegistry(session).list():
        items.setdefault(item.prompt_id, prompt_data(item))
    return {"items": list(items.values())}


@router.get("/prompts/{slug}")
def prompt(
    slug: str, session: SessionReady, version: Annotated[int | None, Query(ge=1)] = None
):
    return prompt_data(PromptRegistry(session).get(slug, version))


@router.get("/prompts/{slug}/versions")
def versions(slug: str, session: SessionReady):
    registry = PromptRegistry(session)
    registry.get(slug)
    return {"items": [prompt_data(row) for row in registry.list(slug)]}


class PreviewRequest(BaseModel):
    variables: dict[str, str] = Field(max_length=12)
    version: int | None = Field(default=None, ge=1)


@router.post("/prompts/{slug}/preview")
def preview_prompt(
    slug: str, payload: PreviewRequest, service: Runtime, session: SessionReady
):
    if (
        sum(map(len, payload.variables.values()))
        > service.settings.agentguard_llm_max_context_chars
    ):
        raise AppError("LLM_CONTEXT_LIMIT", "模板变量超出长度上限。", 422)
    for item in payload.variables.values():
        service.guard_text(item)
    row = PromptRegistry(session).get(slug, payload.version)
    return {"messages": preview(PromptRegistry.render(row, payload.variables))}


def call_record(row: LLMCallLog) -> dict:
    return CallLogResponse.model_validate(row).model_dump(mode="json")


@router.get("/calls")
def calls(query: Annotated[CallQuery, Query()], session: SessionReady):
    log = LLMCallLog
    stmt = select(log)
    if query.status:
        stmt = stmt.where(log.status == query.status)
    if query.project_id:
        stmt = stmt.where(log.project_id == query.project_id)
    total = session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = list(
        session.scalars(
            stmt.order_by(log.id.desc())
            .offset(
                (query.page - 1) * query.page_size,
            )
            .limit(query.page_size)
        )
    )
    audit = ToolExecutionLog
    counts = dict(
        session.execute(
            select(audit.request_id, func.count())
            .where(
                audit.request_id.in_([row.request_id for row in rows]),
            )
            .group_by(audit.request_id)
        ).all()
    )
    return {
        "items": [
            {**call_record(row), "tool_count": counts.get(row.request_id, 0)}
            for row in rows
        ],
        "total": total,
        "page": query.page,
        "page_size": query.page_size,
    }


@router.get("/calls/{call_id}")
def call_detail(call_id: EntityId, session: SessionReady):
    row = session.get(LLMCallLog, call_id)
    if not row:
        raise AppError("LLM_CALL_NOT_FOUND", "未找到此模型调用记录。", 404)
    log = ToolExecutionLog
    details = session.scalars(
        select(log).where(log.request_id == row.request_id).order_by(log.id)
    ).all()
    return {
        **call_record(row),
        "usage": row.usage,
        "tools": [
            {
                "id": item.tool_call_id,
                "name": item.tool_name,
                "permission": item.permission,
                "status": item.status,
                "duration_ms": item.duration_ms,
                "error_type": item.error_type,
            }
            for item in details
        ],
    }


@router.get("/usage")
def usage(session: SessionReady, project_id: Annotated[int | None, Query(ge=1)] = None):
    log = LLMCallLog
    stmt = select(
        func.count(),
        func.count(log.total_tokens),
        func.sum(log.input_tokens),
        func.sum(log.output_tokens),
        func.sum(log.total_tokens),
        func.sum(log.estimated_cost),
    )
    if project_id:
        stmt = stmt.where(log.project_id == project_id)
    count, known, input_, output, total, cost = session.execute(
        stmt.select_from(log)
    ).one()
    return {
        "calls": count,
        "known_usage_calls": known,
        "input_tokens": input_,
        "output_tokens": output,
        "total_tokens": total,
        "estimated_cost": cost,
    }

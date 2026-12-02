import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select

from app.agents.schemas import ResumeRequest, WorkflowRequest
from app.agents.service import (
    TERMINAL,
    WorkflowService,
    event_data,
    execution_data,
    owner_digest,
    run_data,
)
from app.llm.tools import json_text
from app.models.workflow import (
    AgentExecution,
    AgentFinding,
    WorkflowEvent,
    WorkflowEvidence,
    WorkflowRun,
)

router = APIRouter(tags=["Agent workflows"])
BASE = "/agent-workflows"


def get_workflow_service(request: Request) -> WorkflowService:
    return request.app.state.workflows


Runtime = Annotated[WorkflowService, Depends(get_workflow_service)]
Owner = Annotated[
    str, Header(alias="X-AgentGuard-Workflow-Owner", pattern=r"^[a-f0-9]{64}$")
]
Page = Annotated[int, Query(ge=1, le=100000)]
Size = Annotated[int, Query(ge=1, le=100)]
Cursor = Annotated[int, Query(ge=0, le=2**63 - 1)]


@router.get("/agents")
async def list_agents(service: Runtime):
    return {"items": service.registry.list()}


@router.get("/agents/{name}")
async def agent_detail(name: str, service: Runtime):
    return {
        **service.registry.get(name).public(),
        "enabled": service.registry.enabled(name),
    }


@router.get("/agents/{name}/status")
async def agent_status(name: str, service: Runtime):
    agent = service.registry.get(name)
    return {
        "name": agent.name,
        "enabled": service.registry.enabled(name),
        "workflow_ready": service.graph is not None,
    }


@router.post(BASE + "/change-safety/run", status_code=202)
async def start(payload: WorkflowRequest, service: Runtime, owner: Owner):
    return service.start(payload, owner)


@router.get(BASE)
async def list_runs(
    service: Runtime,
    owner: Owner,
    page: Page = 1,
    page_size: Size = 20,
    project_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
):
    condition = WorkflowRun.owner_hash == owner_digest(owner)
    if project_id is not None:
        condition &= WorkflowRun.project_id == project_id
    with service.database.session() as session:
        service.ready()
        items = session.scalars(
            select(WorkflowRun)
            .where(condition)
            .order_by(WorkflowRun.created_at.desc(), WorkflowRun.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        totals = dict(
            session.execute(
                select(WorkflowRun.status, func.count())
                .where(condition)
                .group_by(WorkflowRun.status)
            ).all()
        )
        return {
            "items": [run_data(item) for item in items],
            "total": sum(totals.values()),
            "counts": totals,
        }


@router.get(BASE + "/{run_id}")
async def run_detail(run_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        service.ready()
        row = service.owned(session, str(run_id), owner)
        return {**run_data(row), "scope": row.scope, "report": row.report}


@router.get(BASE + "/{run_id}/status")
async def run_status(run_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        service.ready()
        return run_data(service.owned(session, str(run_id), owner))


@router.get(BASE + "/{run_id}/agents")
async def executions(run_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        service.ready()
        row = service.owned(session, str(run_id), owner)
        values = list(
            session.scalars(
                select(AgentExecution)
                .where(AgentExecution.run_id == row.id)
                .order_by(AgentExecution.id)
            )
        )
        items = [execution_data(item) for item in values]
    usage = {}
    for key in ("input_tokens", "output_tokens", "total_tokens"):
        seen = [(item["usage"] or {}).get(key) for item in items]
        usage[key] = (
            sum(value for value in seen if value is not None)
            if any(value is not None for value in seen)
            else None
        )
    return {"items": items, "usage": usage}


def report_items(service, run_id, owner, model, field, page, page_size):
    with service.database.session() as session:
        service.ready()
        service.owned(session, str(run_id), owner)
        query = select(model).where(model.run_id == str(run_id))
        items = session.scalars(
            query.order_by(model.id).offset((page - 1) * page_size).limit(page_size)
        )
        return {
            "items": [getattr(item, field) for item in items],
            "total": session.scalar(select(func.count()).select_from(query.subquery())),
        }


@router.get(BASE + "/{run_id}/findings")
async def findings(
    run_id: UUID, service: Runtime, owner: Owner, page: Page = 1, page_size: Size = 30
):
    return report_items(
        service, run_id, owner, AgentFinding, "finding", page, page_size
    )


@router.get(BASE + "/{run_id}/evidence")
async def evidence(
    run_id: UUID, service: Runtime, owner: Owner, page: Page = 1, page_size: Size = 30
):
    return report_items(
        service, run_id, owner, WorkflowEvidence, "evidence", page, page_size
    )


def read_events(service, run_id, owner, after, page_size):
    with service.database.session() as session:
        service.ready()
        row = service.owned(session, run_id, owner)
        result = session.scalars(
            select(WorkflowEvent)
            .where(WorkflowEvent.run_id == row.id, WorkflowEvent.id > after)
            .order_by(WorkflowEvent.id)
            .limit(page_size)
        )
        return [event_data(item, row.project_id) for item in result], row.status


@router.get(BASE + "/{run_id}/events")
async def events(
    run_id: UUID,
    service: Runtime,
    owner: Owner,
    after: Cursor = 0,
    page_size: Size = 60,
):
    result, status = read_events(service, str(run_id), owner, after, page_size)
    return {"items": result, "status": status}


def event_stream(service, run_id, owner, after=0):
    async def generate():
        cursor = after
        ticks = 0
        yield ": connected\n\n"
        while True:
            try:
                events, status = read_events(service, run_id, owner, cursor, 100)
            except Exception:
                return
            for item in events:
                cursor = item["event_id"]
                yield (
                    f"id: {cursor}\nevent: {item['event_type']}\n"
                    f"data: {json_text(item)}\n\n"
                )
            if len(events) == 100:
                continue
            if status in TERMINAL or status == "PAUSED":
                return
            ticks += 1
            if ticks % 20 == 0:
                yield ": keep-alive\n\n"
            await asyncio.sleep(0.35)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get(BASE + "/{run_id}/stream")
async def stream(run_id: UUID, service: Runtime, owner: Owner, after: Cursor = 0):
    read_events(service, str(run_id), owner, after, 1)
    return event_stream(service, str(run_id), owner, after)


@router.post(BASE + "/change-safety/run/stream")
async def start_stream(payload: WorkflowRequest, service: Runtime, owner: Owner):
    run = service.start(payload, owner)
    return event_stream(service, run["id"], owner)


@router.get(BASE + "/{run_id}/checkpoints")
async def checkpoints(run_id: UUID, service: Runtime, owner: Owner, limit: Size = 20):
    with service.database.session() as session:
        service.ready()
        service.owned(session, str(run_id), owner)
    history = []
    async for snapshot in service.graph.aget_state_history(
        service.config(str(run_id)), limit=limit
    ):
        history.append(
            {
                "checkpoint_id": snapshot.config["configurable"]["checkpoint_id"],
                "step": (snapshot.metadata or {}).get("step"),
                "created_at": snapshot.created_at,
                "next": snapshot.next,
                "interrupted": bool(snapshot.interrupts),
            }
        )
    return {"items": history}


@router.post(BASE + "/{run_id}/resume", status_code=202)
async def resume(run_id: UUID, payload: ResumeRequest, service: Runtime, owner: Owner):
    await service.resume(str(run_id), owner, payload)
    return {"accepted": True}


@router.post(BASE + "/{run_id}/cancel")
async def cancel(run_id: UUID, service: Runtime, owner: Owner):
    service.ready()
    await service.cancel(str(run_id), owner)
    return {"status": "CANCELLED"}

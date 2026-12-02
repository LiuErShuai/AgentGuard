import asyncio
import json
from collections import Counter
from datetime import UTC
from time import monotonic
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import Integer, cast, func, select

from app.agents.service import owner_digest
from app.api.approvals import Actor
from app.api.workflows import Cursor, Owner, Page, Size
from app.core.exceptions import AppError
from app.models.llm import LLMCallLog
from app.models.task import (
    ComparisonTestPlan,
    TaskAttempt,
    TaskDependency,
    TaskEvent,
    TaskLog,
    TaskRecord,
)
from app.models.workflow import AgentExecution
from app.tasks.repository import ACTIVE, TERMINAL, event_data, summary, utc
from app.tasks.scheduler import TaskScheduler
from app.tasks.schemas import TaskFilters, TaskInput

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def runtime(request: Request):
    value = request.app.state.tasks
    value.ready()
    return value


Tasks = Annotated[TaskScheduler, Depends(runtime)]
LastEvent = Annotated[int | None, Header(alias="Last-Event-ID", ge=0, le=2**63 - 1)]


@router.post("", status_code=202)
async def create(
    payload: TaskInput, scheduler: Tasks, actor: Actor, owner: Owner, request: Request
):
    item = await asyncio.to_thread(
        scheduler.create, payload, actor, owner_digest(owner)
    )
    scheduler.wake.set()
    prefix = request.app.state.settings.api_prefix
    return {
        **item,
        "status_url": f"{prefix}/tasks/{item['task_id']}",
    }


@router.get("/types")
def types(scheduler: Tasks, actor: Actor):
    return {
        "items": [
            {
                "task_type": handler.task_type,
                "resource": handler.resource,
                "attached": handler.attached,
                "supports_running_cancellation": handler.cancellable,
                "supports_business_cancellation": handler.stop is not None,
                "retry": handler.replay_safe,
                "parameters": handler.schema.model_json_schema(),
            }
            for handler in scheduler.registry.handlers.values()
        ]
    }


@router.get("")
def list_tasks(
    scheduler: Tasks, actor: Actor, filters: Annotated[TaskFilters, Query()]
):
    page, page_size = filters.page, filters.page_size
    query = select(TaskRecord).where(scheduler.repo.visibility(actor))
    for key in ("project_id", "task_type", "status", "parent_task_id", "priority"):
        value = getattr(filters, key)
        if value is not None:
            value = (
                int(value[-1])
                if key == "priority"
                else str(value)
                if key == "parent_task_id"
                else value
            )
            query = query.where(getattr(TaskRecord, key) == value)
    for bound, lower in ((filters.created_from, True), (filters.created_to, False)):
        if bound:
            bound = (
                bound.astimezone(UTC).replace(tzinfo=None) if bound.tzinfo else bound
            )
            query = query.where(
                TaskRecord.created_at >= bound
                if lower
                else TaskRecord.created_at <= bound
            )
    with scheduler.repo.database.session() as session:
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        rows = session.scalars(
            query.order_by(TaskRecord.created_at.desc(), TaskRecord.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return {"items": [summary(row) for row in rows], "total": total, "page": page}


@router.get("/statistics")
def statistics(scheduler: Tasks, actor: Actor):
    visible = scheduler.repo.visibility(actor)
    with scheduler.repo.database.session() as session:
        counts = dict(
            session.execute(
                select(TaskRecord.status, func.count())
                .where(visible)
                .group_by(TaskRecord.status)
            ).all()
        )
        by_type = dict(
            session.execute(
                select(TaskRecord.task_type, func.count())
                .where(visible)
                .group_by(TaskRecord.task_type)
            ).all()
        )
        by_project = dict(
            session.execute(
                select(TaskRecord.project_id, func.count())
                .where(visible)
                .group_by(TaskRecord.project_id)
            ).all()
        )
        elapsed = (
            func.julianday(TaskRecord.completed_at)
            - func.julianday(TaskRecord.started_at)
        ) * 86400
        by_type_seconds = dict(
            session.execute(
                select(TaskRecord.task_type, func.round(func.avg(elapsed), 3))
                .where(visible, TaskRecord.completed_at.is_not(None))
                .group_by(TaskRecord.task_type)
            ).all()
        )
        day = func.date(TaskRecord.created_at)
        daily = list(
            session.execute(
                select(day, func.count())
                .where(visible)
                .group_by(day)
                .order_by(day.desc())
                .limit(30)
            )
        )
        queue, duration = session.execute(
            select(
                func.avg(
                    (
                        func.julianday(TaskRecord.started_at)
                        - func.julianday(TaskRecord.created_at)
                    )
                    * 86400
                ),
                func.avg(
                    (
                        func.julianday(TaskRecord.completed_at)
                        - func.julianday(TaskRecord.started_at)
                    )
                    * 86400
                ),
            ).where(visible)
        ).one()
        retries = (
            session.scalar(
                select(func.sum(TaskRecord.attempt_number - 1)).where(
                    visible, TaskRecord.attempt_number > 1
                )
            )
            or 0
        )
        linked = select(TaskRecord.result["id"].as_string()).where(visible)
        model_ids = select(cast(TaskRecord.result["id"].as_string(), Integer)).where(
            visible,
            TaskRecord.task_type == "LLM_ANALYSIS",
        )
        workflow_requests = select(AgentExecution.request_id).where(
            AgentExecution.run_id.in_(
                linked.where(TaskRecord.task_type == "AGENT_WORKFLOW")
            )
        )
        token_usage = session.scalar(
            select(func.sum(LLMCallLog.usage["total_tokens"].as_integer())).where(
                LLMCallLog.id.in_(model_ids)
                | LLMCallLog.request_id.in_(workflow_requests)
            )
        )
    terminal = sum(count for status, count in counts.items() if status in TERMINAL)
    return {
        "by_status": counts,
        "by_type": by_type,
        "by_project": by_project,
        "average_wall_seconds_by_type": by_type_seconds,
        "linked_model_tokens": token_usage,
        "total": sum(counts.values()),
        "terminal": terminal,
        "success_rate": counts.get("COMPLETED", 0) / terminal if terminal else None,
        "failure_rate": counts.get("FAILED", 0) / terminal if terminal else None,
        "partial_rate": counts.get("PARTIAL", 0) / terminal if terminal else None,
        "cancel_rate": counts.get("CANCELLED", 0) / terminal if terminal else None,
        "average_queue_seconds": round(queue, 3) if queue is not None else None,
        "average_run_seconds": round(duration, 3) if duration is not None else None,
        "retries": retries,
        "daily": [{"day": day, "count": number} for day, number in reversed(daily)],
    }


@router.get("/resources")
def resources(scheduler: Tasks, actor: Actor):
    with scheduler.repo.database.session() as session:
        rows = session.execute(
            select(TaskRecord.task_type, TaskRecord.status).where(
                scheduler.repo.visibility(actor), TaskRecord.status.in_(ACTIVE)
            )
        ).all()
    used = Counter(
        scheduler.registry.get(kind).resource
        for kind, status in rows
        if status in {"RUNNING", "CANCELLING"} and kind in scheduler.registry.handlers
    )
    return {
        "visible_running": sum(used.values()),
        "waiting_approval": sum(s == "WAITING_APPROVAL" for _, s in rows),
        "limits": scheduler.limits,
        "visible_by_resource": used,
        "global_limit": scheduler.settings.agentguard_task_max_concurrent,
        "project_limit": scheduler.settings.agentguard_task_max_per_project,
        "queue_capacity": scheduler.settings.agentguard_task_queue_capacity,
    }


def read_events(scheduler, actor, ident, after, size):
    repo = scheduler.repo
    with repo.database.session() as session:
        if ident:
            repo.owned(session, ident, actor)
        stmt = (
            select(TaskEvent, TaskRecord.project_id)
            .join(TaskRecord, TaskRecord.id == TaskEvent.task_id)
            .where(TaskEvent.id > after, repo.visibility(actor))
        )
        if ident:
            stmt = stmt.where(TaskEvent.task_id == str(ident))
        return [
            event_data(event, project)
            for event, project in session.execute(
                stmt.order_by(TaskEvent.id).limit(size)
            )
        ]


async def sse(scheduler, actor, ident, request, after, last_event, once):
    cursor = max(after, last_event or 0)
    size = min(100, scheduler.settings.agentguard_sse_replay_limit)
    initial = await asyncio.to_thread(
        read_events, scheduler, actor, ident, cursor, size
    )
    reset = False
    if cursor:
        with scheduler.repo.database.session() as session:
            floor = session.scalar(select(func.min(TaskEvent.id)))
        reset = floor is None or cursor < floor - 1
    if scheduler.sse_connections >= scheduler.settings.agentguard_sse_max_connections:
        raise AppError("TASK_STREAM_FULL", "任务事件订阅已达连接上限。", 429)
    scheduler.sse_connections += 1

    async def generate():
        nonlocal cursor
        rows = initial
        last = monotonic()
        try:
            if reset:
                payload = json.dumps({"event_id": cursor, "event_type": "task_reset"})
                yield f"event: task_reset\ndata: {payload}\n\n"
            while not await request.is_disconnected():
                for event in rows:
                    cursor = event["event_id"]
                    payload = json.dumps(event, ensure_ascii=False)
                    kind = event["event_type"]
                    yield f"id: {cursor}\nevent: {kind}\ndata: {payload}\n\n"
                    last = monotonic()
                if once:
                    break
                if (
                    not rows
                    and monotonic() - last
                    >= scheduler.settings.agentguard_sse_heartbeat_seconds
                ):
                    yield ": keep-alive\n\n"
                    last = monotonic()
                if len(rows) < size:
                    await asyncio.sleep(0.35)
                rows = await asyncio.to_thread(
                    read_events, scheduler, actor, ident, cursor, size
                )
        finally:
            scheduler.sse_connections -= 1

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/stream")
async def global_stream(
    scheduler: Tasks,
    actor: Actor,
    request: Request,
    after: Cursor = 0,
    last_event: LastEvent = None,
    once: bool = False,
):
    return await sse(scheduler, actor, None, request, after, last_event, once)


@router.get("/{ident}/stream")
async def stream(
    ident: UUID,
    scheduler: Tasks,
    actor: Actor,
    request: Request,
    after: Cursor = 0,
    last_event: LastEvent = None,
    once: bool = False,
):
    return await sse(scheduler, actor, ident, request, after, last_event, once)


@router.get("/{ident}")
@router.get("/{ident}/status")
def detail(ident: UUID, scheduler: Tasks, actor: Actor):
    with scheduler.repo.database.session() as session:
        return summary(scheduler.repo.owned(session, ident, actor))


@router.get("/{ident}/progress")
def progress(ident: UUID, scheduler: Tasks, actor: Actor):
    with scheduler.repo.database.session() as session:
        row = scheduler.repo.owned(session, ident, actor)
        children = list(
            session.scalars(
                select(TaskRecord).where(TaskRecord.parent_task_id == row.id)
            )
        )
        values = [child.progress for child in children]
        return {
            "task_id": row.id,
            "stage": row.stage,
            "progress_percent": row.progress,
            "progress_version": "ast-v1" if row.task_type == "AST_ANALYSIS" else None,
            "child_count": len(children),
            "children_completed": sum(c.status == "COMPLETED" for c in children),
            "children_progress_percent": round(sum(values) / len(values), 2)
            if values and None not in values
            else None,
            "weights_version": "equal-v1" if children else None,
            "updated_at": utc(row.updated_at),
        }


@router.get("/{ident}/children")
def children(
    ident: UUID, scheduler: Tasks, actor: Actor, page: Page = 1, page_size: Size = 30
):
    with scheduler.repo.database.session() as session:
        row = scheduler.repo.owned(session, ident, actor)
        rows = session.scalars(
            select(TaskRecord)
            .where(TaskRecord.parent_task_id == row.id)
            .order_by(TaskRecord.created_at, TaskRecord.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return {"items": [summary(child) for child in rows]}


@router.get("/{ident}/dependencies")
def dependencies(ident: UUID, scheduler: Tasks, actor: Actor):
    with scheduler.repo.database.session() as session:
        row = scheduler.repo.owned(session, ident, actor)
        linked = session.execute(
            select(TaskDependency.required, TaskRecord)
            .join(TaskRecord, TaskRecord.id == TaskDependency.depends_on_task_id)
            .where(TaskDependency.task_id == row.id)
        )
        return {
            "items": [
                {"required": required, **summary(task)} for required, task in linked
            ]
        }


@router.get("/{ident}/attempts")
def attempts(
    ident: UUID, scheduler: Tasks, actor: Actor, page: Page = 1, page_size: Size = 30
):
    with scheduler.repo.database.session() as session:
        row = scheduler.repo.owned(session, ident, actor)
        rows = session.scalars(
            select(TaskAttempt)
            .where(TaskAttempt.task_id == row.id)
            .order_by(TaskAttempt.number)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return {
            "items": [
                {
                    "attempt_id": item.id,
                    "number": item.number,
                    "status": item.status,
                    "started_at": utc(item.started_at),
                    "completed_at": utc(item.completed_at),
                    "error_code": item.error_code,
                }
                for item in rows
            ]
        }


@router.get("/{ident}/events")
def events(
    ident: UUID, scheduler: Tasks, actor: Actor, after: Cursor = 0, page_size: Size = 30
):
    return {"items": read_events(scheduler, actor, ident, after, page_size)}


@router.get("/{ident}/logs")
def logs(
    ident: UUID,
    scheduler: Tasks,
    actor: Actor,
    after: Cursor = 0,
    page_size: Size = 30,
    level: Annotated[str | None, Query(pattern="^(?:INFO|ERROR)$")] = None,
):
    with scheduler.repo.database.session() as session:
        row = scheduler.repo.owned(session, ident, actor)
        query = select(TaskLog).where(TaskLog.task_id == row.id, TaskLog.id > after)
        if level:
            query = query.where(TaskLog.level == level)
        return {
            "items": [
                {
                    "id": log.id,
                    "level": log.level,
                    "message": log.message,
                    "attempt_id": log.attempt_id,
                    "created_at": utc(log.created_at),
                }
                for log in session.scalars(query.order_by(TaskLog.id).limit(page_size))
            ]
        }


@router.get("/{ident}/result")
def result(ident: UUID, scheduler: Tasks, actor: Actor):
    with scheduler.repo.database.session() as session:
        return {"result": scheduler.repo.owned(session, ident, actor).result}


@router.get("/{ident}/test-plan")
def test_plan(ident: UUID, scheduler: Tasks, actor: Actor):
    with scheduler.repo.database.session() as session:
        row = scheduler.repo.owned(session, ident, actor)
        plan = session.scalar(
            select(ComparisonTestPlan).where(ComparisonTestPlan.task_id == row.id)
        )
        if not plan:
            raise AppError("TASK_PLAN_NOT_FOUND", "该任务暂无测试计划。", 404)
        return {
            "id": plan.id,
            "comparison_id": plan.comparison_id,
            "commit_sha": plan.commit_sha,
            "items": plan.items,
            "created_at": utc(plan.created_at),
        }


@router.post("/{ident}/cancel")
@router.post("/{ident}/retry")
@router.post("/{ident}/pause")
@router.post("/{ident}/resume")
async def action(ident: UUID, scheduler: Tasks, actor: Actor, request: Request):
    operation = request.url.path.rsplit("/", 1)[-1]
    item, cancel = await asyncio.to_thread(scheduler.action, ident, actor, operation)
    for key in cancel:
        await scheduler.signal_cancel(key)
    scheduler.wake.set()
    return item

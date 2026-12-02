import asyncio
import html
import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.api.approvals import Actor
from app.api.workflows import Cursor, Owner, Page, Size
from app.approvals.policy import CREATE, MANAGE
from app.core.exceptions import AppError
from app.models.approval import ApprovalRequest
from app.models.remediation import (
    RemediationEvent,
    RemediationSession,
    RemediationVersion,
)
from app.remediation.schemas import (
    AIRequest,
    ApprovalStage,
    CreateRequest,
    PatchInput,
    PatchReview,
    RepairPlan,
    TestPlanInput,
)
from app.remediation.service import RemediationService, missing

router = APIRouter(prefix="/remediations", tags=["Remediation"])


def service(request: Request):
    return request.app.state.remediation


Service = Annotated[RemediationService, Depends(service)]


def act(service, ident, actor, action, *args):
    try:
        return getattr(service, action)(ident, actor, *args)
    except AppError as error:
        service.revoked(ident, actor, action, error)
        raise


@router.post("", status_code=201)
def create(payload: CreateRequest, service: Service, actor: Actor, owner: Owner):
    return service.create(payload, actor, owner)


@router.get("")
def list_sessions(service: Service, actor: Actor, page: Page = 1, page_size: Size = 30):
    with service.database.session() as session:
        service.ready(session)
        projects = service.approvals.directory.projects(actor)
        managers = {
            project
            for project in projects
            if service.approvals.directory.roles(actor, project) & MANAGE
        }
        developers = {
            project
            for project in projects
            if service.approvals.directory.roles(actor, project) & CREATE
        }
        rows = list(
            session.scalars(
                select(RemediationSession)
                .where(
                    RemediationSession.project_id.in_(managers)
                    | (
                        RemediationSession.project_id.in_(developers)
                        & (RemediationSession.requested_by == actor)
                    )
                )
                .order_by(RemediationSession.created_at.desc(), RemediationSession.id)
                .offset((page - 1) * page_size)
                .limit(page_size + 1)
            )
        )
        return {
            "items": [service.summary(row) for row in rows[:page_size]],
            "has_more": len(rows) > page_size,
        }


@router.get("/{ident}")
@router.get("/{ident}/status")
def detail(ident: UUID, service: Service, actor: Actor):
    with service.database.session() as session:
        return service.details(session, service.owned(session, ident, actor))


@router.post("/{ident}/plans")
def plan(
    ident: UUID, service: Service, actor: Actor, payload: RepairPlan | None = None
):
    return act(service, ident, actor, "plan", payload)


@router.post("/{ident}/patches")
def patch(ident: UUID, payload: PatchInput, service: Service, actor: Actor):
    return act(service, ident, actor, "patch", payload.diff)


@router.post("/{ident}/patches/review")
def review(ident: UUID, payload: PatchReview, service: Service, actor: Actor):
    return act(service, ident, actor, "review", payload)


async def model(service, ident, actor, kind, payload):
    try:
        return await service.model(ident, actor, kind, payload.include_indexed_context)
    except AppError as error:
        await run_in_threadpool(service.revoked, ident, actor, kind, error)
        raise


@router.post("/{ident}/plans/generate")
async def generate_plan(
    ident: UUID, payload: AIRequest, service: Service, actor: Actor
):
    return await model(service, ident, actor, "PLAN", payload)


@router.post("/{ident}/patches/generate")
async def generate_patch(
    ident: UUID, payload: AIRequest, service: Service, actor: Actor
):
    return await model(service, ident, actor, "PATCH", payload)


@router.post("/{ident}/patches/review/generate")
async def generate_review(
    ident: UUID, payload: AIRequest, service: Service, actor: Actor
):
    return await model(service, ident, actor, "REVIEW", payload)


@router.post("/{ident}/test-plans")
def test_plan(ident: UUID, payload: TestPlanInput, service: Service, actor: Actor):
    return act(service, ident, actor, "test_plan", payload)


@router.post("/{ident}/approvals")
def approvals(
    ident: UUID, payload: ApprovalStage, service: Service, actor: Actor, owner: Owner
):
    return act(service, ident, actor, "authorize", owner, payload)


@router.get("/{ident}/approvals/{approval_id}")
def review_snapshot(ident: UUID, approval_id: UUID, service: Service, actor: Actor):
    with service.database.session() as session:
        approval: ApprovalRequest = service.approvals.owned(session, approval_id, actor)
        binding = approval.snapshot.get("remediation")
        if not binding or binding["session_id"] != str(ident):
            raise missing()
        row = session.get(RemediationSession, str(ident))
        if not row or row.current.get(f"approval_{binding['stage']}") != approval.id:
            raise missing()
        if service.binding(session, row, binding["stage"]) != binding:
            raise missing()
        keys = (
            {"PLAN"}
            if binding["stage"] == "PLAN"
            else {"PLAN", "PATCH", "REVIEW", "TEST_PLAN"}
        )
        if binding["stage"] == "FINAL":
            keys.add("REPORT")
        notes = []
        if "REVIEW" in keys:
            history = session.scalars(
                select(RemediationVersion)
                .where(
                    RemediationVersion.session_id == row.id,
                    RemediationVersion.kind == "REVIEW",
                    RemediationVersion.payload["patch_hash"].as_string()
                    == binding["patch_hash"],
                    RemediationVersion.payload["source"].as_string() == "AI",
                )
                .order_by(RemediationVersion.version.desc())
                .limit(10)
            )
            notes = [service.info(item) for item in history]
        return {
            "binding": binding,
            "ai_review_history": notes,
            "assets": {
                key: service.info(service.version(session, row, key), full=True)
                for key in keys
            },
        }


@router.delete("/{ident}/approvals/{stage}")
def revoke(
    ident: UUID,
    stage: Literal["PLAN", "PATCH", "FINAL"],
    service: Service,
    actor: Actor,
):
    return act(service, ident, actor, "revoke", stage)


@router.post("/{ident}/apply")
def apply(ident: UUID, service: Service, actor: Actor):
    return act(service, ident, actor, "apply")


@router.post("/{ident}/executions")
def execute(ident: UUID, service: Service, actor: Actor):
    return act(service, ident, actor, "execute")


@router.post("/{ident}/executions/analyze")
async def analyze_failure(
    ident: UUID, payload: AIRequest, service: Service, actor: Actor
):
    return await model(service, ident, actor, "FAILURE", payload)


@router.post("/{ident}/reassess")
@router.post("/{ident}/reports")
def reassess(ident: UUID, service: Service, actor: Actor):
    return act(service, ident, actor, "reassess")


@router.post("/{ident}/finish")
def finish(ident: UUID, service: Service, actor: Actor):
    return act(service, ident, actor, "finish")


@router.post("/{ident}/cancel")
def cancel(ident: UUID, service: Service, actor: Actor):
    return act(service, ident, actor, "cancel")


@router.post("/{ident}/retry")
def retry(ident: UUID, service: Service, actor: Actor):
    return act(service, ident, actor, "retry")


Kinds = Literal[
    "PLAN",
    "PATCH",
    "REVIEW",
    "TEST_PLAN",
    "WORKSPACE",
    "EXECUTION",
    "FAILURE_ANALYSIS",
    "REPORT",
]


@router.get("/{ident}/versions/{kind}")
def versions(
    ident: UUID,
    kind: Kinds,
    service: Service,
    actor: Actor,
    page: Page = 1,
    page_size: Size = 30,
):
    with service.database.session() as session:
        row = service.owned(session, ident, actor)
        items = list(
            session.scalars(
                select(RemediationVersion)
                .where(
                    RemediationVersion.session_id == row.id,
                    RemediationVersion.kind == kind,
                )
                .order_by(RemediationVersion.version.desc())
                .offset((page - 1) * page_size)
                .limit(page_size + 1)
            )
        )
        return {
            "items": [service.info(item) for item in items[:page_size]],
            "has_more": len(items) > page_size,
        }


@router.get("/{ident}/assets/{asset}")
def asset_detail(ident: UUID, asset: UUID, service: Service, actor: Actor):
    with service.database.session() as session:
        row = service.owned(session, ident, actor)
        item = session.get(RemediationVersion, str(asset))
        if not item or item.session_id != row.id:
            raise missing()
        service.check_digest(item)
        return service.info(item, full=True)


@router.get("/{ident}/reports/{report_id}/download")
def download(
    ident: UUID,
    report_id: UUID,
    service: Service,
    actor: Actor,
    format: Literal["json", "markdown", "html"] = "json",
):
    with service.database.session() as session:
        row = service.owned(session, ident, actor)
        item = session.get(RemediationVersion, str(report_id))
        if not item or item.session_id != row.id or item.kind != "REPORT":
            raise missing()
        service.check_digest(item)
        body = json.dumps(item.payload, indent=2, ensure_ascii=False)
    if format == "markdown":
        body = "# AgentGuard 修复验证报告\n\n" + "\n".join(
            "    " + line for line in body.splitlines()
        )
    if format == "html":
        body = (
            '<!doctype html><html lang="zh"><meta charset="utf-8">'
            "<title>修复验证报告</title><h1>修复验证报告</h1><pre>"
            + html.escape(body)
            + "</pre></html>"
        )
    extensions = {
        "json": ("json", "application/json"),
        "markdown": ("md", "text/markdown"),
        "html": ("html", "text/html"),
    }
    suffix, media = extensions[format]
    filename = f"remediation-{report_id}.{suffix}"
    return Response(
        body,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "X-Content-Type-Options": "nosniff",
        },
    )


def event_rows(service, ident, actor, after, size=80):
    with service.database.session() as session:
        row = service.owned(session, ident, actor)
        rows = session.scalars(
            select(RemediationEvent)
            .where(
                RemediationEvent.session_id == row.id,
                RemediationEvent.id > after,
            )
            .order_by(RemediationEvent.id)
            .limit(size)
        )
        return [
            {
                key: getattr(item, key)
                for key in ("id", "actor", "action", "status", "data", "created_at")
            }
            for item in rows
        ]


@router.get("/{ident}/events")
def events(
    ident: UUID, service: Service, actor: Actor, after: Cursor = 0, page_size: Size = 30
):
    return {"items": event_rows(service, ident, actor, after, page_size)}


@router.get("/{ident}/stream")
async def stream(
    ident: UUID, service: Service, actor: Actor, request: Request, after: Cursor = 0
):
    initial = await run_in_threadpool(event_rows, service, ident, actor, after)

    async def generate():
        cursor = after
        rows = initial
        while not await request.is_disconnected():
            for event in rows:
                cursor = event["id"]
                data = json.dumps(event, default=str)
                yield f"id: {cursor}\nevent: remediation\ndata: {data}\n\n"
            if not rows:
                yield ": keep-alive\n\n"
            await asyncio.sleep(1)
            rows = await run_in_threadpool(event_rows, service, ident, actor, cursor)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store"},
    )

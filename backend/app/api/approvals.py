import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.api.workflows import Cursor, Owner, Page, Size
from app.approvals.audit import append_event, event_content, verify_chain
from app.approvals.policy import MANAGE
from app.approvals.schemas import (
    ApprovalInput,
    AssignmentInput,
    CancelInput,
    DecisionInput,
    DelegationInput,
    PolicyInput,
    ReviewInput,
    RevisionReportInput,
)
from app.approvals.service import OPEN, ApprovalEngine, not_found, summary
from app.core.exceptions import AppError
from app.llm.tools import json_text
from app.models.approval import (
    ApprovalAudit,
    ApprovalDecision,
    ApprovalDelegation,
    ApprovalNotification,
    ApprovalPolicy,
    ApprovalRequest,
    ApprovalRevision,
    ApprovalStep,
)

router = APIRouter(tags=["Approvals"])
bearer = HTTPBearer(auto_error=False)


def engine(request: Request):
    return request.app.state.approvals


Service = Annotated[ApprovalEngine, Depends(engine)]


def authenticate(
    service: Service,
    header: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    return service.directory.authenticate(header.credentials if header else None)


Actor = Annotated[str, Depends(authenticate)]


def record_denial(service, actor, ident, error):
    if error.status_code not in {403, 404, 409}:
        return
    with service.transaction() as session:
        row = session.get(ApprovalRequest, str(ident))
        if row:
            append_event(
                session,
                row.project_id,
                actor,
                "APPROVAL_ACTION_DENIED",
                row=row,
                data={"code": error.code},
            )


def perform(service, ident, actor, action, *args):
    try:
        return action(*args)
    except AppError as error:
        record_denial(service, actor, ident, error)
        raise


@router.get("/approval-session")
def identity(service: Service, actor: Actor):
    return {
        "actor_id": actor,
        "projects": {
            project: sorted(service.directory.roles(actor, project))
            for project in service.directory.projects(actor)
        },
    }


@router.post("/approvals", status_code=201)
def create(payload: ApprovalInput, service: Service, actor: Actor, owner: Owner):
    return service.create(payload, actor, owner)


def collection(service, actor, page, size, only_pending):
    projects = service.directory.projects(actor)
    start = (page - 1) * size
    with service.database.session() as session:
        service.ready(session)
        query = select(ApprovalRequest).where(ApprovalRequest.project_id.in_(projects))
        if only_pending:
            query = query.where(ApprovalRequest.status.in_(OPEN))
        rows = session.scalars(query.order_by(ApprovalRequest.created_at.desc()))
        items, counts = [], {}
        total = 0
        for row in rows:
            if not service.visible(session, row, actor):
                continue
            if only_pending:
                try:
                    slot, _ = service.reviewer_slot(session, row, actor)
                    service.pending(row)
                except AppError:
                    continue
                if session.scalar(
                    select(ApprovalDecision.id).where(
                        ApprovalDecision.approval_id == row.id,
                        ApprovalDecision.subject == "",
                        ApprovalDecision.reviewer_id == slot.reviewer_id,
                    )
                ):
                    continue
            if start <= total < start + size:
                items.append(summary(row))
            total += 1
            counts[row.status] = counts.get(row.status, 0) + 1
        return {"items": items, "total": total, "counts": counts}


@router.get("/approvals")
def approvals(service: Service, actor: Actor, page: Page = 1, page_size: Size = 30):
    return collection(service, actor, page, page_size, False)


@router.get("/approvals/my-pending")
def my_pending(service: Service, actor: Actor, page: Page = 1, page_size: Size = 30):
    return collection(service, actor, page, page_size, True)


@router.get("/approvals/{ident}")
def detail(ident: UUID, service: Service, actor: Actor):
    with service.database.session() as session:
        row = service.owned(session, ident, actor)
        steps = session.scalars(
            select(ApprovalStep)
            .where(ApprovalStep.approval_id == row.id)
            .order_by(ApprovalStep.ordinal)
        )
        decisions = session.scalars(
            select(ApprovalDecision)
            .where(ApprovalDecision.approval_id == row.id)
            .order_by(ApprovalDecision.id)
        )
        revisions = session.scalars(
            select(ApprovalRevision)
            .where(ApprovalRevision.approval_id == row.id)
            .order_by(ApprovalRevision.id)
        )
        can_decide = False
        try:
            service.pending(row)
            service.report(session, row)
            service.reviewer_slot(session, row, actor)
            can_decide = True
        except AppError:
            pass
        return {
            **summary(row),
            "snapshot": row.snapshot,
            "can_decide": can_decide,
            "steps": [
                {
                    "id": s.id,
                    "ordinal": s.ordinal,
                    "required": s.required,
                    "status": s.status,
                }
                for s in steps
            ],
            "assignments": [
                {"reviewer_id": a.reviewer_id, "step_id": a.step_id}
                for a in service.assignments(session, row)
            ],
            "decisions": [
                {
                    "actor_id": d.actor_id,
                    "reviewer_id": d.reviewer_id,
                    "subject": d.subject,
                    "decision": d.decision,
                    "data": d.data,
                    "created_at": d.created_at,
                }
                for d in decisions
            ],
            "revisions": [
                {"id": v.id, "data": v.data, "successor_id": v.successor_id}
                for v in revisions
            ],
        }


@router.get("/approvals/{ident}/status")
def status(ident: UUID, service: Service, actor: Actor):
    with service.database.session() as session:
        return summary(service.owned(session, ident, actor))


@router.post("/approvals/{ident}/decisions")
@router.post("/approvals/{ident}/revisions")
def decide(
    ident: UUID,
    payload: DecisionInput,
    service: Service,
    actor: Actor,
    request: Request,
):
    if request.url.path.endswith("/revisions") and not payload.decision.startswith(
        "REQUEST_"
    ):
        raise AppError("APPROVAL_REVISION_TYPE", "请选择补充分析或修订。", 422)
    return perform(service, ident, actor, service.decision, ident, actor, payload)


@router.post("/approvals/{ident}/revision-report", status_code=201)
def revision_report(
    ident: UUID,
    payload: RevisionReportInput,
    service: Service,
    actor: Actor,
    owner: Owner,
):
    return perform(
        service, ident, actor, service.revision_report, ident, actor, owner, payload
    )


@router.post("/approvals/{ident}/findings/{finding_id}/review")
def review(
    ident: UUID, finding_id: str, payload: ReviewInput, service: Service, actor: Actor
):
    return perform(
        service, ident, actor, service.review, ident, finding_id, actor, payload
    )


@router.post("/approvals/{ident}/assignments")
def assign(ident: UUID, payload: AssignmentInput, service: Service, actor: Actor):
    return perform(service, ident, actor, service.assign, ident, actor, payload)


@router.post("/approvals/{ident}/cancel")
def cancel(ident: UUID, payload: CancelInput, service: Service, actor: Actor):
    return perform(service, ident, actor, service.cancel, ident, actor, payload)


@router.post("/approvals/{ident}/resume")
async def resume(ident: UUID, service: Service, actor: Actor, request: Request):
    try:
        return await request.app.state.approval_runtime.manual(ident, actor)
    except AppError as error:
        record_denial(service, actor, ident, error)
        raise
    except TimeoutError as error:
        raise AppError(
            "APPROVAL_RESUME_TIMEOUT", "恢复暂未完成，请重试查询。", 504
        ) from error


def events(service, ident, actor, after, size):
    with service.database.session() as session:
        row = service.owned(session, ident, actor)
        query = (
            select(ApprovalAudit)
            .where(
                ApprovalAudit.approval_id == row.id,
                ApprovalAudit.id > after,
            )
            .order_by(ApprovalAudit.id)
            .limit(size)
        )
        return [
            {
                "id": event.id,
                "workflow_run_id": row.workflow_run_id,
                **event_content(event),
            }
            for event in session.scalars(query)
        ]


@router.get("/approvals/{ident}/history")
def history(
    ident: UUID, service: Service, actor: Actor, after: Cursor = 0, page_size: Size = 50
):
    return {"items": events(service, ident, actor, after, page_size)}


@router.get("/approvals/{ident}/stream")
async def stream(
    ident: UUID,
    request: Request,
    service: Service,
    actor: Actor,
    after: Cursor = 0,
    once: bool = False,
):
    events(service, ident, actor, after, 1)

    async def generate():
        cursor = after
        yield ": connected\n\n"
        ticks = 0
        while not await request.is_disconnected():
            for item in await asyncio.to_thread(
                events, service, ident, actor, cursor, 50
            ):
                cursor = item["id"]
                yield f"id: {cursor}\nevent: approval\ndata: {json_text(item)}\n\n"
            if once:
                return
            await asyncio.sleep(0.5)
            ticks += 1
            if ticks % 20 == 0:
                yield ": keep-alive\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


def policy_data(row):
    return {**row.options, "id": row.id, "version": row.version, "enabled": row.enabled}


@router.get("/approval-policies")
def policies(service: Service, actor: Actor, project_id: int):
    service.directory.require(
        actor, project_id, service.directory.roles(actor, project_id)
    )
    with service.database.session() as session:
        service.ready(session)
        query = (
            select(ApprovalPolicy)
            .where(ApprovalPolicy.project_id == project_id)
            .order_by(ApprovalPolicy.version.desc())
        )
        return {
            "items": [policy_data(row) for row in session.scalars(query.limit(100))]
        }


@router.get("/approval-policies/{ident}")
def policy(ident: UUID, service: Service, actor: Actor):
    with service.database.session() as session:
        service.ready(session)
        row = session.get(ApprovalPolicy, str(ident))
        if not row or not service.directory.roles(actor, row.project_id):
            raise not_found()
        return policy_data(row)


@router.post("/approval-policies", status_code=201)
def create_policy(payload: PolicyInput, service: Service, actor: Actor):
    return service.change_policy(actor, payload)


@router.put("/approval-policies/{ident}")
def change_policy(ident: UUID, payload: PolicyInput, service: Service, actor: Actor):
    return service.change_policy(actor, payload, current=ident)


@router.post("/approval-policies/{ident}/{state}")
def toggle_policy(ident: UUID, state: str, service: Service, actor: Actor):
    if state not in {"enable", "disable"}:
        raise not_found()
    saved = policy(ident, service, actor)
    payload = PolicyInput.model_validate(
        {key: saved[key] for key in PolicyInput.model_fields}
    )
    return service.change_policy(
        actor, payload, current=ident, enabled=state == "enable"
    )


@router.get("/reviewers")
def reviewers(project_id: int, service: Service, actor: Actor):
    service.directory.require(
        actor, project_id, service.directory.roles(actor, project_id)
    )
    return {
        "items": [
            {
                "user_id": user,
                "roles": sorted(service.directory.roles(user, project_id)),
            }
            for user in sorted(service.directory.users)
            if service.directory.roles(user, project_id)
        ]
    }


@router.post("/approval-delegations", status_code=201)
def delegate(payload: DelegationInput, service: Service, actor: Actor):
    return perform(
        service, payload.approval_id, actor, service.delegate, actor, payload
    )


@router.post("/approval-delegations/{ident}/revoke")
def revoke(ident: int, service: Service, actor: Actor):
    return service.revoke(ident, actor)


@router.get("/approval-delegations")
def delegations(
    service: Service,
    actor: Actor,
    project_id: int,
    page: Page = 1,
    page_size: Size = 30,
):
    roles = service.directory.roles(actor, project_id)
    service.directory.require(actor, project_id, roles)
    with service.database.session() as session:
        service.ready(session)
        query = select(ApprovalDelegation).where(
            ApprovalDelegation.project_id == project_id
        )
        if not roles & MANAGE:
            query = query.where(
                (ApprovalDelegation.reviewer_id == actor)
                | (ApprovalDelegation.delegate_id == actor)
            )
        return {
            "items": [
                {
                    key: getattr(item, key)
                    for key in (
                        "id",
                        "approval_id",
                        "project_id",
                        "reviewer_id",
                        "delegate_id",
                        "starts_at",
                        "ends_at",
                        "revoked",
                    )
                }
                for item in session.scalars(
                    query.order_by(ApprovalDelegation.id.desc())
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ]
        }


@router.get("/approval-audit-logs")
def audits(
    service: Service,
    actor: Actor,
    project_id: int,
    approval_id: UUID | None = None,
    actor_id: str | None = None,
    after: Cursor = 0,
    page_size: Size = 50,
):
    service.directory.require(actor, project_id, MANAGE | {"AUDITOR"})
    with service.database.session() as session:
        service.ready(session)
        query = select(ApprovalAudit).where(
            ApprovalAudit.project_id == project_id, ApprovalAudit.id > after
        )
        if approval_id:
            query = query.where(ApprovalAudit.approval_id == str(approval_id))
        if actor_id:
            query = query.where(ApprovalAudit.actor_id == actor_id)
        return {
            "items": [
                {"id": row.id, **event_content(row), "event_hash": row.event_hash}
                for row in session.scalars(
                    query.order_by(ApprovalAudit.id).limit(page_size)
                )
            ]
        }


@router.get("/approval-audit-logs/verify")
def verify(service: Service, actor: Actor, project_id: int):
    service.directory.require(actor, project_id, MANAGE | {"AUDITOR"})
    with service.database.session() as session:
        service.ready(session)
        rows = session.scalars(
            select(ApprovalAudit)
            .where(ApprovalAudit.project_id == project_id)
            .order_by(ApprovalAudit.id)
        )
        return verify_chain(rows)


@router.get("/approval-audit-logs/{ident}")
def audit(ident: int, service: Service, actor: Actor):
    with service.database.session() as session:
        service.ready(session)
        row = session.get(ApprovalAudit, ident)
        if not row:
            raise not_found()
        service.directory.require(actor, row.project_id, MANAGE | {"AUDITOR"})
        return {"id": row.id, **event_content(row), "event_hash": row.event_hash}


def notification_rows(session, service, actor):
    return (
        select(ApprovalNotification)
        .join(ApprovalRequest)
        .where(
            ApprovalNotification.user_id == actor,
            ApprovalRequest.project_id.in_(service.directory.projects(actor)),
        )
    )


@router.get("/notifications")
def notifications(service: Service, actor: Actor, page: Page = 1, page_size: Size = 30):
    with service.database.session() as session:
        service.ready(session)
        query = notification_rows(session, service, actor)
        rows = session.scalars(
            query.order_by(ApprovalNotification.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return {
            "items": [
                {
                    "id": r.id,
                    "approval_id": r.approval_id,
                    "kind": r.kind,
                    "seen": r.seen,
                    "created_at": r.created_at,
                }
                for r in rows
            ]
        }


def notice_events(service, actor, after):
    with service.database.session() as session:
        service.ready(session)
        statement = (
            notification_rows(session, service, actor)
            .where(ApprovalNotification.id > after)
            .order_by(ApprovalNotification.id)
            .limit(50)
        )
        return [
            {
                "id": row.id,
                "approval_id": row.approval_id,
                "kind": row.kind,
                "seen": row.seen,
            }
            for row in session.scalars(statement)
        ]


@router.get("/notifications/stream")
async def notifications_stream(
    request: Request, service: Service, actor: Actor, after: Cursor = 0
):
    notice_events(service, actor, after)

    async def generate():
        cursor = after
        yield ": connected\n\n"
        ticks = 0
        while not await request.is_disconnected():
            for row in await asyncio.to_thread(notice_events, service, actor, cursor):
                cursor = row["id"]
                yield f"id: {cursor}\nevent: notification\ndata: {json_text(row)}\n\n"
            await asyncio.sleep(1)
            ticks += 1
            if ticks % 10 == 0:
                yield ": keep-alive\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.post("/notifications/read-all")
@router.post("/notifications/{ident}/read")
def read_notifications(service: Service, actor: Actor, ident: int | None = None):
    with service.transaction() as session:
        query = notification_rows(session, service, actor)
        if ident:
            query = query.where(ApprovalNotification.id == ident)
        rows = list(session.scalars(query.where(ApprovalNotification.seen.is_(False))))
        for row in rows:
            row.seen = True
        return {"updated": len(rows)}

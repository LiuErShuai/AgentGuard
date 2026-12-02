import json
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from app.models.approval import ApprovalAudit, ApprovalNotification
from app.models.project import utc_now

ZERO = "0" * 64


def event_content(row):
    return {
        "approval_id": row.approval_id,
        "project_id": row.project_id,
        "actor_id": row.actor_id,
        "action": row.action,
        "previous_status": row.previous_status,
        "status": row.status,
        "request_id": row.request_id,
        "data": row.data,
        "created_at": row.created_at.isoformat() + "Z",
    }


def fingerprint(previous, content):
    data = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return sha256((previous + data).encode()).hexdigest()


def append_event(
    session, project, actor, action, *, row=None, previous_status=None, data=None
):
    last = session.scalar(
        select(ApprovalAudit.event_hash)
        .where(ApprovalAudit.project_id == project)
        .order_by(ApprovalAudit.id.desc())
        .limit(1)
    )
    event = ApprovalAudit(
        project_id=project,
        actor_id=actor,
        action=action,
        approval_id=row.id if row else None,
        previous_status=previous_status,
        status=row.status if row else None,
        request_id=str(uuid4()),
        data=data or {},
        previous_hash=last or ZERO,
        created_at=utc_now(),
    )
    event.event_hash = fingerprint(event.previous_hash, event_content(event))
    session.add(event)
    return event


def verify_chain(events):
    previous = ZERO
    count = 0
    for row in events:
        if row.previous_hash != previous or row.event_hash != fingerprint(
            previous, event_content(row)
        ):
            return {"valid": False, "verified": count, "invalid_id": row.id}
        previous = row.event_hash
        count += 1
    return {"valid": True, "verified": count, "invalid_id": None}


def notify(session, row, users, kind, event_key="initial"):
    for user_id in sorted(set(users)):
        session.execute(
            insert(ApprovalNotification)
            .values(
                approval_id=row.id,
                user_id=user_id,
                kind=kind,
                event_key=str(event_key),
                seen=False,
                created_at=utc_now(),
            )
            .on_conflict_do_nothing(
                index_elements=["user_id", "approval_id", "kind", "event_key"]
            )
        )

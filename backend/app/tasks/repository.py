import hashlib
import json
from contextlib import contextmanager
from datetime import UTC, timedelta
from uuid import uuid4

from sqlalchemy import delete, func, inspect, select, text

from app.approvals.policy import CREATE, MANAGE, denied
from app.core.exceptions import AppError
from app.models.project import Project, utc_now
from app.models.task import TaskAttempt, TaskDependency, TaskEvent, TaskLog, TaskRecord

TERMINAL = {
    "COMPLETED",
    "PARTIAL",
    "FAILED",
    "BLOCKED",
    "CANCELLED",
    "TIMEOUT",
    "INTERRUPTED",
}
QUEUE = {"QUEUED", "WAITING_DEPENDENCY", "RETRY_WAITING", "PAUSED"}
ACTIVE = {"RUNNING", "WAITING_APPROVAL", "CANCELLING"}
RETRYABLE = {"FAILED", "PARTIAL", "TIMEOUT", "CANCELLED", "INTERRUPTED"}
TRANSITIONS = {
    "QUEUED": {"RUNNING", "PAUSED", "WAITING_DEPENDENCY", "CANCELLED", "BLOCKED"},
    "WAITING_DEPENDENCY": {"QUEUED", "CANCELLED", "BLOCKED"},
    "PAUSED": {"QUEUED", "CANCELLED"},
    "RETRY_WAITING": {
        "QUEUED",
        "RUNNING",
        "WAITING_DEPENDENCY",
        "CANCELLED",
        "BLOCKED",
    },
    "RUNNING": TERMINAL | {"CANCELLING", "WAITING_APPROVAL", "RETRY_WAITING"},
    "WAITING_APPROVAL": TERMINAL | {"RUNNING", "CANCELLING"},
    "CANCELLING": TERMINAL,
    **{state: {"QUEUED"} for state in RETRYABLE},
}

MESSAGES = {
    "QUEUED": "任务已排队",
    "WAITING_DEPENDENCY": "等待关联任务完成",
    "RUNNING": "任务处理中",
    "WAITING_APPROVAL": "等待原业务授权",
    "PAUSED": "排队任务已暂停",
    "RETRY_WAITING": "等待重试",
    "CANCELLING": "已请求取消",
    "COMPLETED": "结果已保存",
    "PARTIAL": "已保存部分结果",
    "FAILED": "任务执行失败",
    "BLOCKED": "任务条件未满足",
    "CANCELLED": "任务已取消",
    "TIMEOUT": "任务执行超时",
    "INTERRUPTED": "任务中断，需要核对结果",
}


def conflict(message="当前任务状态不允许此操作。", code="TASK_CONFLICT"):
    return AppError(code, message, 409)


def missing():
    return AppError("TASK_NOT_FOUND", "找不到当前身份有权访问的任务。", 404)


def utc(value):
    return value.replace(tzinfo=UTC) if value is not None else None


def checksum(value):
    return hashlib.sha256(value.encode()).hexdigest()


def summary(row):
    reference = row.result or {}
    return {
        "task_id": row.id,
        "task_type": row.task_type,
        "project_id": row.project_id,
        "comparison_id": reference.get(
            "comparison_id", row.parameters.get("comparison_id")
        ),
        "commit_sha": reference.get("commit_sha", row.parameters.get("commit_sha")),
        "requested_by": row.requested_by,
        "priority": f"P{row.priority}",
        "status": row.status,
        "stage": row.stage,
        "progress": row.progress,
        "result": row.result,
        "error_code": row.error_code,
        "attempt_number": row.attempt_number,
        "max_retries": row.max_retries,
        "timeout_seconds": row.timeout_seconds,
        "parent_task_id": row.parent_task_id,
        "created_at": utc(row.created_at),
        "started_at": utc(row.started_at),
        "completed_at": utc(row.completed_at),
        "updated_at": utc(row.updated_at),
    }


def event_data(event, project_id):
    return {
        "event_id": event.id,
        "sequence": event.id,
        "task_id": event.task_id,
        "project_id": project_id,
        "attempt_id": event.attempt_id,
        "event_type": event.event_type,
        "stage": event.stage,
        "status": event.status,
        "progress": event.progress,
        "message": event.message,
        "created_at": utc(event.created_at).isoformat(),
    }


class TaskRepository:
    def __init__(self, database, directory, settings):
        self.database, self.directory, self.settings = database, directory, settings

    def ready(self):
        with self.database.session() as session:
            return inspect(session.connection()).has_table("tasks")

    @contextmanager
    def write(self):
        with self.database.session() as session:
            session.execute(text("BEGIN IMMEDIATE"))
            yield session
            session.commit()

    def visibility(self, actor):
        projects = self.directory.projects(actor)
        managers = [
            project
            for project in projects
            if self.directory.roles(actor, project) & MANAGE
        ]
        return TaskRecord.project_id.in_(managers) | (
            TaskRecord.project_id.in_(projects) & (TaskRecord.requested_by == actor)
        )

    def owned(self, session, ident, actor, *, mutate=False):
        row = session.scalar(
            select(TaskRecord).where(
                TaskRecord.id == str(ident), self.visibility(actor)
            )
        )
        if not row:
            raise missing()
        if mutate and not self.directory.roles(actor, row.project_id) & CREATE:
            raise denied()
        return row

    def create(
        self, payload, actor, owner, parameters, retries, attached=False, timeout=None
    ):
        data = payload.model_dump(
            mode="json", exclude={"idempotency_key", "parameters"}
        )
        fingerprint = checksum(json.dumps([data, parameters, owner], sort_keys=True))
        key = checksum(payload.idempotency_key) if payload.idempotency_key else None
        with self.write() as session:
            if key:
                existing = session.scalar(
                    select(TaskRecord).where(
                        TaskRecord.requested_by == actor,
                        TaskRecord.idempotency_key == key,
                    )
                )
                if existing:
                    if existing.fingerprint != fingerprint:
                        raise conflict(
                            "相同幂等键已绑定其他请求。", "TASK_IDEMPOTENCY_CONFLICT"
                        )
                    return summary(existing)
            if not session.get(Project, payload.project_id):
                raise missing()
            if (
                session.scalar(
                    select(func.count())
                    .select_from(TaskRecord)
                    .where(TaskRecord.status.in_(QUEUE | ACTIVE))
                )
                >= self.settings.agentguard_task_queue_capacity
            ):
                raise AppError("TASK_QUEUE_FULL", "待处理任务已达容量上限。", 429)
            if payload.parent_task_id:
                self.relation(
                    session, payload.parent_task_id, payload.project_id, actor
                )
            refs = {str(item.task_id): item.required for item in payload.dependencies}
            if len(refs) != len(payload.dependencies):
                raise conflict("任务依赖重复。")
            for ident in refs:
                self.relation(session, ident, payload.project_id, actor)
            now = utc_now()
            row = TaskRecord(
                id=str(uuid4()),
                task_type=payload.task_type,
                project_id=payload.project_id,
                requested_by=actor,
                owner_hash=owner,
                parent_task_id=str(payload.parent_task_id)
                if payload.parent_task_id
                else None,
                parameters=parameters,
                priority=int(payload.priority[-1]),
                status="QUEUED",
                stage="ATTACH" if attached else None,
                progress=None,
                fingerprint=fingerprint,
                idempotency_key=key,
                timeout_seconds=timeout
                or self.settings.agentguard_task_default_timeout,
                max_retries=retries,
                available_at=now,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.flush()
            session.add_all(
                TaskDependency(
                    task_id=row.id, depends_on_task_id=ident, required=required
                )
                for ident, required in refs.items()
            )
            self.emit(session, row, "task_created")
            return summary(row)

    def relation(self, session, ident, project, actor):
        row = self.owned(session, ident, actor)
        if row.project_id != project or row.requested_by != actor:
            raise conflict("关联任务须属于同一项目和申请者。")
        # New immutable edges only point to existing tasks.
        return row

    @staticmethod
    def emit(session, row, kind, attempt=None):
        row.updated_at = utc_now()
        message = MESSAGES[row.status]
        session.add(
            TaskEvent(
                task_id=row.id,
                attempt_id=attempt,
                event_type=kind,
                status=row.status,
                stage=row.stage,
                progress=row.progress,
                message=message,
            )
        )
        if kind != "task_progress":
            session.add(
                TaskLog(
                    task_id=row.id,
                    attempt_id=attempt,
                    message=message,
                    level="ERROR" if row.status in {"FAILED", "TIMEOUT"} else "INFO",
                )
            )

    def transition(self, session, row, status, *, attempt=None, kind=None):
        if status not in TRANSITIONS.get(row.status, set()):
            raise conflict()
        row.status = status
        if status in TERMINAL:
            row.completed_at = utc_now()
        if status == "COMPLETED":
            row.progress = 100
        self.emit(session, row, kind or f"task_{status.lower()}", attempt)

    def attempt(self, session, row):
        return session.scalar(
            select(TaskAttempt).where(
                TaskAttempt.task_id == row.id, TaskAttempt.number == row.attempt_number
            )
        )

    def recover(self):
        with self.write() as session:
            rows = session.scalars(
                select(TaskRecord).where(TaskRecord.status.in_(ACTIVE))
            )
            for row in rows:
                if row.result and row.result.get("observe"):
                    continue
                attempt = self.attempt(session, row)
                row.error_code = "TASK_RESTARTED"
                if attempt:
                    attempt.status, attempt.completed_at = "INTERRUPTED", utc_now()
                    attempt.error_code = row.error_code
                self.transition(
                    session, row, "INTERRUPTED", attempt=attempt.id if attempt else None
                )

    def prune(self):
        cutoff = utc_now() - timedelta(
            days=self.settings.agentguard_task_log_retention_days
        )
        with self.write() as session:
            session.execute(delete(TaskLog).where(TaskLog.created_at < cutoff))
            max_rows = self.settings.agentguard_task_log_max_bytes // 800
            first_removed = session.scalar(
                select(TaskLog.id).order_by(TaskLog.id.desc()).offset(max_rows).limit(1)
            )
            if first_removed:
                session.execute(delete(TaskLog).where(TaskLog.id <= first_removed))
            event_cutoff = utc_now() - timedelta(
                days=self.settings.agentguard_task_event_retention_days
            )
            session.execute(
                delete(TaskEvent).where(TaskEvent.created_at < event_cutoff)
            )

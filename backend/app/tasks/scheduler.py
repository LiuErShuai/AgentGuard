import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from datetime import timedelta
from random import uniform
from threading import Event
from time import monotonic

from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.approvals.policy import CREATE
from app.core.exceptions import AppError
from app.models.project import utc_now
from app.models.task import TaskAttempt, TaskDependency, TaskRecord
from app.tasks.repository import (
    ACTIVE,
    QUEUE,
    RETRYABLE,
    TERMINAL,
    conflict,
    summary,
)
from app.tasks.schemas import TaskType

LOG = logging.getLogger(__name__)
TRANSIENT = {
    "TASK_RESOURCE_BUSY",
    "GIT_BUSY",
    "ANALYSIS_BUSY",
    "DEPENDENCY_ANALYSIS_BUSY",
}


@dataclass(frozen=True)
class Handler:
    task_type: TaskType
    schema: type
    validate: object
    run: object
    resource: str = "GENERAL"
    threaded: bool = True
    replay_safe: bool = False
    observe: object = None
    stop: object = None
    attached: bool = False
    cooperative: bool = False

    @property
    def cancellable(self):
        return self.cooperative or (not self.threaded and not self.observe)


class TaskRegistry:
    def __init__(self):
        self.handlers = {}

    def register(self, handler):
        if handler.task_type in self.handlers:
            raise ValueError(f"Duplicate task handler {handler.task_type}")
        self.handlers[handler.task_type] = handler

    def get(self, task_type):
        if task_type not in self.handlers:
            raise AppError("TASK_TYPE_UNAVAILABLE", "该任务类型当前不可提交。", 422)
        return self.handlers[task_type]


@dataclass(frozen=True)
class TaskContext:
    task_id: str
    project_id: int
    actor: str
    owner_hash: str | None
    parameters: dict
    attempt_id: int
    timeout: int
    cancelled: Event
    publish: object
    optional_failed: bool = False

    def check_cancel(self):
        if self.cancelled.is_set():
            raise TaskCancelled

    def checkpoint(self, stage, completed, total):
        self.check_cancel()
        self.publish(self, stage, completed, total)


class TaskCancelled(Exception):
    pass


class RunnerLock:
    def __init__(self, path):
        self.path, self.file = path, None

    def acquire(self):
        self.file = self.path.open("a+b")
        try:
            self.file.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.close()
            return False
        return True

    def close(self):
        if self.file:
            self.file.close()
            self.file = None


class TaskScheduler:
    def __init__(self, repo, registry, limits):
        self.repo, self.registry, self.limits = repo, registry, limits
        self.settings = repo.settings
        self.wake = asyncio.Event()
        self.running = {}
        self.contexts = {}
        self.started = set()
        self.enabled = False
        self.sse_connections = 0

    @asynccontextmanager
    async def startup(self):
        lock = RunnerLock(self.repo.database.path.with_suffix(".tasks.lock"))
        loop = None
        try:
            try:
                if await asyncio.to_thread(self.repo.ready) and lock.acquire():
                    if self.settings.agentguard_task_recovery_enabled:
                        await asyncio.to_thread(self.repo.recover)
                    await asyncio.to_thread(self.repo.prune)
                    self.enabled = True
                    loop = asyncio.create_task(self.loop())
            except (OperationalError, OSError):
                LOG.warning("Task scheduler could not open local storage")
            yield
        finally:
            self.enabled = False
            self.wake.set()
            if loop:
                await loop
            if self.running:
                _, pending = await asyncio.wait(
                    list(self.running.values()),
                    timeout=self.settings.agentguard_task_shutdown_timeout,
                )
                if pending:
                    for key, (handler, context) in list(self.contexts.items()):
                        if self.running.get(key) in pending:
                            context.cancelled.set()
                            if not handler.threaded:
                                self.running[key].cancel()
                    await asyncio.gather(*pending, return_exceptions=True)
            lock.close()

    def ready(self):
        if not self.enabled:
            raise AppError(
                "TASK_SCHEDULER_UNAVAILABLE",
                "任务调度未启动，请检查迁移或运行进程。",
                503,
            )

    def create(self, payload, actor, owner_hash):
        self.ready()
        self.repo.directory.require(actor, payload.project_id, CREATE)
        handler = self.registry.get(payload.task_type)
        try:
            params = handler.schema.model_validate(payload.parameters)
        except ValueError as error:
            raise AppError(
                "TASK_PARAMETERS_INVALID", "任务参数不符合该任务类型。", 422
            ) from error
        handler.validate(payload.project_id, params, actor, owner_hash)
        return self.repo.create(
            payload,
            actor,
            owner_hash,
            params.model_dump(mode="json"),
            self.settings.agentguard_task_max_retries if handler.replay_safe else 0,
            attached=handler.attached,
            timeout=(
                self.settings.agentguard_report_timeout_seconds
                if payload.task_type == TaskType.REPORT_GENERATION
                else None
            ),
        )

    def allowed(self, row):
        return bool(
            self.repo.directory.roles(row.requested_by, row.project_id) & CREATE
        )

    def claim(self):
        with self.repo.write() as session:
            now = utc_now()
            active = list(
                session.scalars(
                    select(TaskRecord).where(
                        TaskRecord.status.in_({"RUNNING", "CANCELLING"})
                    )
                )
            )
            if len(active) >= self.settings.agentguard_task_max_concurrent:
                return None
            pending = list(
                session.scalars(
                    select(TaskRecord)
                    .where(
                        TaskRecord.status.in_(
                            {"QUEUED", "WAITING_DEPENDENCY", "RETRY_WAITING"}
                        ),
                        TaskRecord.available_at <= now,
                    )
                    .limit(self.settings.agentguard_task_queue_capacity)
                )
            )
            pending.sort(
                key=lambda row: (
                    max(
                        0,
                        row.priority
                        - int((now - row.created_at).total_seconds() // 60),
                    ),
                    row.created_at,
                    row.id,
                )
            )
            for row in pending:
                if not self.allowed(row) or row.task_type not in self.registry.handlers:
                    row.error_code = "TASK_ACCESS_REVOKED"
                    self.repo.transition(session, row, "BLOCKED")
                    continue
                handler = self.registry.get(row.task_type)
                if (
                    sum(item.project_id == row.project_id for item in active)
                    >= self.settings.agentguard_task_max_per_project
                ):
                    continue
                if (
                    sum(
                        self.registry.get(item.task_type).resource == handler.resource
                        for item in active
                        if item.task_type in self.registry.handlers
                    )
                    >= self.limits[handler.resource]
                ):
                    continue
                dependencies = list(
                    session.execute(
                        select(TaskDependency.required, TaskRecord.status)
                        .join(
                            TaskRecord,
                            TaskRecord.id == TaskDependency.depends_on_task_id,
                        )
                        .where(TaskDependency.task_id == row.id)
                    )
                )
                if any(
                    required and status in TERMINAL - {"COMPLETED"}
                    for required, status in dependencies
                ):
                    row.error_code = "TASK_DEPENDENCY_FAILED"
                    self.repo.transition(session, row, "BLOCKED")
                    continue
                if any(status not in TERMINAL for _, status in dependencies):
                    if row.status != "WAITING_DEPENDENCY":
                        self.repo.transition(session, row, "WAITING_DEPENDENCY")
                    continue
                if row.status == "WAITING_DEPENDENCY":
                    self.repo.transition(session, row, "QUEUED")
                row.attempt_number += 1
                row.started_at = now
                row.stage, row.progress, row.error_code = "DISPATCH", None, None
                attempt = TaskAttempt(
                    task_id=row.id, number=row.attempt_number, status="RUNNING"
                )
                session.add(attempt)
                session.flush()
                self.repo.transition(
                    session, row, "RUNNING", attempt=attempt.id, kind="task_started"
                )
                context = TaskContext(
                    row.id,
                    row.project_id,
                    row.requested_by,
                    row.owner_hash,
                    row.parameters,
                    attempt.id,
                    row.timeout_seconds,
                    Event(),
                    self.report_progress,
                    any(
                        not required and state != "COMPLETED"
                        for required, state in dependencies
                    ),
                )
                return handler, context
        return None

    async def loop(self):
        next_prune = monotonic() + 60
        while self.enabled:
            self.wake.clear()
            try:
                await asyncio.to_thread(self.poll)
                if monotonic() >= next_prune:
                    await asyncio.to_thread(self.repo.prune)
                    next_prune = monotonic() + 60
                while self.enabled and (job := await asyncio.to_thread(self.claim)):
                    handler, context = job
                    work = asyncio.create_task(self.dispatch(handler, context))
                    self.running[context.task_id] = work
                    self.contexts[context.task_id] = (handler, context)
                    work.add_done_callback(
                        lambda done, key=context.task_id: self.finished(key, done)
                    )
            except OperationalError:
                LOG.warning("Task storage temporarily unavailable")
            with suppress(TimeoutError):
                await asyncio.wait_for(self.wake.wait(), timeout=0.4)

    def finished(self, key, task):
        self.running.pop(key, None)
        self.contexts.pop(key, None)
        self.started.discard(key)
        if not task.cancelled() and task.exception():
            LOG.error("Task settlement failed for %s", key)
        self.wake.set()

    async def dispatch(self, handler, ctx):
        try:
            self.started.add(ctx.task_id)
            if ctx.cancelled.is_set() or await asyncio.to_thread(
                self.is_cancelling, ctx.task_id
            ):
                raise TaskCancelled
            params = handler.schema.model_validate(ctx.parameters)
            if handler.threaded:
                op = asyncio.create_task(
                    asyncio.to_thread(self.work_sync, handler, ctx, params)
                )
                try:
                    result = await asyncio.wait_for(
                        asyncio.shield(op), timeout=ctx.timeout
                    )
                except TimeoutError:
                    # The worker may still own a Git child or database resources.
                    ctx.cancelled.set()
                    await asyncio.gather(op, return_exceptions=True)
                    raise
            else:
                async with asyncio.timeout(ctx.timeout):
                    handler.validate(ctx.project_id, params, ctx.actor, ctx.owner_hash)
                    result = await handler.run(ctx, params)
            status = result.get("task_status", "COMPLETED")
            if ctx.optional_failed and status == "COMPLETED":
                status = "PARTIAL"
            await asyncio.to_thread(self.settle, ctx, status, result=result)
        except TimeoutError:
            await asyncio.to_thread(
                self.settle, ctx, "TIMEOUT", code="TASK_EXECUTION_TIMEOUT"
            )
        except (TaskCancelled, asyncio.CancelledError):
            status = "CANCELLED" if self.enabled else "INTERRUPTED"
            await asyncio.to_thread(self.settle, ctx, status)
        except AppError as error:
            await asyncio.to_thread(
                self.settle,
                ctx,
                "BLOCKED" if error.status_code in {403, 404, 422} else "FAILED",
                code=error.code,
                transient=error.code in TRANSIENT,
            )
        except Exception:
            LOG.warning("Task handler failed for %s", ctx.task_id)
            await asyncio.to_thread(
                self.settle, ctx, "FAILED", code="TASK_HANDLER_FAILED"
            )

    @staticmethod
    def work_sync(handler, ctx, params):
        handler.validate(ctx.project_id, params, ctx.actor, ctx.owner_hash)
        return handler.run(ctx, params)

    def is_cancelling(self, ident):
        with self.repo.database.session() as session:
            return session.get(TaskRecord, ident).status == "CANCELLING"

    async def signal_cancel(self, ident):
        if ident in self.contexts:
            handler, ctx = self.contexts[ident]
            if handler.cancellable:
                ctx.cancelled.set()
                work = self.running[ident]
                if (
                    not handler.cooperative
                    and ident in self.started
                    and not work.done()
                ):
                    work.cancel()
                return
        with self.repo.database.session() as session:
            row = session.get(TaskRecord, ident)
            handler = self.registry.get(row.task_type)
            if row.status != "CANCELLING" or not row.result or not handler.stop:
                return
            args = (row.result["id"], row.requested_by, row.owner_hash)
        try:
            await handler.stop(*args)
        except AppError:
            await asyncio.to_thread(self.poll)
            if self.is_cancelling(ident):
                raise

    def report_progress(self, ctx, stage, completed, total):
        with self.repo.write() as session:
            row = session.get(TaskRecord, ctx.task_id)
            if not row or row.status != "RUNNING":
                return
            if stage == "AST_PERSIST":
                progress = 95
            elif stage == "AST_FILES":
                progress = int(completed * 95 / total) if total else None
            else:
                progress = min(99, int(completed * 100 / total)) if total else None
            if (stage, progress) != (row.stage, row.progress):
                row.stage, row.progress = stage, progress
                self.repo.emit(session, row, "task_progress", ctx.attempt_id)

    def settle(self, ctx, status, *, result=None, code=None, transient=False):
        with self.repo.write() as session:
            row, attempt = (
                session.get(TaskRecord, ctx.task_id),
                session.get(TaskAttempt, ctx.attempt_id),
            )
            if (
                not row
                or row.status not in {"RUNNING", "CANCELLING"}
                or row.attempt_number != attempt.number
            ):
                return
            if result is not None:
                row.result = result
                if result.get("observe"):
                    row.stage = "BUSINESS_RESOURCE"
                    self.repo.emit(session, row, "task_linked", attempt.id)
                    return
            row.error_code = code
            attempt.status, attempt.error_code, attempt.completed_at = (
                status,
                code,
                utc_now(),
            )
            if (
                transient
                and row.status == "RUNNING"
                and row.attempt_number <= row.max_retries
            ):
                row.available_at = utc_now() + timedelta(
                    seconds=2 ** (row.attempt_number - 1) + uniform(0, 0.5)
                )
                self.repo.transition(session, row, "RETRY_WAITING", attempt=attempt.id)
            else:
                self.repo.transition(session, row, status, attempt=attempt.id)

    def poll(self):
        with self.repo.database.session() as session:
            rows = [
                (row.id, row.task_type, row.result)
                for row in session.scalars(
                    select(TaskRecord).where(TaskRecord.status.in_(ACTIVE))
                )
                if row.result and row.result.get("observe")
            ]
        for ident, task_type, reference in rows:
            handler = self.registry.handlers.get(task_type)
            if handler and handler.observe:
                self.update_observed(ident, handler, reference)

    def update_observed(self, ident, handler, reference):
        with self.repo.write() as session:
            row = session.get(TaskRecord, ident)
            if row.status not in ACTIVE or row.result != reference:
                return
            attempt = self.repo.attempt(session, row)
            try:
                status, stage, progress, business = handler.observe(
                    session, row, reference
                )
            except AppError as error:
                status, stage, progress, business = (
                    "BLOCKED",
                    row.stage,
                    row.progress,
                    error.code,
                )
            was_changed = (
                row.stage,
                row.progress,
                reference.get("business_status"),
            ) != (stage, progress, business)
            row.stage, row.progress = stage, progress
            row.result = {**reference, "business_status": business}
            if row.status == "CANCELLING" and status not in TERMINAL:
                return
            if status != row.status:
                if status in TERMINAL:
                    attempt.status, attempt.completed_at = status, utc_now()
                self.repo.transition(session, row, status, attempt=attempt.id)
            elif was_changed:
                self.repo.emit(session, row, "task_progress", attempt.id)

    def action(self, ident, actor, action):
        self.ready()
        with self.repo.write() as session:
            row = self.repo.owned(session, ident, actor, mutate=True)
            handler = self.registry.get(row.task_type)
            if action == "cancel":
                rows = [row]
                for item in rows:
                    rows.extend(
                        session.scalars(
                            select(TaskRecord).where(
                                TaskRecord.parent_task_id == item.id
                            )
                        )
                    )
                cancelling = []
                for item in rows:
                    if item.status in TERMINAL or item.status == "CANCELLING":
                        continue
                    if item.status in QUEUE:
                        self.repo.transition(session, item, "CANCELLED")
                        continue
                    operation = self.registry.get(item.task_type)
                    if not operation.cancellable and not (
                        operation.stop and item.result
                    ):
                        raise conflict(
                            "原业务处理器不支持此处取消，请使用原业务入口。",
                            "TASK_CANCEL_UNSUPPORTED",
                        )
                    self.repo.transition(session, item, "CANCELLING")
                    cancelling.append(item.id)
                result = summary(row)
                return result, cancelling
            if action == "retry":
                if (
                    row.status not in RETRYABLE
                    or not handler.replay_safe
                    or row.attempt_number > row.max_retries
                ):
                    raise conflict("当前任务不能安全重试。")
                row.result, row.completed_at, row.started_at, row.progress = (
                    None,
                    None,
                    None,
                    None,
                )
                row.stage, row.error_code, row.available_at = None, None, utc_now()
                self.repo.transition(
                    session, row, "QUEUED", kind="task_retry_requested"
                )
            elif action == "pause":
                self.repo.transition(session, row, "PAUSED")
            elif action == "resume":
                if row.status != "PAUSED":
                    raise conflict("业务审批和工作流恢复由原接口处理。")
                self.repo.transition(session, row, "QUEUED", kind="task_resumed")
            return summary(row), []

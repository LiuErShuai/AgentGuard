import asyncio
import logging
from contextlib import AsyncExitStack, asynccontextmanager
from hashlib import sha256
from uuid import uuid4

import aiosqlite
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from sqlalchemy import delete, inspect, select, update
from sqlalchemy.exc import SQLAlchemyError

from app.agents.graph import build_change_safety_graph, make_report
from app.agents.registry import AgentManager, AgentRegistry
from app.agents.schemas import WorkflowRequest
from app.core.exceptions import AppError
from app.llm.tools import resolve_scope
from app.models.approval import ApprovalRequest
from app.models.git_history import ComparisonRecord
from app.models.project import utc_now
from app.models.workflow import (
    AgentExecution,
    AgentFinding,
    WorkflowEvent,
    WorkflowEvidence,
    WorkflowRun,
)
from app.schemas.llm import Scope

LOG = logging.getLogger(__name__)
TERMINAL = {"COMPLETED", "PARTIAL", "FAILED", "CANCELLED"}
STEPS = {
    "validate_request": 5,
    "load_analysis_context": 10,
    "supervisor_planner": 20,
    "dispatch_agents": 30,
    "specialist_worker": 35,
    "aggregate_results": 55,
    "evidence_validator": 65,
    "risk_assessment": 75,
    "review_agent": 85,
    "targeted_reanalysis": 87,
    "pause_for_review": 92,
    "finalize_report": 99,
}
MESSAGES = {
    "workflow_started": "工作流已启动",
    "workflow_resumed": "已恢复工作流",
    "workflow_paused": "等待恢复",
    "workflow_completed": "工作流已结束",
    "workflow_cancelled": "工作流已取消",
    "workflow_failed": "工作流执行失败",
    "node_started": "进入工作流节点",
    "node_completed": "完成工作流节点",
    "agent_started": "Agent 已启动",
    "agent_completed": "Agent 已结束",
    "agent_failed": "Agent 未完成",
}


class StoredOwner:
    def __init__(self, digest):
        self.digest = digest


def owner_digest(owner):
    if isinstance(owner, StoredOwner):
        return owner.digest
    return sha256(owner.encode("ascii")).hexdigest()


def run_data(row):
    keys = (
        "id",
        "project_id",
        "comparison_id",
        "commit_sha",
        "status",
        "current_node",
        "progress",
        "error_code",
        "started_at",
        "completed_at",
        "created_at",
    )
    result = {key: getattr(row, key) for key in keys}
    result["duration_ms"] = (
        int((row.completed_at - row.started_at).total_seconds() * 1000)
        if row.completed_at and row.started_at
        else None
    )
    return result


def event_data(row, project_id):
    return {
        "event_id": row.id,
        "workflow_run_id": row.run_id,
        "project_id": project_id,
        "event_type": row.event_type,
        "node_name": row.node_name,
        "agent_name": row.agent_name,
        "status": row.status,
        "progress": row.progress,
        "message": row.message,
        "timestamp": row.created_at.isoformat() + "Z",
    }


def execution_data(row):
    return {
        key: getattr(row, key)
        for key in (
            "agent_name",
            "attempt",
            "status",
            "prompt_id",
            "prompt_version",
            "model",
            "request_id",
            "error_code",
            "usage",
            "tools",
            "result",
            "duration_ms",
            "created_at",
        )
    }


class WorkflowService:
    def __init__(self, database, settings, llm):
        self.database, self.settings, self.llm = database, settings, llm
        self.registry = AgentRegistry(
            disabled=settings.agentguard_langgraph_disabled_agents
        )
        self.manager = AgentManager(llm, self.registry)
        self.tasks = {}
        self.cancelling = set()
        self.graph = None
        self.checkpointer = None

    @asynccontextmanager
    async def startup(self):
        async with AsyncExitStack() as stack:
            try:
                await self.open_checkpoint(stack)
            except (OSError, aiosqlite.Error, SQLAlchemyError):
                self.graph = None
                self.checkpointer = None
                LOG.error("Workflow checkpoint unavailable")
            try:
                yield
            finally:
                tasks = list(self.tasks.values())
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                self.graph = None

    async def open_checkpoint(self, stack):
        with self.database.session() as session:
            if not inspect(session.connection()).has_table("agent_workflow_runs"):
                return
        path = self.settings.agentguard_langgraph_checkpoint_db_path
        if (
            "agentguard_langgraph_checkpoint_db_path"
            not in self.settings.model_fields_set
        ):
            path = self.database.path.with_suffix(".workflows.db")
        if path.resolve() == self.database.path.resolve():
            raise OSError("Checkpoint path equals business database")
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = await stack.enter_async_context(aiosqlite.connect(path))
        saver = AsyncSqliteSaver(
            connection, serde=JsonPlusSerializer(allowed_msgpack_modules=[])
        )
        await saver.setup()
        with self.database.session() as session:
            session.execute(
                update(WorkflowRun)
                .where(WorkflowRun.status.in_(["RUNNING", "PENDING"]))
                .values(status="PAUSED", error_code="WORKFLOW_INTERRUPTED")
            )
            session.execute(
                update(AgentExecution)
                .where(AgentExecution.status == "RUNNING")
                .values(status="FAILED", error_code="WORKFLOW_INTERRUPTED")
            )
            session.commit()
        self.graph = build_change_safety_graph(self, saver)
        self.checkpointer = saver

    def ready(self):
        if self.graph is None:
            raise AppError(
                "WORKFLOW_UNAVAILABLE",
                "工作流数据库未就绪，请检查迁移与 Checkpoint 配置。",
                503,
            )

    def validate(self, payload):
        request = WorkflowRequest.model_validate(payload)
        self.llm.guard_text(request.question)
        if any(not self.registry.enabled(name) for name in request.agents):
            raise AppError("WORKFLOW_AGENT_UNKNOWN", "请求包含未启用的角色。", 422)
        with self.database.session() as session:
            scope = resolve_scope(
                session,
                Scope.model_validate(
                    request.model_dump(include=set(Scope.model_fields))
                ),
            )
            comparison = session.get(ComparisonRecord, scope.comparison_id)
            if (
                comparison.status not in {"completed", "partial"}
                or scope.commit_sha != comparison.target_commit_sha
            ):
                raise AppError(
                    "WORKFLOW_COMPARISON_SCOPE",
                    "请选择已完成的比较记录及其目标提交。",
                    422,
                )
        return scope

    @staticmethod
    def config(run_id):
        return {"configurable": {"thread_id": run_id}, "recursion_limit": 60}

    def owned(self, session, run_id, owner):
        row = session.scalar(
            select(WorkflowRun).where(
                WorkflowRun.id == run_id, WorkflowRun.owner_hash == owner_digest(owner)
            )
        )
        if row is None:
            raise AppError(
                "WORKFLOW_NOT_FOUND", "工作流不存在或当前会话无权读取。", 404
            )
        return row

    def start(self, request, owner):
        self.ready()
        self.llm.manager.require()
        self.llm.manager.require_capability("structured")
        self.capacity()
        payload = request.model_dump(mode="json")
        scope = self.validate(payload).model_dump(mode="json")
        ident = str(uuid4())
        with self.database.session() as session:
            row = WorkflowRun(
                id=ident,
                owner_hash=owner_digest(owner),
                project_id=scope["project_id"],
                comparison_id=scope["comparison_id"],
                commit_sha=scope["commit_sha"],
                scope=scope,
                status="PENDING",
            )
            session.add(row)
            session.commit()
            result = run_data(row)
        self.schedule(ident, {"run_id": ident, "scope": scope, "request": payload})
        return result

    def capacity(self, ident=None):
        if (
            ident in self.tasks
            or len(self.tasks)
            >= self.settings.agentguard_langgraph_max_active_workflows
        ):
            raise AppError("WORKFLOW_BUSY", "工作流已运行或达到并发上限。", 409)

    def schedule(self, ident, payload, event="workflow_started"):
        self.tasks[ident] = asyncio.create_task(self.run(ident, payload, event))

    def emit(
        self,
        ident,
        event,
        *,
        status=None,
        node=None,
        agent=None,
        message=None,
        code=None,
    ):
        with self.database.session() as session:
            row = session.get(WorkflowRun, ident)
            if row is None:
                return
            if node:
                row.current_node = node
                row.progress = max(row.progress, STEPS.get(node, 0))
            if status:
                row.status = status
                row.error_code = code
                if status in TERMINAL:
                    row.completed_at = utc_now()
                if status in {"COMPLETED", "PARTIAL"}:
                    row.progress = 100
                if status == "RUNNING":
                    row.started_at = row.started_at or utc_now()
                    row.completed_at = None
            session.add(
                WorkflowEvent(
                    run_id=ident,
                    event_type=event,
                    node_name=node or row.current_node,
                    agent_name=agent,
                    status=status or row.status,
                    progress=row.progress,
                    message=(message or MESSAGES.get(event, event))[:200],
                )
            )
            session.commit()

    def agent_record(self, ident, name, attempt):
        with self.database.session() as session:
            record = session.scalar(
                select(AgentExecution).where(
                    AgentExecution.run_id == ident,
                    AgentExecution.agent_name == name,
                    AgentExecution.attempt == attempt,
                )
            )
            if record is None:
                return None
            result = execution_data(record)
            if record.result:
                result.update(record.result)
            return result

    def record_agent(self, ident, agent, attempt, output):
        status = output["status"]
        with self.database.session() as session:
            row = session.scalar(
                select(AgentExecution).where(
                    AgentExecution.run_id == ident,
                    AgentExecution.agent_name == agent.name,
                    AgentExecution.attempt == attempt,
                )
            )
            if row is None:
                row = AgentExecution(
                    run_id=ident,
                    agent_name=agent.name,
                    attempt=attempt,
                    prompt_id=agent.prompt_id,
                    prompt_version=1,
                )
                session.add(row)
            row.status = status
            row.result = {
                key: output[key]
                for key in ("result", "evidence", "warnings")
                if key in output
            } or None
            row.tools = output.get("tools", [])
            row.usage = output.get("usage")
            row.error_code = output.get("error_code")
            row.duration_ms = output.get("duration_ms")
            row.request_id = output.get("request_id")
            row.model = output.get("model")
            session.commit()
        event = (
            "agent_started"
            if status == "RUNNING"
            else (
                "agent_completed"
                if status in {"COMPLETED", "PARTIAL"}
                else "agent_failed"
            )
        )
        self.emit(ident, event, agent=agent.name, message=f"{agent.label} · {status}")

    def persist_report(self, ident, report):
        with self.database.session() as session:
            run = session.get(WorkflowRun, ident)
            if run is None:
                return
            run.report = report
            session.execute(delete(AgentFinding).where(AgentFinding.run_id == ident))
            session.execute(
                delete(WorkflowEvidence).where(WorkflowEvidence.run_id == ident)
            )
            session.add_all(
                [
                    AgentFinding(
                        run_id=ident, finding_id=row["finding_id"], finding=row
                    )
                    for row in report["risk_findings"]
                ]
                + [
                    WorkflowEvidence(
                        run_id=ident, evidence_id=row["evidence_id"], evidence=row
                    )
                    for row in report["evidence_registry"]
                ]
            )
            session.commit()

    async def run(self, ident, payload, event):
        config = self.config(ident)
        try:
            self.emit(ident, event, status="RUNNING")
            async with asyncio.timeout(
                self.settings.agentguard_langgraph_workflow_timeout
            ):
                result = await self.graph.ainvoke(payload, config, durability="sync")
                if result.get("__interrupt__"):
                    self.persist_report(ident, make_report(result, status="PAUSED"))
                    self.emit(
                        ident,
                        "workflow_paused",
                        status="PAUSED",
                        node="pause_for_review",
                    )
                    return
                report = result["report"]
                self.persist_report(ident, report)
                status = report["overall_status"]
                self.emit(
                    ident,
                    "workflow_failed" if status == "FAILED" else "workflow_completed",
                    status=status,
                    code=report["limitations"][0]
                    if status == "FAILED" and report["limitations"]
                    else None,
                )
        except asyncio.CancelledError:
            if ident not in self.cancelling:
                self.emit(
                    ident,
                    "workflow_paused",
                    status="PAUSED",
                    code="WORKFLOW_INTERRUPTED",
                )
            raise
        except Exception as error:
            code = (
                "WORKFLOW_TIMEOUT"
                if isinstance(error, TimeoutError)
                else getattr(error, "code", "WORKFLOW_FAILED")
            )
            LOG.warning("Workflow %s ended with %s", ident, code)
            try:
                snapshot = await self.graph.aget_state(config)
                if snapshot.values.get("scope"):
                    state = snapshot.values
                    state["errors"] = [*state.get("errors", []), code]
                    self.persist_report(ident, make_report(state, status="FAILED"))
            except Exception:
                LOG.warning("Workflow %s could not read recovery state", ident)
            self.emit(ident, "workflow_failed", status="FAILED", code=code)
        finally:
            self.tasks.pop(ident, None)

    async def resume(self, ident, owner, request):
        self.ready()
        self.capacity(ident)
        with self.database.session() as session:
            row = self.owned(session, ident, owner)
            if inspect(session.connection()).has_table(
                "approval_requests"
            ) and session.scalar(
                select(ApprovalRequest.id)
                .where(ApprovalRequest.workflow_run_id == ident)
                .limit(1)
            ):
                raise AppError(
                    "WORKFLOW_APPROVAL_MANAGED",
                    "此工作流的恢复由人工审批服务管理。",
                    409,
                )
            if row.status not in {"PAUSED", "FAILED"}:
                raise AppError("WORKFLOW_NOT_PAUSED", "当前工作流无法恢复。", 409)
            recovery = (
                row.status == "PAUSED" and row.error_code == "WORKFLOW_INTERRUPTED"
            )
        snapshot = await self.graph.aget_state(self.config(ident))
        self.capacity(ident)
        if not snapshot.next and not (recovery and snapshot.values.get("report")):
            raise AppError("WORKFLOW_CHECKPOINT_MISSING", "无可恢复的检查点。", 409)
        if snapshot.values.get("request"):
            self.validate(snapshot.values["request"])
        payload = Command(resume=request.model_dump()) if snapshot.interrupts else None
        self.schedule(ident, payload, event="workflow_resumed")

    async def cancel(self, ident, owner):
        with self.database.session() as session:
            row = self.owned(session, ident, owner)
            if row.status in TERMINAL:
                raise AppError("WORKFLOW_TERMINAL", "工作流已结束。", 409)
        task = self.tasks.get(ident)
        if task:
            self.cancelling.add(ident)
            try:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                self.tasks.pop(ident, None)
            finally:
                self.cancelling.discard(ident)
        with self.database.session() as session:
            session.execute(
                update(AgentExecution)
                .where(
                    AgentExecution.run_id == ident, AgentExecution.status == "RUNNING"
                )
                .values(status="FAILED", error_code="WORKFLOW_CANCELLED")
            )
            session.commit()
        self.emit(ident, "workflow_cancelled", status="CANCELLED")

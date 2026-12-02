import asyncio
import logging
from contextlib import asynccontextmanager
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError

from app.approvals.audit import append_event
from app.approvals.policy import MANAGE
from app.approvals.service import TERMINAL, conflict, summary
from app.core.exceptions import AppError
from app.models.approval import ApprovalRequest

LOG = logging.getLogger(__name__)


class ApprovalState(TypedDict, total=False):
    context: dict
    outcome: str


class ApprovalRuntime:
    def __init__(self, service, workflows):
        self.service, self.workflows = service, workflows
        self.graph = None
        self.lock = asyncio.Lock()

    @asynccontextmanager
    async def startup(self):
        task = None
        if (
            self.workflows.checkpointer
            and self.service.settings.agentguard_approval_enabled
        ):
            try:
                with self.service.database.session() as session:
                    ready = inspect(session.connection()).has_table("approval_requests")
            except SQLAlchemyError:
                ready = False
            if ready:
                builder = StateGraph(ApprovalState)
                builder.add_node("approval_gate", self.gate)
                builder.add_edge(START, "approval_gate")
                builder.add_edge("approval_gate", END)
                self.graph = builder.compile(checkpointer=self.workflows.checkpointer)
                task = asyncio.create_task(self.poll())
        try:
            yield
        finally:
            if task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    @staticmethod
    def config(ident):
        return {"configurable": {"thread_id": "approval:" + ident}}

    @staticmethod
    def binding(row):
        context = {
            key: getattr(row, key)
            for key in (
                "id",
                "workflow_run_id",
                "project_id",
                "comparison_id",
                "assessment_id",
                "commit_sha",
                "report_id",
                "report_version",
                "report_hash",
                "version",
            )
        }
        if binding := row.snapshot.get("remediation"):
            context["remediation"] = binding
        return context

    async def gate(self, state):
        context = state["context"]
        decision = interrupt(context)
        with self.service.database.session() as session:
            task = session.get(ApprovalRequest, context["id"])
            if (
                task is None
                or task.status not in TERMINAL
                or context != self.binding(task)
                or decision
                != {
                    "approval_id": task.id,
                    "status": task.status,
                }
            ):
                raise conflict("APPROVAL_RESUME_BINDING", "审批与检查点不匹配。")
            if task.status == "APPROVED":
                self.service.report(session, task)
        return {"outcome": decision["status"]}

    def pending_ids(self):
        with self.service.database.session() as session:
            return list(
                session.scalars(
                    select(ApprovalRequest.id)
                    .where(
                        (ApprovalRequest.checkpoint_status == "PENDING")
                        | (
                            (ApprovalRequest.checkpoint_status == "PAUSED")
                            & ApprovalRequest.status.in_(TERMINAL)
                        ),
                    )
                    .order_by(ApprovalRequest.created_at)
                    .limit(20)
                )
            )

    async def poll(self):
        while True:
            try:
                await asyncio.to_thread(self.service.maintenance)
                for ident in await asyncio.to_thread(self.pending_ids):
                    try:
                        await self.sync(ident)
                    except Exception:
                        LOG.warning(
                            "Approval checkpoint transient failure for %s", ident
                        )
            except Exception:
                LOG.warning("Approval maintenance temporarily unavailable")
            await asyncio.sleep(2)

    async def manual(self, ident, actor):
        with self.service.database.session() as session:
            row = self.service.owned(session, ident, actor)
            if actor != row.requested_by:
                self.service.directory.require(actor, row.project_id, MANAGE)
            if row.status != "APPROVED":
                raise conflict("APPROVAL_RESUME_DENIED", "仅已批准的任务可主动恢复。")
            self.service.report(session, row)
        return await self.sync(str(ident))

    async def sync(self, ident):
        if self.graph is None:
            raise AppError("APPROVAL_CHECKPOINT_UNAVAILABLE", "审批检查点未就绪。", 503)
        async with (
            self.lock,
            asyncio.timeout(self.service.settings.agentguard_approval_resume_timeout),
        ):
            config = self.config(ident)
            with self.service.database.session() as session:
                row = session.get(ApprovalRequest, ident)
                if row is None:
                    raise conflict()
                if row.checkpoint_status in {"RESUMED", "CLOSED", "STALE"}:
                    return summary(row)
                context, status = self.binding(row), row.status
            state = await self.graph.aget_state(config)
            if not state.values:
                await self.graph.ainvoke(
                    {"context": context}, config, durability="sync"
                )
                self.mark(ident, "PAUSED", "WORKFLOW_PAUSED")
                state = await self.graph.aget_state(config)
            if state.values.get("context") != context:
                self.mark(ident, "STALE", "WORKFLOW_BINDING_MISMATCH")
                raise conflict("APPROVAL_RESUME_BINDING", "审批与检查点不匹配。")
            if status not in TERMINAL:
                return self.mark(ident, "PAUSED", "WORKFLOW_PAUSED")
            if state.interrupts:
                try:
                    result = await self.graph.ainvoke(
                        Command(resume={"approval_id": ident, "status": status}),
                        config,
                        durability="sync",
                    )
                    if result.get("outcome") != status:
                        raise conflict()
                except AppError as error:
                    if error.code == "APPROVAL_STALE_REPORT":
                        return self.mark(ident, "STALE", "WORKFLOW_RESUME_STALE")
                    raise
            elif state.values.get("outcome") != status:
                raise conflict("APPROVAL_RESUME_BINDING", "审批与检查点不匹配。")
            return self.mark(
                ident,
                "RESUMED" if status == "APPROVED" else "CLOSED",
                "WORKFLOW_RESUMED" if status == "APPROVED" else "WORKFLOW_CLOSED",
            )

    def mark(self, ident, value, event):
        with self.service.transaction() as session:
            row = session.get(ApprovalRequest, ident)
            if row.checkpoint_status != value:
                row.checkpoint_status = value
                append_event(session, row.project_id, "system", event, row=row)
            return summary(row)

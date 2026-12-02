import asyncio
from uuid import UUID, uuid4

from pydantic import RootModel
from sqlalchemy import select

from app.agents.schemas import WorkflowRequest
from app.agents.service import StoredOwner
from app.approvals.policy import MANAGE
from app.core.exceptions import AppError
from app.knowledge.loaders import files_at, safe_path
from app.models.git_history import ChangeFileRecord, ComparisonRecord
from app.models.knowledge import KnowledgeBase, KnowledgeIndexJob
from app.models.llm import LLMCallLog
from app.models.structure import StructureAnalysisRecord
from app.models.task import ComparisonTestPlan
from app.remediation.schemas import AIRequest
from app.reports.schemas import ReportBuild, ReportExport
from app.risk_engine.schemas import AssessmentRequest
from app.schemas.dependency import DependencyCreate
from app.schemas.git_history import ComparisonCreate
from app.schemas.knowledge import IndexRequest
from app.schemas.llm import Closed, Id
from app.services.dependency_service import DependencyService
from app.services.git_history import GitHistoryService
from app.services.knowledge_service import KnowledgeService
from app.services.structure_service import StructureService
from app.tasks.scheduler import Handler, TaskRegistry
from app.tasks.schemas import TaskType


class GitParameters(Closed):
    comparison: ComparisonCreate


class ComparisonParameters(Closed):
    comparison_id: Id


class GraphParameters(Closed):
    structure_id: Id
    options: DependencyCreate = DependencyCreate()


class IndexParameters(Closed):
    knowledge_base_id: Id
    options: IndexRequest


class LinkedParameters(Closed):
    resource_id: UUID


class PatchParameters(LinkedParameters, AIRequest):
    pass


class ModelParameters(Closed):
    resource_id: Id


class NativeReportParameters(Closed):
    assessment_id: UUID


class ReportParameters(RootModel[NativeReportParameters | ReportBuild | ReportExport]):
    pass


class PlanParameters(ComparisonParameters):
    assessment_id: UUID | None = None


def checked(row, project_id):
    if row is None or row.project_id != project_id:
        raise AppError(
            "TASK_RESOURCE_NOT_FOUND", "业务资源不存在或不属于当前项目。", 404
        )
    return row


def ref(kind, ident, path=None, **data):
    return {"kind": kind, "id": str(ident), "path": path, **data}


def static_result(kind, ident, path, business, **scope):
    status = {"partial": "PARTIAL", "failed": "FAILED"}.get(
        business.lower(), "COMPLETED"
    )
    return ref(kind, ident, path, task_status=status, business_status=business, **scope)


def observe_status(state):
    return {
        "PENDING": "RUNNING",
        "RUNNING": "RUNNING",
        "PAUSED": "WAITING_APPROVAL",
        "COMPLETED": "COMPLETED",
        "PARTIAL": "PARTIAL",
        "CANCELLED": "CANCELLED",
        "FAILED": "FAILED",
    }.get(state.upper(), "BLOCKED")


class BusinessHandlers:
    def __init__(self, state):
        self.state = state
        self.db, self.settings = state.database, state.settings

    @staticmethod
    def noop(project, params, actor, owner):
        pass

    def comparison(self, project, params, actor, owner):
        with self.db.session() as session:
            checked(session.get(ComparisonRecord, params.comparison_id), project)

    def graph_scope(self, project, params, actor, owner):
        with self.db.session() as session:
            row = session.get(StructureAnalysisRecord, params.structure_id)
            checked(
                session.get(ComparisonRecord, row.comparison_id) if row else None,
                project,
            )

    def git(self, ctx, params):
        with self.db.session() as session:
            row = GitHistoryService(session, self.settings).create(
                ctx.project_id, params.comparison
            )
            ident = row.comparison_id
            return static_result(
                "comparison",
                ident,
                f"/changes/{ident}",
                row.status,
                comparison_id=ident,
                commit_sha=row.target_commit_sha,
            )

    def ast(self, ctx, params):
        with self.db.session() as session:
            row = StructureService(session, self.settings).create(
                params.comparison_id,
                progress=ctx.checkpoint,
                check_cancel=ctx.check_cancel,
            )
            return static_result(
                "structure",
                row.id,
                f"/structures/{row.id}",
                row.status,
                comparison_id=row.comparison_id,
                commit_sha=row.target_commit_sha,
            )

    def graph(self, ctx, params):
        with self.db.session() as session:
            row = DependencyService(session, self.settings).create(
                params.structure_id, params.options, self.state.graph_slots
            )
            return static_result(
                "dependency",
                row.id,
                f"/dependencies/{row.id}",
                row.status,
                comparison_id=row.comparison_id,
                commit_sha=row.commit_sha,
            )

    def knowledge_scope(self, project, params, actor, owner):
        with self.db.session() as session:
            checked(session.get(KnowledgeBase, params.knowledge_base_id), project)

    def index(self, ctx, params, *, force=False):
        with self.db.session() as session:
            row = KnowledgeService(session, self.state.knowledge).start(
                params.knowledge_base_id,
                {**params.options.model_dump(), "force": force},
            )
            return ref(
                "knowledge_job",
                row.id,
                f"/knowledge/{row.knowledge_base_id}",
                observe=True,
            )

    def rebuild(self, ctx, params):
        return self.index(ctx, params, force=True)

    @staticmethod
    def knowledge_observe(session, row, reference):
        job = checked(
            session.get(KnowledgeIndexJob, int(reference["id"])), row.project_id
        )
        return observe_status(job.status), "KNOWLEDGE_INDEX", job.progress, job.status

    async def stop_index(self, ident, actor, owner):
        def cancel():
            with self.db.session() as session:
                KnowledgeService(session, self.state.knowledge).cancel(int(ident))

        await asyncio.to_thread(cancel)

    def workflow_scope(self, project, params, actor, owner):
        if params.project_id != project or not owner:
            raise AppError("TASK_WORKFLOW_SCOPE", "工作流项目或会话范围无效。", 403)
        self.state.workflows.validate(params.model_dump())

    async def workflow(self, ctx, params):
        row = self.state.workflows.start(params, StoredOwner(ctx.owner_hash))
        return ref(
            "workflow",
            row["id"],
            f"/agents?run={row['id']}",
            observe=True,
            comparison_id=row["comparison_id"],
            commit_sha=row["commit_sha"],
        )

    def workflow_observe(self, session, row, reference):
        run = checked(
            self.state.workflows.owned(
                session, reference["id"], StoredOwner(row.owner_hash)
            ),
            row.project_id,
        )
        return observe_status(run.status), run.current_node, run.progress, run.status

    async def stop_workflow(self, ident, actor, owner):
        await self.state.workflows.cancel(ident, StoredOwner(owner))

    def risk_scope(self, project, params, actor, owner):
        with self.db.session() as session:
            checked(
                self.state.workflows.owned(
                    session, str(params.workflow_run_id), StoredOwner(owner)
                ),
                project,
            )

    async def risk(self, ctx, params):
        row = await self.state.risk.evaluate(params, StoredOwner(ctx.owner_hash))
        return static_result(
            "risk_assessment", row.id, f"/risks?assessment={row.id}", row.status
        )

    def approval_scope(self, project, params, actor, owner):
        with self.db.session() as session:
            checked(
                self.state.approvals.owned(session, params.resource_id, actor), project
            )

    @staticmethod
    def approval(ctx, params):
        return ref(
            "approval",
            params.resource_id,
            f"/approvals?approval={params.resource_id}",
            observe=True,
        )

    def approval_observe(self, session, row, reference):
        item = checked(
            self.state.approvals.owned(session, reference["id"], row.requested_by),
            row.project_id,
        )
        if item.status in {"PENDING", "IN_REVIEW"} or (
            item.status == "APPROVED"
            and item.checkpoint_status in {"PENDING", "PAUSED"}
        ):
            status = "WAITING_APPROVAL"
        elif item.status == "APPROVED" and item.checkpoint_status == "RESUMED":
            status = "COMPLETED"
        elif item.status == "CANCELLED":
            status = "CANCELLED"
        else:
            status = "BLOCKED"
        return status, item.checkpoint_status, None, item.status

    def model_scope(self, project, params, actor, owner):
        self.state.approvals.directory.require(actor, project, MANAGE)
        with self.db.session() as session:
            checked(session.get(LLMCallLog, params.resource_id), project)

    @staticmethod
    def model(ctx, params):
        return ref("llm_call", params.resource_id, "/llm", observe=True)

    @staticmethod
    def model_observe(session, row, reference):
        call = checked(session.get(LLMCallLog, int(reference["id"])), row.project_id)
        return observe_status(call.status), "MODEL_RESPONSE", None, call.status

    def remediation_scope(self, project, params, actor, owner):
        with self.db.session() as session:
            checked(
                self.state.remediation.owned(session, params.resource_id, actor),
                project,
            )

    def plan(self, ctx, params):
        result = self.state.remediation.plan(params.resource_id, ctx.actor)
        return ref(
            "repair_plan", result["id"], f"/remediations?task={params.resource_id}"
        )

    async def patch(self, ctx, params):
        item = await self.state.remediation.model(
            params.resource_id, ctx.actor, "PATCH", params.include_indexed_context
        )
        return ref("patch", item["id"], f"/remediations?task={params.resource_id}")

    def patch_validation(self, ctx, params):
        service = self.state.remediation
        with self.db.session() as session:
            row = checked(
                service.owned(session, params.resource_id, ctx.actor), ctx.project_id
            )
            service.require(session, row, "PLAN")
            patch = service.version(session, row, "PATCH")
            service.check_digest(patch)
            sources = service.read_sources(
                service.repo(session, row), row.commit_sha, patch.payload["files"]
            )
            service.validate(patch.text, sources)
            return ref(
                "patch",
                patch.id,
                f"/remediations?task={row.id}",
                business_status="VALIDATED",
            )

    @staticmethod
    def remediation(ctx, params):
        return ref(
            "remediation",
            params.resource_id,
            f"/remediations?task={params.resource_id}",
            observe=True,
        )

    def remediation_observe(self, session, row, reference):
        item = checked(
            self.state.remediation.owned(session, reference["id"], row.requested_by),
            row.project_id,
        )
        if item.status == "APPLYING":
            status = "RUNNING"
        elif "WORKSPACE" in item.current and item.status != "CANCELLED":
            status = "COMPLETED"
        else:
            status = "BLOCKED"
        return status, "WORKTREE", None, item.status

    def reassess(self, ctx, params):
        result = self.state.remediation.reassess(params.resource_id, ctx.actor)
        business = result["payload"]["status"]
        return ref(
            "verification_report",
            result["id"],
            f"/remediations?task={params.resource_id}",
            task_status="PARTIAL" if business == "PARTIALLY_VERIFIED" else "COMPLETED",
            business_status=business,
        )

    def assessment_scope(self, project, params, actor, owner):
        with self.db.session() as session:
            checked(
                self.state.risk.owned(
                    session, params.assessment_id, StoredOwner(owner)
                ),
                project,
            )

    def report(self, ctx, params):
        params = params.root
        if isinstance(params, ReportBuild):
            return self.state.reports.generate(ctx, params)
        if isinstance(params, ReportExport):
            return self.state.reports.export(ctx, params)
        row = self.state.risk.create_report(
            params.assessment_id, StoredOwner(ctx.owner_hash)
        )
        return ref("risk_report", row.id, f"/risks?assessment={params.assessment_id}")

    def report_scope(self, project, params, actor, owner):
        params = params.root
        if isinstance(params, ReportBuild):
            self.state.reports.validate_build(project, params, actor, owner)
        elif isinstance(params, ReportExport):
            self.state.reports.validate_export(project, params, actor, owner)
        else:
            self.assessment_scope(project, params, actor, owner)

    def test_scope(self, project, params, actor, owner):
        self.comparison(project, params, actor, owner)
        if params.assessment_id:
            with self.db.session() as session:
                risk = checked(
                    self.state.risk.owned(
                        session, params.assessment_id, StoredOwner(owner)
                    ),
                    project,
                )
                if risk.comparison_id != params.comparison_id:
                    raise AppError(
                        "TASK_TEST_SCOPE", "风险评估须对应同一 Git 比较。", 422
                    )

    def test_plan(self, ctx, params):
        with self.db.session() as session:
            prior = session.scalar(
                select(ComparisonTestPlan).where(
                    ComparisonTestPlan.task_id == ctx.task_id
                )
            )
            if prior:
                return ref(
                    "comparison_test_plan",
                    prior.id,
                    f"/tasks?task={ctx.task_id}",
                    task_status="PARTIAL",
                )
            comparison = checked(
                session.get(ComparisonRecord, params.comparison_id), ctx.project_id
            )
            history = GitHistoryService(session, self.settings)
            project = history.project(ctx.project_id)
            files, truncated = files_at(
                history.reader(project), comparison.target_commit_sha
            )
            changed = [
                row.new_path or row.old_path
                for row in session.scalars(
                    select(ChangeFileRecord)
                    .where(ChangeFileRecord.comparison_id == comparison.id)
                    .limit(200)
                )
            ]
            changed = sorted(set(path for path in changed if path and safe_path(path)))[
                :60
            ]
            tests = [
                item.path
                for item in files
                if safe_path(item.path)
                and (
                    item.path.rsplit("/", 1)[-1].startswith("test_")
                    or item.path.endswith("_test.py")
                )
                and item.path.endswith(".py")
            ][:30]
            related = []
            if params.assessment_id:
                risk = self.state.risk.owned(
                    session, params.assessment_id, StoredOwner(ctx.owner_hash)
                )
                related = risk.result["findings"][:30]
            records = [
                {
                    "kind": "EXISTING_TEST",
                    "priority": "P2",
                    "objective": "复核历史快照中已有的测试。",
                    "basis": candidate,
                    "risk_ids": [],
                    "affected_files": changed,
                    "preconditions": "人工确认测试与变更的关联。",
                    "expected_result": "相关断言满足变更后的预期行为。",
                    "status": "NOT_RUN",
                    "actual_result": None,
                }
                for candidate in tests
            ]
            for finding in related:
                records.append(
                    {
                        "kind": "SUGGESTED_TEST",
                        "priority": {"CRITICAL": "P0", "HIGH": "P1", "LOW": "P3"}.get(
                            finding["score"]["severity"], "P2"
                        ),
                        "objective": finding["title"],
                        "basis": "已保存的风险发现",
                        "risk_ids": [finding["finding_id"]],
                        "affected_files": [
                            path
                            for path in finding["affected_files"]
                            if safe_path(path)
                        ],
                        "preconditions": "复核风险证据并明确回归范围。",
                        "expected_result": "核对风险关联行为和边界。",
                        "status": "NOT_RUN",
                        "actual_result": None,
                    }
                )
            if not records:
                records.append(
                    {
                        "kind": "SUGGESTED_TEST",
                        "priority": "P2",
                        "objective": "复核变更范围的回归场景。",
                        "basis": "Git 比较文件清单",
                        "risk_ids": [],
                        "affected_files": changed,
                        "preconditions": "明确预期行为。",
                        "expected_result": "已有约定可复现。",
                        "status": "NOT_RUN",
                        "actual_result": None,
                    }
                )
            item = ComparisonTestPlan(
                id=str(uuid4()),
                task_id=ctx.task_id,
                comparison_id=comparison.id,
                commit_sha=comparison.target_commit_sha,
                items=records,
            )
            session.add(item)
            session.commit()
            return ref(
                "comparison_test_plan",
                item.id,
                f"/tasks?task={ctx.task_id}",
                task_status="PARTIAL" if truncated else "COMPLETED",
            )

    def registry(self):
        registry = TaskRegistry()
        for handler in (
            Handler(
                TaskType.GIT_ANALYSIS,
                GitParameters,
                self.noop,
                self.git,
                "GIT",
                replay_safe=True,
            ),
            Handler(
                TaskType.AST_ANALYSIS,
                ComparisonParameters,
                self.comparison,
                self.ast,
                "AST",
                replay_safe=True,
                cooperative=True,
            ),
            Handler(
                TaskType.DEPENDENCY_ANALYSIS,
                GraphParameters,
                self.graph_scope,
                self.graph,
                "GRAPH",
                replay_safe=True,
            ),
            Handler(
                TaskType.KNOWLEDGE_INDEX,
                IndexParameters,
                self.knowledge_scope,
                self.index,
                "EMBEDDING",
                observe=self.knowledge_observe,
                stop=self.stop_index,
            ),
            Handler(
                TaskType.KNOWLEDGE_REBUILD,
                IndexParameters,
                self.knowledge_scope,
                self.rebuild,
                "EMBEDDING",
                observe=self.knowledge_observe,
                stop=self.stop_index,
            ),
            Handler(
                TaskType.LLM_ANALYSIS,
                ModelParameters,
                self.model_scope,
                self.model,
                "LLM",
                observe=self.model_observe,
                attached=True,
            ),
            Handler(
                TaskType.AGENT_WORKFLOW,
                WorkflowRequest,
                self.workflow_scope,
                self.workflow,
                "AGENT",
                threaded=False,
                observe=self.workflow_observe,
                stop=self.stop_workflow,
            ),
            Handler(
                TaskType.RISK_ASSESSMENT,
                AssessmentRequest,
                self.risk_scope,
                self.risk,
                "GENERAL",
                threaded=False,
            ),
            Handler(
                TaskType.APPROVAL_WORKFLOW,
                LinkedParameters,
                self.approval_scope,
                self.approval,
                observe=self.approval_observe,
                attached=True,
            ),
            Handler(
                TaskType.REMEDIATION_PLAN,
                LinkedParameters,
                self.remediation_scope,
                self.plan,
            ),
            Handler(
                TaskType.PATCH_GENERATION,
                PatchParameters,
                self.remediation_scope,
                self.patch,
                "LLM",
                threaded=False,
            ),
            Handler(
                TaskType.PATCH_VALIDATION,
                LinkedParameters,
                self.remediation_scope,
                self.patch_validation,
                "GIT",
                replay_safe=True,
            ),
            Handler(
                TaskType.REMEDIATION_EXECUTION,
                LinkedParameters,
                self.remediation_scope,
                self.remediation,
                observe=self.remediation_observe,
                attached=True,
            ),
            Handler(
                TaskType.RISK_REASSESSMENT,
                LinkedParameters,
                self.remediation_scope,
                self.reassess,
            ),
            Handler(
                TaskType.TEST_PLAN_GENERATION,
                PlanParameters,
                self.test_scope,
                self.test_plan,
                "GIT",
                replay_safe=True,
            ),
            Handler(
                TaskType.REPORT_GENERATION,
                ReportParameters,
                self.report_scope,
                self.report,
                "REPORT",
                replay_safe=True,
            ),
        ):
            registry.register(handler)
        return registry

from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select

from app.agents.service import StoredOwner
from app.core.exceptions import AppError
from app.models.approval import ApprovalDecision
from app.models.dependency import (
    DependencyAnalysisRecord,
    DependencyEdgeRecord,
    DependencyNodeRecord,
    ImpactResultRecord,
)
from app.models.git_history import ChangeFileRecord, ComparisonRecord
from app.models.project import Project
from app.models.remediation import RemediationVersion
from app.models.structure import StructureAnalysisRecord
from app.models.task import ComparisonTestPlan
from app.models.workflow import AgentExecution, WorkflowEvent
from app.risk_engine.schemas import RiskAnalysisReport
from app.tasks.repository import utc

KINDS = {
    "CHANGE_ANALYSIS": ("代码变更报告", "comparison"),
    "DEPENDENCY_IMPACT": ("依赖影响报告", "dependency_analysis"),
    "RISK_ASSESSMENT": ("风险评估报告", "risk_report"),
    "TEST_PLAN": ("独立测试计划报告", "comparison_test_plan"),
    "TEST_EXECUTION": ("独立测试状态报告", "comparison_test_plan"),
    "REMEDIATION_VERIFICATION": ("修复验证报告", "remediation_report"),
    "COMPREHENSIVE_ANALYSIS": ("综合分析报告", "comparison"),
}


def absent():
    return AppError("REPORT_SOURCE_NOT_FOUND", "报告来源不存在或不在授权范围内。", 404)


def scope_error():
    return AppError("REPORT_SOURCE_SCOPE", "报告来源必须属于同一比较和目标提交。", 422)


def section(kind, source, state, **data):
    return {"kind": kind, "source_id": str(source), "status": state, "data": data}


def unprovided(kind):
    return {"kind": kind, "source_id": None, "status": "UNAVAILABLE", "data": {}}


def test_totals(items):
    return summarize_tests(Counter(item.get("status", "UNKNOWN") for item in items))


def summarize_tests(counts):
    counts = Counter(counts)
    executed = sum(counts[key] for key in ("PASSED", "FAILED", "ERROR"))
    return {
        "planned": sum(counts.values()),
        "executed": executed,
        "states": dict(counts),
        "pass_rate": round(100 * counts["PASSED"] / executed, 2) if executed else None,
        "execution_coverage": None,
        "code_coverage": None,
    }


@dataclass
class AdapterScope:
    comparison: ComparisonRecord
    project: Project
    resource: object


class ReportAdapters:
    def __init__(self, state):
        self.state = state
        self.db, self.settings = state.database, state.settings

    def scope(self, db, project, params, actor, owner):
        kind = params.report_type
        source = params.source_id
        resource = None
        if kind in {"COMPREHENSIVE_ANALYSIS", "CHANGE_ANALYSIS"}:
            comparison_id = int(source) if source.isdecimal() else None
        elif kind == "DEPENDENCY_IMPACT":
            resource = (
                db.get(DependencyAnalysisRecord, int(source))
                if source.isdecimal()
                else None
            )
            comparison_id = resource.comparison_id if resource else None
        elif kind in {"TEST_PLAN", "TEST_EXECUTION"}:
            resource = self.plan_owned(db, source, actor)
            comparison_id = resource.comparison_id
        elif kind == "RISK_ASSESSMENT":
            resource = self.risk_owned(db, source, owner)
            comparison_id = resource.assessment.comparison_id
        else:
            version, row = self.remediation_owned(db, source, actor)
            resource = (version, row)
            comparison_id = row.source["comparison_id"]
        comparison = db.get(ComparisonRecord, comparison_id) if comparison_id else None
        actual_project = db.get(Project, project)
        if not actual_project or not comparison or comparison.project_id != project:
            raise absent()
        if kind == "RISK_ASSESSMENT":
            self.same(
                comparison,
                resource.assessment.project_id,
                resource.assessment.comparison_id,
                resource.assessment.commit_sha,
            )
        elif kind == "DEPENDENCY_IMPACT":
            self.same(
                comparison,
                resource.project_id,
                resource.comparison_id,
                resource.commit_sha,
            )
        elif kind in {"TEST_PLAN", "TEST_EXECUTION"}:
            self.same(comparison, project, resource.comparison_id, resource.commit_sha)
        elif kind == "REMEDIATION_VERIFICATION":
            self.same(
                comparison,
                resource[1].project_id,
                comparison_id,
                resource[1].commit_sha,
            )
        if kind != "COMPREHENSIVE_ANALYSIS" and any(
            (
                params.risk_report_id,
                params.test_plan_id,
                params.approval_id,
                params.remediation_report_id,
            )
        ):
            raise AppError("REPORT_SOURCE_OPTIONS", "附加来源仅适用于综合报告。", 422)
        return AdapterScope(comparison, actual_project, resource)

    @staticmethod
    def same(comparison, project, comparison_id, sha):
        if (project, comparison_id, sha) != (
            comparison.project_id,
            comparison.id,
            comparison.target_commit_sha,
        ):
            raise scope_error()

    def plan_owned(self, db, ident, actor):
        plan = db.get(ComparisonTestPlan, str(ident))
        if not plan:
            raise absent()
        task = self.state.tasks.repo.owned(db, plan.task_id, actor)
        comparison = db.get(ComparisonRecord, plan.comparison_id)
        if not comparison or comparison.project_id != task.project_id:
            raise absent()
        return plan

    def risk_owned(self, db, ident, owner):
        row = self.state.risk.report_owned(db, ident, StoredOwner(owner))
        return RiskAnalysisReport.model_validate_json(row.json_body)

    def remediation_owned(self, db, ident, actor):
        version = db.get(RemediationVersion, str(ident))
        if not version or version.kind != "REPORT":
            raise absent()
        row = self.state.remediation.owned(db, version.session_id, actor)
        self.state.remediation.check_digest(version)
        return version, row

    def git(self, db, comparison):
        rows = list(
            db.scalars(
                select(ChangeFileRecord)
                .where(ChangeFileRecord.comparison_id == comparison.id)
                .order_by(ChangeFileRecord.id)
                .limit(251)
            )
        )
        return section(
            "git",
            comparison.id,
            "PARTIAL" if len(rows) > 250 else comparison.status.upper(),
            statistics=comparison.statistics,
            files=[
                {
                    "id": row.id,
                    "old_path": row.old_path,
                    "new_path": row.new_path,
                    "change_type": row.change_type,
                    "additions": row.additions,
                    "deletions": row.deletions,
                    "truncated": row.truncated,
                }
                for row in rows[:250]
            ],
            warnings=comparison.warnings,
            truncated=len(rows) > 250,
            path=f"/changes/{comparison.id}",
        )

    def ast(self, db, comparison, ident=None):
        query = select(StructureAnalysisRecord).where(
            StructureAnalysisRecord.comparison_id == comparison.id
        )
        if ident:
            query = query.where(StructureAnalysisRecord.id == ident)
        row = db.scalar(query.order_by(StructureAnalysisRecord.id.desc()).limit(1))
        if not row:
            return unprovided("ast")
        return section(
            "ast",
            row.id,
            row.status.upper(),
            statistics=row.statistics,
            analyzer_version=row.analyzer_version,
            warnings=row.warnings,
            path=f"/structures/{row.id}",
        )

    def dependencies(self, db, analysis):
        maximum = self.settings.agentguard_graph_max_visible_nodes
        nodes = list(
            db.scalars(
                select(DependencyNodeRecord)
                .where(
                    DependencyNodeRecord.analysis_id == analysis.id,
                    DependencyNodeRecord.side == "target",
                    DependencyNodeRecord.commit_sha == analysis.commit_sha,
                )
                .order_by(DependencyNodeRecord.id)
                .limit(maximum + 1)
            )
        )
        keys = {row.id: row.node_key for row in nodes[:maximum]}
        cap = self.settings.agentguard_graph_max_visible_edges
        edges = list(
            db.scalars(
                select(DependencyEdgeRecord)
                .where(
                    DependencyEdgeRecord.analysis_id == analysis.id,
                    DependencyEdgeRecord.side == "target",
                    DependencyEdgeRecord.source_node_id.in_(keys),
                    DependencyEdgeRecord.target_node_id.in_(keys),
                )
                .order_by(DependencyEdgeRecord.id)
                .limit(cap + 1)
            )
        )
        impact = db.scalar(
            select(ImpactResultRecord)
            .where(
                ImpactResultRecord.analysis_id == analysis.id,
                ImpactResultRecord.impact_type == "change",
            )
            .order_by(ImpactResultRecord.id.desc())
            .limit(1)
        )
        summary = {}
        if impact:
            for side, body in impact.result_json.get("sides", {}).items():
                summary[side] = {
                    "counts": body.get("counts"),
                    "truncated": body.get("truncated"),
                }
        truncated = len(nodes) > maximum or len(edges) > cap
        return section(
            "dependency",
            analysis.id,
            "PARTIAL" if truncated else analysis.status.upper(),
            statistics=analysis.graph_statistics,
            impact=summary,
            warnings=analysis.warnings,
            graph={
                "nodes": [
                    {
                        "id": row.node_key,
                        "name": row.qualified_name,
                        "file_path": row.file_path,
                    }
                    for row in nodes[:maximum]
                ],
                "edges": [
                    {
                        "source": keys[row.source_node_id],
                        "target": keys[row.target_node_id],
                        "type": row.edge_type,
                        "resolution": row.resolution_status,
                    }
                    for row in edges[:cap]
                ],
            },
            truncated=truncated,
            path=f"/dependencies/{analysis.id}",
        )

    def risk(self, content):
        assessment = content.assessment
        result = assessment.result.model_dump(mode="json")
        end = self.settings.agentguard_report_max_findings
        bound = self.settings.agentguard_report_max_evidence
        truncated = len(result["findings"]) > end or len(result["evidence"]) > bound
        return section(
            "risk",
            content.report_id,
            "PARTIAL" if truncated else assessment.status,
            source_version=content.report_version,
            assessment_id=str(assessment.id),
            scoring_version=assessment.scoring_version,
            rule_set_version=assessment.rule_set_version,
            score=assessment.score,
            severity=assessment.severity,
            confidence=assessment.confidence,
            statistics=result["stats"],
            summary=content.executive_summary,
            findings=result["findings"][:end],
            evidence=result["evidence"][:bound],
            affected_files=result["affected_files"][:end],
            graph=result["graph"],
            limitations=result["limitations"],
            path=f"/risks?assessment={assessment.id}",
        )

    def workflow(self, db, risk, owner):
        row = self.state.workflows.owned(
            db, str(risk.assessment.workflow_run_id), StoredOwner(owner)
        )
        if (row.project_id, row.comparison_id, row.commit_sha) != (
            risk.assessment.project_id,
            risk.assessment.comparison_id,
            risk.assessment.commit_sha,
        ):
            raise scope_error()
        agents = db.scalars(
            select(AgentExecution)
            .where(AgentExecution.run_id == row.id)
            .order_by(AgentExecution.id)
            .limit(100)
        )
        events = db.scalars(
            select(WorkflowEvent)
            .where(WorkflowEvent.run_id == row.id)
            .order_by(WorkflowEvent.id.desc())
            .limit(150)
        ).all()[::-1]
        runtime = self.state.workflows.graph
        topology = runtime.get_graph() if runtime is not None else None
        visited = {event.node_name for event in events}
        return section(
            "workflow",
            row.id,
            row.status,
            graph={
                "nodes": [
                    {
                        "id": node_id,
                        "name": item.name,
                        "active": node_id in visited,
                    }
                    for node_id, item in topology.nodes.items()
                ],
                "edges": [
                    {"source": edge.source, "target": edge.target}
                    for edge in topology.edges
                ],
            }
            if topology is not None
            else None,
            events=[
                {
                    "id": event.id,
                    "type": event.event_type,
                    "node": event.node_name,
                    "agent": event.agent_name,
                    "status": event.status,
                    "message": event.message,
                    "time": utc(event.created_at).isoformat(),
                }
                for event in events
            ],
            agents=[
                {
                    "agent": item.agent_name,
                    "status": item.status,
                    "model": item.model,
                    "duration_ms": item.duration_ms,
                    "usage": item.usage,
                    "attempt": item.attempt,
                    "recorded_at": utc(item.created_at).isoformat(),
                    "error_code": item.error_code,
                    "tools": [
                        {"name": tool.get("name"), "status": tool.get("status")}
                        for tool in item.tools
                    ],
                }
                for item in agents
            ],
            path=f"/agents?run={row.id}",
        )

    @staticmethod
    def test(plan, mode):
        return section(
            mode,
            plan.id,
            "NOT_RUN" if mode == "test_execution" else "COMPLETED",
            items=plan.items,
            statistics=test_totals(plan.items),
            environment=None,
            execution_id=None,
            path=f"/tasks?task={plan.task_id}",
        )

    def approval(self, db, ident, actor, comparison):
        row = self.state.approvals.owned(db, ident, actor)
        self.same(comparison, row.project_id, row.comparison_id, row.commit_sha)
        decisions = db.scalars(
            select(ApprovalDecision)
            .where(ApprovalDecision.approval_id == row.id)
            .order_by(ApprovalDecision.id)
            .limit(50)
        )
        return section(
            "approval",
            row.id,
            row.status,
            operation=row.operation,
            report_hash=row.report_hash,
            source_report_id=row.report_id,
            source_report_version=row.report_version,
            decisions=[
                {
                    "decision": item.decision,
                    "created_at": utc(item.created_at).isoformat(),
                }
                for item in decisions
            ],
            path=f"/approvals?approval={row.id}",
        )

    @staticmethod
    def remediation(version, row):
        return section(
            "remediation",
            version.id,
            version.payload["status"],
            source_version=version.version,
            patch_hash=version.payload["patch_digest"],
            verification=version.payload,
            original_repository_merged=False,
            path=f"/remediations?task={row.id}",
        )

    def build(self, db, project, params, actor, owner):
        scoped = self.scope(db, project, params, actor, owner)
        comp, source = scoped.comparison, scoped.resource
        kind = params.report_type
        if kind == "CHANGE_ANALYSIS":
            return scoped, [self.git(db, comp), self.ast(db, comp)]
        if kind == "DEPENDENCY_IMPACT":
            return scoped, [self.dependencies(db, source)]
        if kind == "RISK_ASSESSMENT":
            return scoped, [self.risk(source)]
        if kind in {"TEST_PLAN", "TEST_EXECUTION"}:
            return scoped, [self.test(source, kind.lower())]
        if kind == "REMEDIATION_VERIFICATION":
            return scoped, [self.remediation(*source)]

        graph = db.scalar(
            select(DependencyAnalysisRecord)
            .where(
                DependencyAnalysisRecord.comparison_id == comp.id,
                DependencyAnalysisRecord.project_id == project,
                DependencyAnalysisRecord.commit_sha == comp.target_commit_sha,
            )
            .order_by(DependencyAnalysisRecord.id.desc())
            .limit(1)
        )
        result = [
            self.git(db, comp),
            self.ast(db, comp, graph.structure_analysis_id if graph else None),
            self.dependencies(db, graph) if graph else unprovided("dependency"),
        ]
        if params.risk_report_id:
            risk = self.risk_owned(db, params.risk_report_id, owner)
            self.same(
                comp,
                risk.assessment.project_id,
                risk.assessment.comparison_id,
                risk.assessment.commit_sha,
            )
            result.extend([self.workflow(db, risk, owner), self.risk(risk)])
            knowledge = [
                item.model_dump(mode="json")
                for item in risk.assessment.result.evidence
                if item.source_type == "KNOWLEDGE"
            ]
            result.append(
                section("knowledge", risk.report_id, "COMPLETED", evidence=knowledge)
                if knowledge
                else unprovided("knowledge")
            )
        else:
            result.extend(
                unprovided(part) for part in ("workflow", "risk", "knowledge")
            )
        if params.test_plan_id:
            plan = self.plan_owned(db, params.test_plan_id, actor)
            self.same(comp, project, plan.comparison_id, plan.commit_sha)
            result.extend(
                self.test(plan, mode) for mode in ("test_plan", "test_execution")
            )
        else:
            result.extend(unprovided(part) for part in ("test_plan", "test_execution"))
        approval = (
            self.approval(db, params.approval_id, actor, comp)
            if params.approval_id
            else unprovided("approval")
        )
        if (
            params.approval_id
            and params.risk_report_id
            and (approval["data"]["source_report_id"] != str(params.risk_report_id))
        ):
            raise scope_error()
        result.append(approval)
        if params.remediation_report_id:
            version, row = self.remediation_owned(
                db, params.remediation_report_id, actor
            )
            self.same(comp, row.project_id, row.source["comparison_id"], row.commit_sha)
            if params.risk_report_id and row.report_id != str(params.risk_report_id):
                raise scope_error()
            result.append(self.remediation(version, row))
        else:
            result.append(unprovided("remediation"))
        return scoped, result

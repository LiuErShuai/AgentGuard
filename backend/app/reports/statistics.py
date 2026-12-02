from datetime import timedelta

from sqlalchemy import String, cast, func, literal, select, true, union_all

from app.approvals.policy import MANAGE
from app.core.exceptions import AppError
from app.models.approval import ApprovalRequest
from app.models.git_history import ComparisonRecord
from app.models.project import Project, utc_now
from app.models.remediation import RemediationSession
from app.models.report import ReportCatalog
from app.models.risk import RiskAssessmentRecord, RiskFindingRecord
from app.models.task import ComparisonTestPlan, TaskRecord
from app.models.workflow import WorkflowRun
from app.reports.adapters import summarize_tests
from app.tasks.repository import utc


class UnifiedStatistics:
    def __init__(self, state):
        self.state = state

    def scope(self, actor, project, days):
        allow = self.state.approvals.directory.projects(actor)
        if project is not None and project not in allow:
            raise AppError("DASHBOARD_FORBIDDEN", "当前身份无法访问该项目。", 403)
        maximum = self.state.settings.agentguard_statistics_max_days
        size = days or min(
            maximum, self.state.settings.agentguard_dashboard_default_days
        )
        if size > maximum:
            raise AppError("DASHBOARD_RANGE", "统计时间范围超出配置。", 422)
        return (
            ({project} if project is not None else allow),
            utc_now() - timedelta(days=size),
            size,
        )

    @staticmethod
    def counter(db, query, field):
        return dict(
            db.execute(
                query.with_only_columns(field, func.count()).group_by(field)
            ).all()
        )

    def overview(self, actor, owner, project=None, days=None):
        ids, start, days = self.scope(actor, project, days)
        with self.state.database.session() as db:
            self.state.reports.ready(db)
            projects = db.execute(
                select(Project.id, Project.name)
                .where(Project.id.in_(ids))
                .order_by(Project.name, Project.id)
            ).all()
            comparison = select(ComparisonRecord).where(
                ComparisonRecord.project_id.in_(ids),
                ComparisonRecord.created_at >= start,
            )
            workflow = select(WorkflowRun).where(
                WorkflowRun.project_id.in_(ids),
                WorkflowRun.owner_hash == owner,
                WorkflowRun.created_at >= start,
            )
            risk = (
                select(RiskAssessmentRecord)
                .join(
                    WorkflowRun, WorkflowRun.id == RiskAssessmentRecord.workflow_run_id
                )
                .where(
                    RiskAssessmentRecord.project_id.in_(ids),
                    RiskAssessmentRecord.created_at >= start,
                    WorkflowRun.owner_hash == owner,
                )
            )
            task = select(TaskRecord).where(
                self.state.tasks.repo.visibility(actor),
                TaskRecord.project_id.in_(ids),
                TaskRecord.created_at >= start,
            )
            managers = {
                ident
                for ident in ids
                if self.state.approvals.directory.roles(actor, ident) & MANAGE
            }
            approvals = select(ApprovalRequest).where(
                ApprovalRequest.project_id.in_(ids),
                ApprovalRequest.created_at >= start,
                ApprovalRequest.project_id.in_(managers)
                | (ApprovalRequest.requested_by == actor),
            )
            remediation = select(RemediationSession).where(
                RemediationSession.project_id.in_(ids),
                RemediationSession.created_at >= start,
                RemediationSession.project_id.in_(managers)
                | (RemediationSession.requested_by == actor),
            )
            report = select(ReportCatalog).where(
                self.state.reports.visibility(actor, owner),
                ReportCatalog.project_id.in_(ids),
                ReportCatalog.generated_at >= start,
            )
            risk_states = self.counter(db, risk, RiskAssessmentRecord.severity)
            category = RiskFindingRecord.finding["category"].as_string()
            category_query = select(RiskFindingRecord).where(
                RiskFindingRecord.assessment_id.in_(
                    risk.with_only_columns(RiskAssessmentRecord.id)
                )
            )
            day = func.date(RiskAssessmentRecord.created_at)
            trend = db.execute(
                risk.with_only_columns(day, func.avg(RiskAssessmentRecord.score))
                .group_by(day)
                .order_by(day)
            ).all()
            latest = db.execute(
                risk.with_only_columns(
                    RiskAssessmentRecord.id,
                    RiskAssessmentRecord.score,
                    RiskAssessmentRecord.severity,
                )
                .order_by(RiskAssessmentRecord.created_at.desc())
                .limit(1)
            ).first()
            entries = func.json_each(ComparisonTestPlan.items).table_valued("value")
            state = func.coalesce(
                func.json_extract(entries.c.value, "$.status"), "UNKNOWN"
            )
            test_counts = dict(
                db.execute(
                    select(state, func.count())
                    .select_from(ComparisonTestPlan)
                    .join(entries, true())
                    .where(
                        ComparisonTestPlan.task_id.in_(
                            task.with_only_columns(TaskRecord.id)
                        )
                    )
                    .group_by(state)
                ).all()
            )
            tests = (
                summarize_tests(test_counts)
                if test_counts
                else {
                    "planned": None,
                    "executed": None,
                    "states": {},
                    "pass_rate": None,
                    "execution_coverage": None,
                    "code_coverage": None,
                }
            )
            by_task = self.counter(db, task, TaskRecord.status)
            reports = self.counter(db, report, ReportCatalog.report_type)
            return {
                "days": days,
                "projects": [{"id": row.id, "name": row.name} for row in projects],
                "comparisons": db.scalar(
                    select(func.count()).select_from(comparison.subquery())
                ),
                "risks": {
                    "severity": risk_states,
                    "category": {
                        key or "UNKNOWN": value
                        for key, value in self.counter(
                            db, category_query, category
                        ).items()
                    },
                    "average_score_trend": [
                        {
                            "day": date,
                            "score": round(score, 2) if score is not None else None,
                        }
                        for date, score in trend
                    ],
                    "latest": dict(latest._mapping) if latest else None,
                },
                "tests": tests,
                "agents": self.counter(db, workflow, WorkflowRun.status),
                "approvals": self.counter(db, approvals, ApprovalRequest.status),
                "remediations": self.counter(
                    db, remediation, RemediationSession.status
                ),
                "tasks": by_task,
                "reports": reports,
            }

    def activities(self, actor, owner, project, days, page, size):
        ids, start, _ = self.scope(actor, project, days)
        with self.state.database.session() as db:
            self.state.reports.ready(db)
            reports = select(
                literal("report").label("kind"),
                ReportCatalog.id,
                ReportCatalog.title,
                ReportCatalog.project_id,
                ReportCatalog.generated_at,
            ).where(
                self.state.reports.visibility(actor, owner),
                ReportCatalog.project_id.in_(ids),
                ReportCatalog.generated_at >= start,
            )
            comparisons = select(
                literal("comparison"),
                cast(ComparisonRecord.id, String),
                literal("Git 比较"),
                ComparisonRecord.project_id,
                ComparisonRecord.created_at,
            ).where(
                ComparisonRecord.project_id.in_(ids),
                ComparisonRecord.created_at >= start,
            )
            risks = (
                select(
                    literal("risk"),
                    RiskAssessmentRecord.id,
                    literal("风险评估"),
                    RiskAssessmentRecord.project_id,
                    RiskAssessmentRecord.created_at,
                )
                .join(
                    WorkflowRun, WorkflowRun.id == RiskAssessmentRecord.workflow_run_id
                )
                .where(
                    RiskAssessmentRecord.project_id.in_(ids),
                    RiskAssessmentRecord.created_at >= start,
                    WorkflowRun.owner_hash == owner,
                )
            )
            timeline = union_all(reports, comparisons, risks).subquery()
            paths = {
                "report": "/reports?report=",
                "comparison": "/changes/",
                "risk": "/risks?assessment=",
            }
            rows = db.execute(
                select(timeline)
                .order_by(
                    timeline.c.generated_at.desc(), timeline.c.kind, timeline.c.id
                )
                .offset((page - 1) * size)
                .limit(size + 1)
            ).all()
            return {
                "items": [
                    {
                        "id": row.id,
                        "title": row.title,
                        "kind": row.kind,
                        "project_id": row.project_id,
                        "generated_at": utc(row.generated_at),
                        "path": paths[row.kind] + row.id,
                    }
                    for row in rows[:size]
                ],
                "has_more": len(rows) > size,
            }

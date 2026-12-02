import asyncio
import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import defer

from app.agents.service import owner_digest
from app.api.approvals import Actor
from app.api.workflows import Owner, Page, Size
from app.core.exceptions import AppError
from app.models.approval import ApprovalRequest
from app.models.dependency import DependencyAnalysisRecord
from app.models.git_history import ComparisonRecord
from app.models.remediation import RemediationSession, RemediationVersion
from app.models.report import ReportArtifact, ReportCatalog
from app.models.risk import RiskAssessmentRecord, RiskReportRecord
from app.models.task import ComparisonTestPlan, TaskRecord
from app.models.workflow import WorkflowRun
from app.reports.adapters import KINDS, absent
from app.reports.schemas import (
    ExportRequest,
    GenerateRequest,
    ReportFormat,
    ReportQuery,
)
from app.reports.service import FORMATS, UnifiedReportService, artifact_data, meta
from app.reports.statistics import UnifiedStatistics
from app.tasks.schemas import TaskInput

router = APIRouter(tags=["Reports and dashboard"])


def runtime(request: Request):
    return request.app.state.reports


Reports = Annotated[UnifiedReportService, Depends(runtime)]


def statistics(request: Request):
    return request.app.state.statistics


Stats = Annotated[UnifiedStatistics, Depends(statistics)]
Days = Annotated[int | None, Query(ge=1, le=365)]
ProjectFilter = Annotated[int | None, Query(ge=1)]


@router.get("/reports/types")
def types(actor: Actor):
    return {
        "items": [
            {
                "type": kind,
                "title": label,
                "source_type": source,
                "formats": list(FORMATS),
            }
            for kind, (label, source) in KINDS.items()
        ]
    }


@router.get("/reports/sources")
def sources(
    project_id: int, reports: Reports, actor: Actor, owner: Owner, limit: Size = 50
):
    if project_id not in reports.directory.projects(actor):
        raise absent()
    current = owner_digest(owner)
    with reports.db.session() as db:
        reports.ready(db)
        comparisons = db.scalars(
            select(ComparisonRecord)
            .where(ComparisonRecord.project_id == project_id)
            .order_by(ComparisonRecord.id.desc())
            .limit(limit)
        ).all()
        graph = db.scalars(
            select(DependencyAnalysisRecord)
            .where(DependencyAnalysisRecord.project_id == project_id)
            .order_by(DependencyAnalysisRecord.id.desc())
            .limit(limit)
        ).all()
        risks = db.execute(
            select(
                RiskReportRecord.id,
                RiskReportRecord.version,
                RiskAssessmentRecord.comparison_id,
            )
            .join(
                RiskAssessmentRecord,
                RiskReportRecord.assessment_id == RiskAssessmentRecord.id,
            )
            .join(WorkflowRun, RiskAssessmentRecord.workflow_run_id == WorkflowRun.id)
            .where(
                RiskAssessmentRecord.project_id == project_id,
                WorkflowRun.owner_hash == current,
            )
            .order_by(RiskReportRecord.generated_at.desc())
            .limit(limit)
        ).all()
        plans = db.execute(
            select(ComparisonTestPlan.id, ComparisonTestPlan.comparison_id)
            .join(TaskRecord, ComparisonTestPlan.task_id == TaskRecord.id)
            .where(
                TaskRecord.project_id == project_id,
                reports.state.tasks.repo.visibility(actor),
            )
            .order_by(ComparisonTestPlan.created_at.desc())
            .limit(limit)
        ).all()
        approvals = db.scalars(
            select(ApprovalRequest)
            .where(
                ApprovalRequest.project_id == project_id,
                ApprovalRequest.requested_by == actor,
            )
            .order_by(ApprovalRequest.created_at.desc())
            .limit(limit)
        ).all()
        remediations = db.execute(
            select(
                RemediationVersion.id,
                RemediationVersion.version,
                RemediationSession.source,
            )
            .join(
                RemediationSession,
                RemediationVersion.session_id == RemediationSession.id,
            )
            .where(
                RemediationVersion.kind == "REPORT",
                RemediationSession.project_id == project_id,
                RemediationSession.requested_by == actor,
            )
            .order_by(RemediationVersion.created_at.desc())
            .limit(limit)
        ).all()
    return {
        "comparison": [
            {
                "id": str(row.id),
                "label": f"比较 #{row.id} · {row.target_commit_sha[:10]}",
                "comparison_id": row.id,
                "base_commit_sha": row.base_commit_sha,
                "target_commit_sha": row.target_commit_sha,
            }
            for row in comparisons
        ],
        "dependency_analysis": [
            {
                "id": str(row.id),
                "label": f"依赖分析 #{row.id}",
                "comparison_id": row.comparison_id,
            }
            for row in graph
        ],
        "risk_report": [
            {
                "id": ident,
                "label": f"风险报告 v{version} · {ident[:8]}",
                "comparison_id": comp,
            }
            for ident, version, comp in risks
        ],
        "comparison_test_plan": [
            {"id": ident, "label": f"测试计划 · {ident[:8]}", "comparison_id": comp}
            for ident, comp in plans
        ],
        "approval": [
            {
                "id": row.id,
                "label": f"{row.status} · {row.id[:8]}",
                "comparison_id": row.comparison_id,
            }
            for row in approvals
        ],
        "remediation_report": [
            {
                "id": ident,
                "label": f"修复验证 v{version} · {ident[:8]}",
                "comparison_id": source["comparison_id"],
            }
            for ident, version, source in remediations
        ],
    }


@router.get("/reports")
def report_list(
    reports: Reports,
    actor: Actor,
    owner: Owner,
    filters: Annotated[ReportQuery, Query()],
):
    stmt = select(ReportCatalog).where(reports.visibility(actor, owner_digest(owner)))
    for key in ("project_id", "report_type", "comparison_id"):
        value = getattr(filters, key)
        if value is not None:
            stmt = stmt.where(getattr(ReportCatalog, key) == value)
    if filters.query.strip():
        token = filters.query.strip()
        stmt = stmt.where(
            ReportCatalog.title.contains(token, autoescape=True)
            | ReportCatalog.source_id.contains(token, autoescape=True)
            | ReportCatalog.target_commit.contains(token, autoescape=True)
        )
    with reports.db.session() as db:
        reports.ready(db)
        total = db.scalar(
            select(func.count()).select_from(
                stmt.with_only_columns(ReportCatalog.id).subquery()
            )
        )
        rows = db.scalars(
            stmt.options(defer(ReportCatalog.snapshot, raiseload=True))
            .order_by(ReportCatalog.generated_at.desc(), ReportCatalog.id)
            .offset((filters.page - 1) * filters.page_size)
            .limit(filters.page_size)
        ).all()
        return {
            "items": [meta(row) for row in rows],
            "total": total,
            "page": filters.page,
        }


async def submit(request, actor, owner, project, params, key):
    scheduler = request.app.state.tasks
    data = TaskInput(
        task_type="REPORT_GENERATION",
        project_id=project,
        parameters=params,
        idempotency_key=key,
    )
    task = await asyncio.to_thread(scheduler.create, data, actor, owner_digest(owner))
    scheduler.wake.set()
    return task


@router.post("/reports/generate", status_code=202)
async def generate(
    payload: GenerateRequest, actor: Actor, owner: Owner, request: Request
):
    return await submit(
        request,
        actor,
        owner,
        payload.project_id,
        payload.model_dump(mode="json", exclude={"project_id", "idempotency_key"}),
        payload.idempotency_key,
    )


@router.post("/reports/{report_id}/export", status_code=202)
async def export(
    report_id: UUID,
    payload: ExportRequest,
    reports: Reports,
    actor: Actor,
    owner: Owner,
    request: Request,
):
    with reports.db.session() as db:
        project = reports.owned(
            db, report_id, actor, owner_digest(owner), include_snapshot=False
        ).project_id
    return await submit(
        request,
        actor,
        owner,
        project,
        {"report_id": str(report_id), "format": payload.format},
        payload.idempotency_key,
    )


@router.get("/reports/{report_id}")
def detail(report_id: UUID, reports: Reports, actor: Actor, owner: Owner):
    with reports.db.session() as db:
        return meta(
            reports.owned(
                db, report_id, actor, owner_digest(owner), include_snapshot=False
            )
        )


@router.get("/reports/{report_id}/versions")
def versions(
    report_id: UUID,
    reports: Reports,
    actor: Actor,
    owner: Owner,
    page: Page = 1,
    page_size: Size = 20,
):
    with reports.db.session() as db:
        row = reports.owned(
            db, report_id, actor, owner_digest(owner), include_snapshot=False
        )
        rows = db.scalars(
            select(ReportCatalog)
            .options(defer(ReportCatalog.snapshot, raiseload=True))
            .where(
                ReportCatalog.group_id == row.group_id,
                reports.visibility(actor, owner_digest(owner)),
            )
            .order_by(ReportCatalog.version.desc())
            .offset((page - 1) * page_size)
            .limit(page_size + 1)
        ).all()
        return {
            "items": [meta(item) for item in rows[:page_size]],
            "has_more": len(rows) > page_size,
        }


@router.get("/reports/{report_id}/content")
def content(report_id: UUID, reports: Reports, actor: Actor, owner: Owner):
    with reports.db.session() as db:
        row = reports.owned(db, report_id, actor, owner_digest(owner))
        return {"metadata": meta(row), "snapshot": json.loads(reports.verified(row))}


@router.get("/reports/{report_id}/artifacts")
def artifacts(report_id: UUID, reports: Reports, actor: Actor, owner: Owner):
    with reports.db.session() as db:
        row = reports.owned(
            db, report_id, actor, owner_digest(owner), include_snapshot=False
        )
        return {
            "items": [
                artifact_data(item)
                for item in db.scalars(
                    select(ReportArtifact)
                    .where(ReportArtifact.report_id == row.id)
                    .order_by(ReportArtifact.format)
                )
            ]
        }


@router.get("/reports/{report_id}/download")
def download(
    report_id: UUID,
    reports: Reports,
    actor: Actor,
    owner: Owner,
    format: ReportFormat = "json",
):
    with reports.db.session() as db:
        row = reports.owned(db, report_id, actor, owner_digest(owner))
        raw = reports.verified(row)
        artifact = reports.artifact(db, row.id, format)
        if artifact:
            raw = reports.read_artifact(row, artifact)
        elif format != "json":
            raise AppError(
                "REPORT_ARTIFACT_NOT_FOUND", "请先生成所选格式的导出产物。", 404
            )
    suffix, media = FORMATS[format]
    filename = f"agentguard-{report_id}.{suffix}"
    return Response(
        raw,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Security-Policy": (
                "default-src 'none'; style-src 'unsafe-inline'; sandbox"
            ),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.get("/dashboard/overview")
def overview(
    stats: Stats,
    actor: Actor,
    owner: Owner,
    project_id: ProjectFilter = None,
    days: Days = None,
):
    return stats.overview(actor, owner_digest(owner), project_id, days)


@router.get("/projects/{project_id}/dashboard")
def project_dashboard(
    project_id: int, stats: Stats, actor: Actor, owner: Owner, days: Days = None
):
    return stats.overview(actor, owner_digest(owner), project_id, days)


@router.get("/dashboard/activities")
def activities(
    stats: Stats,
    actor: Actor,
    owner: Owner,
    project_id: ProjectFilter = None,
    days: Days = None,
    page: Page = 1,
    page_size: Size = 20,
):
    return stats.activities(
        actor, owner_digest(owner), project_id, days, page, page_size
    )


@router.get("/statistics/{metric}")
def metric(
    metric: Literal["risks", "tests", "agents", "approvals", "remediations", "tasks"],
    stats: Stats,
    actor: Actor,
    owner: Owner,
    project_id: ProjectFilter = None,
    days: Days = None,
):
    overview = stats.overview(actor, owner_digest(owner), project_id, days)
    return {"days": overview["days"], "data": overview[metric]}

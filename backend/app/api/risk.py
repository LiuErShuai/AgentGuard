import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, select

from app.api.workflows import Owner, Page, Size
from app.core.exceptions import AppError
from app.models.risk import (
    RiskAssessmentRecord,
    RiskFindingRecord,
    RiskRecommendationRecord,
    RiskRuleExecutionRecord,
)
from app.risk_engine.reporting import FORMATS
from app.risk_engine.schemas import (
    AssessmentDetail,
    AssessmentRequest,
    ReportFormat,
    ReportSummary,
    RiskScore,
)
from app.risk_engine.service import (
    RiskService,
    assessment_detail,
    header,
    report_summary,
    unavailable,
)

router = APIRouter(tags=["Risk assessments"])
BASE = "/risk-assessments"
REPORTS = "/risk-reports"
RULES = "/risk-rules"


def runtime(request: Request):
    return request.app.state.risk


Runtime = Annotated[RiskService, Depends(runtime)]
ProjectFilter = Annotated[int | None, Query(ge=1, le=2**63 - 1)]


@router.post(BASE, response_model=AssessmentDetail, status_code=201)
async def create(request: AssessmentRequest, service: Runtime, owner: Owner):
    return await service.evaluate(request, owner)


@router.get(BASE)
def assessments(
    service: Runtime,
    owner: Owner,
    project_id: ProjectFilter = None,
    page: Page = 1,
    page_size: Size = 20,
):
    with service.database.session() as session:
        service.ready(session)
        query = service.assessment_query(owner)
        if project_id is not None:
            query = query.where(RiskAssessmentRecord.project_id == project_id)
        items = session.scalars(
            query.order_by(
                RiskAssessmentRecord.created_at.desc(), RiskAssessmentRecord.id.desc()
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        return {"items": [header(item) for item in items], "total": total}


@router.get(BASE + "/{assessment_id}", response_model=AssessmentDetail)
def detail(assessment_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        return assessment_detail(service.owned(session, assessment_id, owner))


def record_page(
    service, owner, assessment_id, model, field, page, page_size, severity=None
):
    with service.database.session() as session:
        row = service.owned(session, assessment_id, owner)
        query = select(model).where(model.assessment_id == row.id)
        if severity:
            query = query.where(model.severity == severity)
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        result = session.scalars(
            query.order_by(model.id).offset((page - 1) * page_size).limit(page_size)
        )
        return {"items": [getattr(item, field) for item in result], "total": total}


@router.get(BASE + "/{assessment_id}/findings")
def findings(
    assessment_id: UUID,
    service: Runtime,
    owner: Owner,
    page: Page = 1,
    page_size: Size = 30,
    severity: Annotated[
        str | None, Query(pattern=r"^(LOW|MEDIUM|HIGH|CRITICAL|UNKNOWN)$")
    ] = None,
):
    return record_page(
        service,
        owner,
        assessment_id,
        RiskFindingRecord,
        "finding",
        page,
        page_size,
        severity,
    )


@router.get(BASE + "/{assessment_id}/findings/{finding_id}")
def finding(
    assessment_id: UUID,
    finding_id: Annotated[str, Path(max_length=80)],
    service: Runtime,
    owner: Owner,
):
    with service.database.session() as session:
        row = service.owned(session, assessment_id, owner)
        match = session.scalar(
            select(RiskFindingRecord).where(
                RiskFindingRecord.assessment_id == row.id,
                RiskFindingRecord.finding_id == finding_id,
            )
        )
        if not match:
            raise unavailable()
        return match.finding


@router.get(BASE + "/{assessment_id}/statistics")
def statistics(assessment_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        row = service.owned(session, assessment_id, owner)
        return {
            **row.result["stats"],
            "affected_files": row.result["affected_files"],
            "affected_modules": row.result["affected_modules"],
        }


@router.get(BASE + "/{assessment_id}/score", response_model=RiskScore)
def score(assessment_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        return service.owned(session, assessment_id, owner).result["scoring"]


@router.get(BASE + "/{assessment_id}/evidence")
def evidence(assessment_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        row = service.owned(session, assessment_id, owner)
        return {
            "project_id": row.project_id,
            "commit_sha": row.commit_sha,
            "items": row.result["evidence"],
            "graph": service.graph(session, row),
        }


@router.get(BASE + "/{assessment_id}/recommendations")
def recommendations(
    assessment_id: UUID,
    service: Runtime,
    owner: Owner,
    page: Page = 1,
    page_size: Size = 30,
):
    return record_page(
        service, owner, assessment_id, RiskRecommendationRecord, "data", page, page_size
    )


@router.get(BASE + "/{assessment_id}/rules")
def rule_results(assessment_id: UUID, service: Runtime, owner: Owner):
    return record_page(
        service, owner, assessment_id, RiskRuleExecutionRecord, "data", 1, 100
    )


@router.get(BASE + "/{assessment_id}/history")
def history(
    assessment_id: UUID, service: Runtime, owner: Owner, previous_id: UUID | None = None
):
    with service.database.session() as session:
        row = service.owned(session, assessment_id, owner)
        previous, items = service.history(session, row, owner, previous_id)
        return {
            "current": header(row),
            "previous": header(previous) if previous else None,
            "items": items,
        }


@router.post(
    BASE + "/{assessment_id}/reports", response_model=ReportSummary, status_code=201
)
async def create_report(assessment_id: UUID, service: Runtime, owner: Owner):
    try:
        async with asyncio.timeout(service.settings.agentguard_risk_report_timeout):
            return await asyncio.to_thread(service.create_report, assessment_id, owner)
    except TimeoutError as error:
        raise AppError(
            "RISK_REPORT_TIMEOUT", "报告生成超时，可重试查询。", 504
        ) from error


@router.get(REPORTS)
def reports(
    service: Runtime,
    owner: Owner,
    assessment_id: UUID | None = None,
    page: Page = 1,
    page_size: Size = 20,
):
    return service.reports(owner, assessment_id, page, page_size)


@router.get(REPORTS + "/{report_id}", response_model=ReportSummary)
def report(report_id: UUID, service: Runtime, owner: Owner):
    with service.database.session() as session:
        return report_summary(service.report_owned(session, report_id, owner))


def content(service, owner, report_id, format, download):
    media, extension = FORMATS[format]
    with service.database.session() as session:
        row = service.report_owned(session, report_id, owner)
        body = getattr(row, format + "_body")
    headers = {
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
        "Content-Security-Policy": (
            "sandbox; default-src 'none'; base-uri 'none'; form-action 'none'"
        ),
    }
    if download:
        headers["Content-Disposition"] = (
            f'attachment; filename="agentguard-risk-{report_id}.{extension}"'
        )
    return Response(
        body.encode("utf-8"), media_type=f"{media}; charset=utf-8", headers=headers
    )


@router.get(REPORTS + "/{report_id}/preview")
def preview(
    report_id: UUID, service: Runtime, owner: Owner, format: ReportFormat = "json"
):
    return content(service, owner, report_id, format, False)


@router.get(REPORTS + "/{report_id}/download")
def download(
    report_id: UUID, service: Runtime, owner: Owner, format: ReportFormat = "json"
):
    return content(service, owner, report_id, format, True)


@router.get(RULES)
def rules(service: Runtime):
    return {
        "items": service.registry.list(),
        "rule_set_version": service.settings.agentguard_risk_rule_set_version,
    }


@router.get(RULES + "/{rule_id}")
def rule(rule_id: str, service: Runtime):
    for item in service.registry.list():
        if item["rule_id"] == rule_id:
            return item
    raise unavailable()

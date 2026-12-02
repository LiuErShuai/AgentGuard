from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints

from app.schemas.llm import Closed, Id

ReportFormat = Literal["json", "markdown", "html"]
SourceID = Annotated[
    str, StringConstraints(pattern=r"^(?:[1-9][0-9]{0,17}|[0-9a-f-]{36})$")
]
Key = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{8,96}$")]


class ReportType(StrEnum):
    CHANGE_ANALYSIS = "CHANGE_ANALYSIS"
    DEPENDENCY_IMPACT = "DEPENDENCY_IMPACT"
    RISK_ASSESSMENT = "RISK_ASSESSMENT"
    TEST_PLAN = "TEST_PLAN"
    TEST_EXECUTION = "TEST_EXECUTION"
    REMEDIATION_VERIFICATION = "REMEDIATION_VERIFICATION"
    COMPREHENSIVE_ANALYSIS = "COMPREHENSIVE_ANALYSIS"


class ReportBuild(Closed):
    report_type: ReportType
    source_id: SourceID
    risk_report_id: UUID | None = None
    test_plan_id: UUID | None = None
    approval_id: UUID | None = None
    remediation_report_id: UUID | None = None


class ReportExport(Closed):
    report_id: UUID
    format: ReportFormat


class GenerateRequest(ReportBuild):
    project_id: Id
    idempotency_key: Key | None = None


class ExportRequest(Closed):
    format: ReportFormat
    idempotency_key: Key | None = None


class ReportQuery(Closed):
    project_id: Id | None = None
    comparison_id: Id | None = None
    report_type: ReportType | None = None
    query: str = Field(default="", max_length=80)
    page: int = Field(default=1, ge=1, le=100000)
    page_size: int = Field(default=20, ge=1, le=100)

from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.llm import Closed

Profile = Literal[
    "PYTHON_TEST",
    "PYTHON_LINT",
    "PYTHON_STATIC_ANALYSIS",
    "FRONTEND_TEST",
    "FRONTEND_BUILD",
]


class CreateRequest(Closed):
    report_id: UUID
    approval_id: UUID
    finding_ids: list[str] = Field(min_length=1, max_length=10)


class AIRequest(Closed):
    allow_external_context: Literal[True]
    include_indexed_context: bool = False


class RepairPlan(Closed):
    strategy: Literal["REFACTOR", "COMPATIBILITY", "MANUAL_REVIEW"]
    objective: str = Field(min_length=1, max_length=420)
    steps: list[str] = Field(min_length=1, max_length=10)
    evidence_refs: list[str] = Field(max_length=40)
    limitations: list[str] = Field(max_length=12)


class PatchInput(Closed):
    diff: str = Field(min_length=1, max_length=24000)


class Edit(Closed):
    file: str = Field(min_length=1, max_length=400)
    start_line: int = Field(strict=True, ge=1, le=16_000)
    end_line: int = Field(strict=True, ge=1, le=16_000)
    replacement: str = Field(max_length=4500)


class ProposedPatch(Closed):
    edits: list[Edit] = Field(min_length=1, max_length=12)


class PatchReview(Closed):
    summary: str = Field(min_length=1, max_length=600)
    disposition: Literal["REVIEW_REQUIRED", "NEEDS_CHANGES"]


class FailureAnalysis(Closed):
    category: Literal["TEST_FAILURE", "STATIC_FAILURE", "TIMEOUT", "UNKNOWN"]
    summary: str = Field(min_length=1, max_length=600)
    checks: list[str] = Field(min_length=1, max_length=8)


class TestPlanInput(Closed):
    profiles: list[Profile] = Field(default_factory=list, max_length=5)


class ApprovalStage(Closed):
    stage: Literal["PLAN", "PATCH", "FINAL"]
    reviewers: list[str] = Field(default_factory=list, max_length=10)

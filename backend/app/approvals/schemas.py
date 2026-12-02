from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints, field_validator, model_validator

from app.schemas.llm import Closed, Id

Role = Literal[
    "ADMIN",
    "PROJECT_OWNER",
    "DEVELOPER",
    "REVIEWER",
    "SECURITY_REVIEWER",
    "APPROVER",
    "AUDITOR",
    "VIEWER",
]
Risk = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"]
Mode = Literal["SEQUENTIAL", "PARALLEL", "QUORUM"]
Operation = Literal["REVIEW_RESULT", "AUTHORIZE_FUTURE_VALIDATION"]
Name = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z][a-zA-Z0-9_.-]{0,63}$")]
Hash = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
Note = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]
Reference = Annotated[str, StringConstraints(min_length=1, max_length=100)]


class Principal(Closed):
    user_id: Name
    token_hash: Hash = Field(repr=False)
    active: bool = True
    projects: dict[Id, list[Role]] = Field(min_length=1, max_length=100)

    @field_validator("user_id")
    @classmethod
    def human_namespace(cls, value):
        if value.casefold() in {"system", "agent", "anonymous"}:
            raise ValueError("System actor names are reserved")
        return value


class PolicyInput(Closed):
    project_id: Id
    name: Note
    risk: Risk
    mode: Mode
    required_approvals: int = Field(ge=1, le=10)
    reviewer_roles: list[Literal["REVIEWER", "SECURITY_REVIEWER", "APPROVER"]] = Field(
        min_length=1, max_length=3
    )
    timeout_minutes: int = Field(default=1440, ge=1, le=10080)
    allow_self_approval: bool = False
    veto_on_rejection: bool = True

    @model_validator(mode="after")
    def protected_policy(self):
        if self.risk == "CRITICAL" and (
            self.required_approvals < 2 or self.allow_self_approval
        ):
            raise ValueError(
                "Critical reviews require two distinct independent reviewers"
            )
        if self.risk in {"HIGH", "CRITICAL"} and "REVIEWER" in self.reviewer_roles:
            raise ValueError("High and critical reviews require senior review roles")
        return self


class ApprovalInput(Closed):
    report_id: UUID
    operation: Operation = "REVIEW_RESULT"
    reviewers: list[Name] = Field(default_factory=list, max_length=10)
    replaces: UUID | None = None


class DecisionInput(Closed):
    decision: Literal[
        "APPROVE", "REJECT", "REQUEST_REVISION", "REQUEST_ADDITIONAL_ANALYSIS"
    ]
    comment: Note | None = None
    selected_findings: list[Reference] = Field(default_factory=list, max_length=20)
    required_actions: list[Note] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def reasoning_required(self):
        if self.decision != "APPROVE" and not self.comment:
            raise ValueError("Provide a reason for this decision")
        return self


class ReviewInput(Closed):
    action: Literal[
        "CONFIRM",
        "DISPUTE",
        "REQUEST_MORE_EVIDENCE",
        "MARK_FALSE_POSITIVE",
        "REQUEST_REANALYSIS",
    ]
    reason: Note
    evidence_refs: list[Reference] = Field(default_factory=list, max_length=30)


class AssignmentInput(Closed):
    reviewers: list[Name] = Field(min_length=1, max_length=10)
    reason: Note


class CancelInput(Closed):
    reason: Note


class RevisionReportInput(Closed):
    assessment_id: UUID


class DelegationInput(Closed):
    project_id: Id
    delegate_id: Name
    starts_at: datetime
    ends_at: datetime
    approval_id: UUID

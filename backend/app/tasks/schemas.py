from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints

from app.schemas.llm import Closed, Id


class TaskType(StrEnum):
    GIT_ANALYSIS = "GIT_ANALYSIS"
    AST_ANALYSIS = "AST_ANALYSIS"
    DEPENDENCY_ANALYSIS = "DEPENDENCY_ANALYSIS"
    KNOWLEDGE_INDEX = "KNOWLEDGE_INDEX"
    KNOWLEDGE_REBUILD = "KNOWLEDGE_REBUILD"
    LLM_ANALYSIS = "LLM_ANALYSIS"
    AGENT_WORKFLOW = "AGENT_WORKFLOW"
    RISK_ASSESSMENT = "RISK_ASSESSMENT"
    APPROVAL_WORKFLOW = "APPROVAL_WORKFLOW"
    REMEDIATION_PLAN = "REMEDIATION_PLAN"
    PATCH_GENERATION = "PATCH_GENERATION"
    PATCH_VALIDATION = "PATCH_VALIDATION"
    REMEDIATION_EXECUTION = "REMEDIATION_EXECUTION"
    TEST_PLAN_GENERATION = "TEST_PLAN_GENERATION"
    TEST_EXECUTION = "TEST_EXECUTION"
    RISK_REASSESSMENT = "RISK_REASSESSMENT"
    REPORT_GENERATION = "REPORT_GENERATION"


class TaskStatus(StrEnum):
    QUEUED = "QUEUED"
    WAITING_DEPENDENCY = "WAITING_DEPENDENCY"
    RUNNING = "RUNNING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    PAUSED = "PAUSED"
    RETRY_WAITING = "RETRY_WAITING"
    CANCELLING = "CANCELLING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"
    INTERRUPTED = "INTERRUPTED"


class Dependency(Closed):
    task_id: UUID
    required: bool = True


class TaskInput(Closed):
    task_type: TaskType
    project_id: Id
    priority: Literal["P0", "P1", "P2", "P3"] = "P2"
    parameters: dict = Field(default_factory=dict, max_length=25)
    parent_task_id: UUID | None = None
    dependencies: list[Dependency] = Field(default_factory=list, max_length=12)
    idempotency_key: (
        Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{8,96}$")] | None
    ) = None


class TaskFilters(Closed):
    page: int = Field(default=1, ge=1, le=100000)
    page_size: int = Field(default=30, ge=1, le=100)
    project_id: Id | None = None
    task_type: TaskType | None = None
    status: TaskStatus | None = None
    priority: Literal["P0", "P1", "P2", "P3"] | None = None
    parent_task_id: UUID | None = None
    created_from: datetime | None = None
    created_to: datetime | None = None

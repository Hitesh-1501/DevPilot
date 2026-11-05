"""Shared workflow state and contracts for the DevPilot LangGraph."""

import operator
from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, TypedDict

from pydantic import BaseModel, Field

from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.repository_analyzer.schemas import FileRelationship, RelevantFile
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.context.issue_context import RepositoryContext


class WorkflowStage(str, Enum):
    REPOSITORY_ANALYSIS = "repository_analysis"
    ISSUE_ANALYSIS = "issue_analysis"
    ENGINEERING_PLAN = "engineering_plan"
    PLAN_APPROVAL = "plan_approval"
    TASK_BREAKDOWN = "task_breakdown"
    COORDINATOR = "coordinator"
    CODING = "coding"
    IMPACT_ANALYSIS = "impact_analysis"
    TESTING = "testing"
    REVIEW = "review"
    DOCUMENTATION = "documentation"
    REPORTING = "reporting"


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class WorkflowStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    # Pre-coding orchestration finished; waiting for explicit task execution.
    READY_FOR_EXECUTION = "ready_for_execution"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskStatus(str, Enum):
    PENDING = "pending"  # waiting on dependencies
    READY = "ready"  # can start now
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


def coding_stage_status(tasks: list[dict], saved_status: str = "pending") -> str:
    """Aggregate proposal progress; RUNNING can be paused for human dispatch."""
    if not tasks:
        return saved_status
    statuses = [task.get("status") for task in tasks]
    if all(status == TaskStatus.COMPLETED.value for status in statuses):
        return StageStatus.COMPLETED.value
    # Task records are the authoritative current outcome. A failed activity
    # event and an older saved stage value remain history, but must not keep
    # the stage failed after the same task succeeds on retry.
    if TaskStatus.FAILED.value in statuses:
        return StageStatus.FAILED.value
    if any(status in {TaskStatus.IN_PROGRESS.value, TaskStatus.COMPLETED.value} for status in statuses):
        return StageStatus.RUNNING.value
    return StageStatus.PENDING.value


# key, label, responsible agent. Order = timeline order.
STAGE_DEFINITIONS: list[tuple[WorkflowStage, str, str]] = [
    (WorkflowStage.REPOSITORY_ANALYSIS, "Repository Analysis", "Repository Understanding Agent"),
    (WorkflowStage.ISSUE_ANALYSIS, "Issue Analysis", "Issue Analysis Agent"),
    (WorkflowStage.ENGINEERING_PLAN, "Engineering Plan", "Engineering Plan Agent"),
    (WorkflowStage.PLAN_APPROVAL, "Plan Approved", "Developer"),
    (WorkflowStage.TASK_BREAKDOWN, "Task Breakdown", "Task Breakdown Agent"),
    (WorkflowStage.COORDINATOR, "Coordinator Execution", "Coordinator Agent"),
    (WorkflowStage.CODING, "Coding", "Coding Agent"),
    (WorkflowStage.IMPACT_ANALYSIS, "Impact Analysis", "Impact Analysis Agent"),
    (WorkflowStage.TESTING, "Testing", "Testing Agent"),
    (WorkflowStage.REVIEW, "Review", "Review Agent"),
    (WorkflowStage.DOCUMENTATION, "Documentation", "Documentation Agent"),
    (WorkflowStage.REPORTING, "Reporting", "Reporting Agent"),
]

# Stages executed directly by the LangGraph pre-coding graph. Coding and later
# stages are executed by persisted backend services through the shared
# transition/attempt contract.
EXECUTED_STAGES = [
    WorkflowStage.REPOSITORY_ANALYSIS,
    WorkflowStage.TASK_BREAKDOWN,
    WorkflowStage.COORDINATOR,
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ExecutableTask(BaseModel):
    """An engineering-plan task made ready for an execution agent."""

    id: str
    title: str
    description: str
    type: str
    priority: str
    dependencies: list[str] = Field(default_factory=list)
    estimated_complexity: str
    related_files: list[str] = Field(default_factory=list)
    related_files_verified: bool = False  # files were read by the AI
    authorized_create_files: list[str] = Field(default_factory=list)
    scope_resolutions: list[dict[str, Any]] = Field(default_factory=list)
    expected_outcome: str
    status: TaskStatus = TaskStatus.PENDING
    order: int = 0
    agent: str = "coding_agent"


class ExecutionEvent(BaseModel):
    """One timeline entry."""

    at: str = Field(default_factory=utc_now_iso)
    stage: str
    agent: str
    status: str
    message: str
    data: dict[str, Any] = Field(default_factory=dict)


class RepositoryUnderstanding(BaseModel):
    """What the Repository Understanding Agent learned."""

    summary: str
    languages: dict[str, int] = Field(default_factory=dict)
    frameworks: list[str] = Field(default_factory=list)
    modules: dict[str, int] = Field(default_factory=dict)
    key_files: list[str] = Field(default_factory=list)
    source_paths: list[str] = Field(default_factory=list)
    total_files: int = 0
    truncated: bool = False
    degraded: bool = False  # True when only metadata was available

    # "ai" = files were read and analysed by the LLM; "heuristic" = not.
    analysis_mode: str = "heuristic"
    fallback_reason: str | None = None
    model_used: str | None = None
    relevant_files: list[RelevantFile] = Field(default_factory=list)
    relationships: list[FileRelationship] = Field(default_factory=list)
    affected_areas: list[str] = Field(default_factory=list)
    task_files: dict[str, list[str]] = Field(default_factory=dict)
    task_scope_resolutions: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    confidence: float | None = None
    files_read: int = 0
    content_chars_sent: int = 0


def _merge_dicts(left: dict, right: dict) -> dict:
    return {**(left or {}), **(right or {})}


class DevPilotState(TypedDict, total=False):
    """State passed between nodes. Lists/dicts merge instead of overwrite."""

    run_id: str
    repository: RepositoryContext
    issue: dict[str, Any]
    analysis: IssueAnalysisResult
    plan: EngineeringPlanResult
    plan_status: str
    approval_status: str

    repository_understanding: RepositoryUnderstanding
    tasks: list[ExecutableTask]
    current_task_id: str | None
    handoff: dict[str, Any]  # context slice prepared for the next agent

    status: str
    current_stage: str
    stage_status: Annotated[dict[str, str], _merge_dicts]
    events: Annotated[list[ExecutionEvent], operator.add]
    errors: Annotated[list[str], operator.add]
    results: Annotated[dict[str, Any], _merge_dicts]
    source_revision: str
    file_contents: Annotated[dict[str, str], _merge_dicts]


class WorkflowTransitionError(Exception):
    """A workflow step was requested that isn't allowed yet."""

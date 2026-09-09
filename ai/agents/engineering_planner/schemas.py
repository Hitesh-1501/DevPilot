from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    """What kind of work a task is, for routing/filtering in the UI."""

    BACKEND = "backend"
    FRONTEND = "frontend"
    DATABASE = "database"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    DEVOPS = "devops"
    OTHER = "other"


class TaskPriority(str, Enum):
    """How important a task is relative to the others in the plan."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskComplexity(str, Enum):
    """A rough, t-shirt-size estimate of effort — not story points or
    hours, since the agent has no reliable basis for that precision."""

    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    X_LARGE = "x_large"


class EngineeringTask(BaseModel):
    """One task within an engineering plan."""

    id: str = Field(
        description=(
            "A short, unique identifier for this task within the "
            "plan, e.g. 'T1', 'T2'. Referenced by other tasks' "
            "`dependencies`."
        )
    )

    title: str = Field(description="A short, specific task title.")

    description: str = Field(
        description=(
            "What needs to be done and why, specific enough for a "
            "developer to start work without needing to ask "
            "clarifying questions."
        )
    )

    type: TaskType

    priority: TaskPriority

    dependencies: list[str] = Field(
        default_factory=list,
        description=(
            "IDs of other tasks in this same plan that must be "
            "completed before this one can start. Empty if this task "
            "has no prerequisites."
        ),
    )

    estimated_complexity: TaskComplexity


class EngineeringPlanResult(BaseModel):
    """The Engineering Planner agent's structured output.

    This is the exact shape requested for Day 19: a summary, an
    approach, an ordered task breakdown, and a testing strategy. Like
    ``IssueAnalysisResult`` in Day 17/18, this schema is also the
    structured-output contract handed directly to the LLM client.
    """

    summary: str = Field(
        description="A short summary of what this plan accomplishes."
    )

    approach: str = Field(
        description=(
            "The overall implementation approach/strategy, in plain "
            "language — not code, not a file-by-file diff."
        )
    )

    tasks: list[EngineeringTask] = Field(
        description="The ordered breakdown of work, at least one task."
    )

    testing_strategy: list[str] = Field(
        default_factory=list,
        description=(
            "How this change should be tested/verified — specific "
            "checks or test types, not a generic 'write tests'."
        ),
    )

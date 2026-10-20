from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RequiredFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=240)
    provenance: Literal["ai_suggestion"] = "ai_suggestion"
    rationale: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    action: Literal["create", "modify", "delete"] | None = Field(
        default=None,
        description=(
            "Optional intended action. Leave null when repository evidence is "
            "insufficient to distinguish create, modify, or delete."
        ),
    )
    relevance: Literal["low", "medium", "high"] | None = Field(
        default=None,
        description=(
            "Optional AI-assessed relevance to the issue and plan. This is not "
            "repository verification or measured confidence."
        ),
    )
    resolution_status: Literal[
        "unverified", "exact", "unique_basename", "ambiguous", "missing", "invalid", "unavailable", "absent_create"
    ] = Field(
        default="unverified",
        description="Repository-tree resolution saved by DevPilot; never trusted from model output.",
    )
    requested_path: str | None = Field(
        default=None,
        description="Original AI candidate when a unique basename was resolved to a full repository path.",
    )
    resolution_matches: list[str] = Field(
        default_factory=list,
        max_length=12,
        description="Bounded repository paths supporting an exact, unique, or ambiguous resolution.",
    )

    @field_validator("path")
    @classmethod
    def safe_path(cls, value: str) -> str:
        # These are candidates, never authority to read or modify a file.
        parts = value.split("/")
        protected = {".git", ".ssh", ".aws", ".github"}
        manifests = {"package.json", "package-lock.json", "pyproject.toml", "requirements.txt",
                     "dockerfile", "docker-compose.yml", "compose.yml", "alembic.ini",
                     "cargo.toml", "go.mod", "go.sum", "gemfile", "makefile", ".gitmodules", ".npmrc"}
        devices = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
        if (value != value.strip() or "\\" in value or ":" in value
                or any(ord(c) < 32 or c in "%*?<>|" for c in value)
                or any(p in {"", ".", ".."} or p.endswith((" ", ".")) for p in parts)
                or any(p.lower() in protected or p.lower().startswith(".env") for p in parts)
                or any(p.split(".")[0].upper() in devices for p in parts)
                or parts[-1].lower().endswith((".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".config"))
                or parts[-1].lower() in manifests):
            raise ValueError("File candidate must be a safe, unprotected repository-relative path.")
        return value


class PlanReviewDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    business_impact: str = Field(min_length=1, max_length=4000)
    implementation_risk: Literal["low", "medium", "high", "unknown"]
    risk_rationale: str = Field(min_length=1, max_length=4000)
    rollback_plan: str = Field(min_length=1, max_length=4000)
    required_files: list[RequiredFile] = Field(max_length=30)
    estimated_effort: str = Field(min_length=1, max_length=2000,
                                 description="Unmeasured AI guidance with assumptions and uncertainty, not measured hours.")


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

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$",
        description=(
            "A short, unique identifier for this task within the "
            "plan, e.g. 'T1', 'T2'. Referenced by other tasks' "
            "`dependencies`."
        )
    )

    title: str = Field(min_length=1, max_length=300, description="A short, specific task title.")

    description: str = Field(min_length=1, max_length=6000,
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

    proposed_files: list[str] = Field(
        default_factory=list,
        max_length=30,
        description=(
            "Paths from review_details.required_files associated with this task. "
            "They remain unverified AI candidates until repository inspection."
        ),
    )


class EngineeringPlanResult(BaseModel):
    """The Engineering Planner agent's structured output.

    This is the exact shape requested for Day 19: a summary, an
    approach, an ordered task breakdown, and a testing strategy. Like
    ``IssueAnalysisResult`` in Day 17/18, this schema is also the
    structured-output contract handed directly to the LLM client.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, revalidate_instances="always")

    # Nullable for historical plans. New generations and approvals require it.
    review_details: PlanReviewDetails | None = None

    summary: str = Field(min_length=1, max_length=6000,
        description="A short summary of what this plan accomplishes."
    )

    approach: str = Field(min_length=1, max_length=12000,
        description=(
            "The overall implementation approach/strategy, in plain "
            "language — not code, not a file-by-file diff."
        )
    )

    tasks: list[EngineeringTask] = Field(max_length=100,
        description="The ordered breakdown of work, at least one task."
    )

    testing_strategy: list[str] = Field(
        default_factory=list,
        description=(
            "How this change should be tested/verified — specific "
            "checks or test types, not a generic 'write tests'."
        ),
    )

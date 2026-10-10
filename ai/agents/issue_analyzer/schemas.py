from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class IssueSeverity(str, Enum):
    """How urgent an issue is to fix, as judged by the agent."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IssueAnalysisResult(BaseModel):
    """The Issue Analyzer agent's structured output.

    This is the exact shape requested for Day 17: problem summary,
    possible cause, severity, affected areas, and recommendations.
    It's also the schema handed to ``LLMClient.generate_structured``,
    so it doubles as the model's structured-output contract — the
    fields here are what a real provider (Day 18) will be asked to
    fill in, not just a response wrapper.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    problem_summary: str = Field(min_length=1, max_length=6000,
        description="What is actually going wrong, in plain language."
    )

    possible_cause: str = Field(min_length=1, max_length=6000,
        description=(
            "The agent's best-supported hypothesis for the root "
            "cause, given only the information it was provided."
        )
    )

    severity: IssueSeverity = Field(
        description="How urgent this is to fix, judged by user impact."
    )

    affected_areas: list[str] = Field(
        default_factory=list,
        description=(
            "Parts of the system likely involved (modules, features, "
            "components) implied by the issue and repository context."
        ),
    )

    recommendations: list[str] = Field(
        default_factory=list,
        description="Concrete next steps for a developer, in priority order.",
    )

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description=(
            "The agent's self-reported confidence in this analysis, "
            "0.0-1.0. Not a guarantee of correctness — a hint for "
            "how much a human should double-check it."
        ),
    )

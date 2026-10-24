from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FileAction(str, Enum):
    MODIFY = "modify"
    CREATE = "create"
    DELETE = "delete"


class FileModification(BaseModel):
    """One proposed file change. Original content and patches are derived from trusted input."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=240)
    action: FileAction
    explanation: str = Field(min_length=1, max_length=4000)
    new_content: str | None = Field(default=None, max_length=40_000)
    patch: str | None = Field(default=None, max_length=100_000)
    original_content: str | None = Field(default=None, max_length=40_000)


class RequirementEvidence(BaseModel):
    """Unverified model explanation, never a test result or human approval."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    requirement: str = Field(min_length=1, max_length=1000)
    paths: list[str] = Field(min_length=1, max_length=12)
    explanation: str = Field(min_length=1, max_length=2000)


class CodeChangeResult(BaseModel):
    """Provider-neutral structured output for one executable task."""

    model_config = ConfigDict(
        extra="forbid", revalidate_instances="always"
    )

    task_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    summary: str = Field(min_length=1, max_length=6000)
    outcome: Literal["proposal", "clarification_required"] = "proposal"
    clarification_reason: Literal["missing_requirements", "insufficient_repository_context", "non_code_task"] | None = None
    files: list[FileModification] = Field(default_factory=list, max_length=12)
    requirement_evidence: list[RequirementEvidence] = Field(default_factory=list, max_length=12)
    risk_notes: str | None = Field(default=None, max_length=4000)
    dependencies_added: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def coherent_outcome(self):
        if self.outcome == "proposal" and (not self.files or self.clarification_reason is not None):
            raise ValueError("A proposal requires files and cannot also request clarification.")
        if self.outcome == "clarification_required" and (
            self.files or self.requirement_evidence or self.dependencies_added or self.clarification_reason is None
        ):
            raise ValueError("Clarification requires a reason and must not contain changes.")
        return self


class PatchValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    validated_files: list[str] = Field(default_factory=list)

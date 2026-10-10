from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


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


class CodeChangeResult(BaseModel):
    """Provider-neutral structured output for one executable task."""

    model_config = ConfigDict(
        extra="forbid", revalidate_instances="always"
    )

    task_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    summary: str = Field(min_length=1, max_length=6000)
    files: list[FileModification] = Field(min_length=1, max_length=12)
    risk_notes: str | None = Field(default=None, max_length=4000)
    dependencies_added: list[str] = Field(default_factory=list, max_length=20)


class PatchValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    validated_files: list[str] = Field(default_factory=list)

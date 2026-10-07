from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class FileAction(str, Enum):
    MODIFY = "modify"
    CREATE = "create"
    DELETE = "delete"


class FileModification(BaseModel):
    """Represents a planned or generated change to a single repository file."""

    path: str = Field(..., description="Repository-relative file path (e.g. 'src/utils/helpers.py').")
    action: FileAction = Field(default=FileAction.MODIFY, description="Modification action.")
    explanation: str = Field(..., description="Why this file was changed to satisfy the task.")
    new_content: str | None = Field(
        default=None,
        description="Full updated content for modify/create, or None if deleted or using patch only.",
    )
    patch: str | None = Field(
        default=None,
        description="Unified diff format representation (diff -u / diff --git).",
    )
    original_content: str | None = Field(
        default=None,
        description="Reference/original content snippet prior to modification.",
    )


class CodeChangeResult(BaseModel):
    """Structured output returned by the Coding Agent for one ExecutableTask."""

    task_id: str = Field(..., description="ID of the ExecutableTask this change satisfies.")
    summary: str = Field(..., description="High-level engineering explanation of what was implemented.")
    files: list[FileModification] = Field(
        default_factory=list,
        description="List of file modifications produced for this task.",
    )
    risk_notes: str | None = Field(
        default=None,
        description="Any potential regression risks or caveats for the reviewer.",
    )
    dependencies_added: list[str] = Field(
        default_factory=list,
        description="Any package dependencies introduced or modified.",
    )


class PatchValidationResult(BaseModel):
    """Result of deterministic safety and correctness validation on generated code changes."""

    is_valid: bool = Field(..., description="True if all security and consistency checks passed.")
    errors: list[str] = Field(default_factory=list, description="Validation failure messages if any.")
    warnings: list[str] = Field(default_factory=list, description="Non-fatal warning notices.")
    validated_files: list[str] = Field(
        default_factory=list,
        description="List of repository-relative paths that passed validation.",
    )

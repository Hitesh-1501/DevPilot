from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field
from ai.agents.task_breakdown.findings import InspectionArtifact


class WorkflowStartRequest(BaseModel):
    repository_id: uuid.UUID
    issue_number: int
    request_id: uuid.UUID | None = None
    plan_id: uuid.UUID | None = Field(
        default=None, description="Defaults to the issue's latest plan."
    )


class ScopeRevisionRequest(BaseModel):
    """Explicit choices for ambiguous repository-backed plan paths."""

    selections: dict[str, str] = Field(default_factory=dict)


class PostChangeRequest(BaseModel):
    execute_tests: bool = False
    request_id: uuid.UUID | None = None


class TaskExecutionRequest(BaseModel):
    request_id: uuid.UUID | None = None


class WorkflowStageResponse(BaseModel):
    key: str
    label: str
    agent: str
    status: str
    started_at: datetime | None = None
    finished_at: datetime | None = None


class WorkflowTaskResponse(BaseModel):
    id: str
    title: str
    description: str
    type: str
    priority: str
    dependencies: list[str]
    estimated_complexity: str
    related_files: list[str]
    related_files_verified: bool = False
    authorized_create_files: list[str] = Field(default_factory=list)
    scope_resolutions: list[dict[str, Any]] = Field(default_factory=list)
    expected_outcome: str
    status: str
    order: int
    agent: str
    branch: dict[str, Any] | None = None
    code_change: dict[str, Any] | None = None
    diagnostic: dict[str, Any] | None = None
    findings_artifact: InspectionArtifact | None = None
    verification: dict[str, Any] | None = None


class WorkflowEventResponse(BaseModel):
    task_id: str | None = None
    sequence: int
    stage: str
    agent: str
    status: str
    message: str
    created_at: datetime


class WorkflowRunResponse(BaseModel):
    id: uuid.UUID
    repository_id: uuid.UUID
    repository_full_name: str
    issue_id: uuid.UUID
    issue_number: int
    issue_title: str
    plan_id: uuid.UUID
    source_branch: str | None = None
    source_revision: str | None = None
    status: str
    current_stage: str | None
    current_task_id: str | None
    stages: list[WorkflowStageResponse]
    tasks: list[WorkflowTaskResponse]
    repository_understanding: dict[str, Any] | None
    post_change: dict[str, Any] | None = None
    errors: list[str]
    events: list[WorkflowEventResponse]
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    lifecycle_phase: str
    coding_status: str | None = None
    downstream_status: str | None = None
    publication_status: str | None = None
    coding_completed_at: datetime | None = None
    downstream_completed_at: datetime | None = None
    publication_completed_at: datetime | None = None
    lifecycle_legacy_derived: bool = False


class WorkflowRunListResponse(BaseModel):
    runs: list[WorkflowRunResponse]

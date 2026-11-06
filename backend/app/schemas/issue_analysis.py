from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class IssueAnalysisResponse(BaseModel):
    """One AI analysis run for an issue."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    issue_id: uuid.UUID
    status: str
    model_used: str
    source_branch: str | None = None
    source_revision: str | None = None
    private_ai_authorization_id: uuid.UUID | None = None
    problem_summary: str | None
    possible_cause: str | None
    severity: str | None
    affected_areas: list[str]
    recommendations: list[str]
    reusable_knowledge: list[dict] = Field(default_factory=list)
    confidence: float | None
    error_message: str | None
    created_at: datetime


class IssueAnalysisListResponse(BaseModel):
    """Full analysis history for an issue, most recent first."""

    analyses: list[IssueAnalysisResponse]


class PrivateAIDataAuthorizationRequest(BaseModel):
    accepted: bool


class PrivateAIDataAuthorizationResponse(BaseModel):
    authorization_id: uuid.UUID | None = None
    required: bool
    accepted: bool
    provider_identifier: str
    external_provider: bool
    data_categories: list[str]
    repository_visibility: str
    accepted_at: datetime | None = None


class IssueAnalysisRequest(BaseModel):
    private_ai_authorization_id: uuid.UUID | None = None
    reusable_knowledge_ids: list[uuid.UUID] = Field(default_factory=list, max_length=3)

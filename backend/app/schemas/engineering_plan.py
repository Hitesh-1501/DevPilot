from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from ai.agents.engineering_planner.schemas import PlanReviewDetails


class EngineeringPlanDecisionRequest(BaseModel):
    rationale: str | None = Field(default=None, max_length=2000)


class EngineeringTaskResponse(BaseModel):
    """One task within a generated engineering plan."""

    id: str
    title: str
    description: str
    type: str
    priority: str
    dependencies: list[str]
    estimated_complexity: str
    proposed_files: list[str] = Field(default_factory=list)


class EngineeringPlanResponse(BaseModel):
    """One AI-generated engineering plan for an issue."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    issue_id: uuid.UUID
    analysis_id: uuid.UUID
    status: str
    approval_status: str
    model_used: str
    source_branch: str | None = None
    source_revision: str | None = None
    summary: str | None
    approach: str | None
    tasks: list[EngineeringTaskResponse]
    testing_strategy: list[str]
    review_details: PlanReviewDetails | None = None
    error_message: str | None
    created_at: datetime


class EngineeringPlanListResponse(BaseModel):
    """Full plan history for an issue, most recent first."""

    plans: list[EngineeringPlanResponse]

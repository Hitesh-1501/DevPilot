from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


ReviewDecisionValue = Literal["approved", "changes_requested", "rejected"]


class ReviewDecisionRequest(BaseModel):
    decision: ReviewDecisionValue
    rationale: str = Field(min_length=10, max_length=2000)


class DocumentationDraftRequest(BaseModel):
    expected_version: int | None = Field(default=None, ge=1)
    pr_title: str = Field(min_length=1, max_length=256)
    pr_description: str = Field(min_length=1, max_length=20_000)
    changelog: str = Field(min_length=1, max_length=10_000)
    implementation_notes: str = Field(default="", max_length=10_000)
    testing_summary: str = Field(default="", max_length=10_000)
    review_summary: str = Field(default="", max_length=10_000)
    known_limitations: str = Field(default="", max_length=10_000)


class PublicationPrepareRequest(BaseModel):
    commit_message: str = Field(min_length=1, max_length=256)


class PublicationApprovalRequest(BaseModel):
    approval_digest: str = Field(min_length=64, max_length=64)
    acknowledge_tests_not_run: bool = False


class PublicationExecuteRequest(BaseModel):
    approval_digest: str = Field(min_length=64, max_length=64)


class ReviewDecisionResponse(BaseModel):
    id: uuid.UUID
    decision: ReviewDecisionValue
    rationale: str
    reviewer_user_id: uuid.UUID
    proposal_digest: str
    created_at: datetime
    updated_at: datetime


class DocumentationDraftResponse(BaseModel):
    id: uuid.UUID
    version: int
    proposal_digest: str
    pr_title: str
    pr_description: str
    changelog: str
    implementation_notes: str
    testing_summary: str
    review_summary: str
    known_limitations: str
    created_at: datetime
    updated_at: datetime


class PublicationResponse(BaseModel):
    id: uuid.UUID
    status: str
    approval_digest: str
    documentation_version: int
    source_repository: str
    base_branch: str
    base_sha: str
    head_branch: str
    commit_message: str
    tests_not_run_acknowledged: bool
    approved_at: datetime | None
    commit_sha: str | None
    branch_sha: str | None
    pr_number: int | None
    pr_url: str | None
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class PublicationLifecycleResponse(BaseModel):
    proposal_digest: str | None
    ready: bool
    blockers: list[str]
    changed_files: list[str]
    testing_status: str | None
    review: ReviewDecisionResponse | None
    documentation: DocumentationDraftResponse | None
    publication: PublicationResponse | None


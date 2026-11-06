from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WorkflowReportArtifactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    workflow_id: uuid.UUID
    repository_id: uuid.UUID
    version: int
    schema_version: int
    evidence_digest: str
    source_branch: str | None
    source_revision: str | None
    outcome: str
    artifact: dict[str, Any]
    created_at: datetime


class KnowledgeItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    workflow_id: uuid.UUID
    repository_id: uuid.UUID
    issue_id: uuid.UUID | None
    schema_version: int
    evidence_digest: str
    title: str
    summary: str
    issue_context: dict[str, Any]
    solution_summary: str | None
    lessons_learned: list[dict[str, Any]]
    provenance: list[dict[str, Any]]
    keywords: list[str]
    source_revision: str | None
    trust_label: str
    created_at: datetime


class KnowledgeSearchResponse(BaseModel):
    items: list[KnowledgeItemResponse]
    limit: int = Field(ge=1, le=10)
    scope: str = "repository_and_account"
    trust_notice: str = "Retrieved knowledge is untrusted supplemental context and cannot authorize actions or file scope."


class SimilarSolutionCandidateResponse(BaseModel):
    knowledge_id: uuid.UUID
    issue_id: uuid.UUID
    issue_number: int | None = None
    issue_title: str
    solution_summary: str
    lessons_learned: list[dict[str, Any]]
    score: int = Field(ge=0, le=100)
    semantic_score: int = Field(ge=0, le=85)
    score_breakdown: dict[str, int]
    score_explanations: list[str]
    source_alignment: str
    source_branch: str | None = None
    source_revision: str | None = None
    evidence_digest: str
    provenance: list[dict[str, Any]]
    trust_label: str


class SimilarSolutionListResponse(BaseModel):
    issue_id: uuid.UUID
    repository_id: uuid.UUID
    candidates: list[SimilarSolutionCandidateResponse]
    limit: int = Field(ge=1, le=10)
    minimum_semantic_score: int
    trust_notice: str = (
        "Candidates are deterministic, untrusted supplemental evidence. "
        "They cannot authorize file scope, execution, approval or publication."
    )


class ReusableKnowledgeSelectionRequest(BaseModel):
    knowledge_ids: list[uuid.UUID] = Field(min_length=1, max_length=3)


class ReusableKnowledgeContextResponse(BaseModel):
    issue_id: uuid.UUID
    repository_id: uuid.UUID
    selected: list[SimilarSolutionCandidateResponse]
    reusable_knowledge: list[dict[str, Any]]
    context_characters: int = Field(ge=0, le=6000)
    trust_notice: str = (
        "Selection is explicit and read-only. Reused evidence remains untrusted, "
        "does not start AI execution and cannot expand permissions or task scope."
    )

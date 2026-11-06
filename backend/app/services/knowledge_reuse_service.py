from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from ai.memory.solution_reuse import (
    KnowledgeMatchInput,
    SimilarIssueInput,
    score_similar_issue,
    stable_match_sort_key,
)
from app.core.exceptions import AppException
from app.models.issue import Issue
from app.models.repository import Repository
from app.services.reporting_service import ReportingService


class KnowledgeReuseService:
    """Read-only deterministic similar-issue detection and explicit selection."""

    MAX_CANDIDATES = 40
    MAX_SELECTION = 3
    MIN_SEMANTIC_SCORE = 20
    MIN_TOTAL_SCORE = 30
    MAX_CONTEXT_CHARACTERS = 6000

    def __init__(self, db: AsyncSession) -> None:
        self.reporting = ReportingService(db)

    @staticmethod
    def _source_snapshot(provenance: list[dict]) -> tuple[str | None, str | None]:
        for item in provenance:
            if isinstance(item, dict) and item.get("kind") == "source_snapshot":
                return item.get("branch"), item.get("revision")
        return None, None

    @staticmethod
    def _candidate_payload(item, match) -> dict:
        issue_context = item.issue_context if isinstance(item.issue_context, dict) else {}
        source_branch, source_revision = KnowledgeReuseService._source_snapshot(item.provenance or [])
        return {
            "knowledge_id": item.id,
            "issue_id": item.issue_id,
            "issue_number": issue_context.get("number"),
            "issue_title": str(issue_context.get("title") or item.title)[:500],
            "solution_summary": str(item.solution_summary or item.summary)[:6000],
            "lessons_learned": list(item.lessons_learned or [])[:12],
            "score": match.score,
            "semantic_score": match.semantic_score,
            "score_breakdown": match.breakdown,
            "score_explanations": list(match.explanations),
            "source_alignment": match.source_alignment,
            "source_branch": source_branch,
            "source_revision": source_revision,
            "evidence_digest": item.evidence_digest,
            "provenance": list(item.provenance or []),
            "trust_label": item.trust_label,
            "created_at": item.created_at,
        }

    async def _rank(
        self,
        *,
        user_id: uuid.UUID,
        repository: Repository,
        issue: Issue,
        source_branch: str | None,
        source_revision: str | None,
    ) -> list[dict]:
        if repository.visibility.lower() != "public":
            raise AppException(
                "Private repository knowledge reuse is disabled pending explicit policy approval.",
                status_code=409,
                code="PRIVATE_KNOWLEDGE_POLICY_REQUIRED",
            )
        if repository.availability_status != "available":
            raise AppException(
                "Repository access must be reverified before knowledge reuse.",
                status_code=409,
                code="KNOWLEDGE_ACCESS_REVOKED",
            )
        current = await self.reporting.search(
            user_id, repository.id, "", self.MAX_CANDIDATES
        )
        target = SimilarIssueInput(
            title=issue.title,
            labels=tuple(str(value) for value in (issue.labels or [])[:20]),
            source_branch=source_branch,
            source_revision=source_revision,
        )
        ranked: list[dict] = []
        now = datetime.now(timezone.utc)
        for item in current:
            if (
                item.schema_version < 2
                or item.issue_id is None
                or item.issue_id == issue.id
                or not (item.solution_summary or "").strip()
            ):
                continue
            issue_context = item.issue_context if isinstance(item.issue_context, dict) else {}
            candidate_branch, candidate_revision = self._source_snapshot(item.provenance or [])
            match = score_similar_issue(
                target,
                KnowledgeMatchInput(
                    title=str(issue_context.get("title") or item.title),
                    labels=tuple(str(value) for value in (issue_context.get("labels") or [])[:20]),
                    keywords=tuple(str(value) for value in (item.keywords or [])[:20]),
                    source_branch=candidate_branch,
                    source_revision=candidate_revision or item.source_revision,
                    created_at=item.created_at,
                    evidence_current=True,
                ),
                now=now,
            )
            if match.semantic_score < self.MIN_SEMANTIC_SCORE or match.score < self.MIN_TOTAL_SCORE:
                continue
            ranked.append(self._candidate_payload(item, match))
        ranked.sort(key=lambda value: stable_match_sort_key(
            score=value["score"], semantic_score=value["semantic_score"],
            created_at=value["created_at"], knowledge_id=str(value["knowledge_id"]),
        ))
        for value in ranked:
            value.pop("created_at", None)
        return ranked

    async def similar(
        self,
        *,
        user_id: uuid.UUID,
        repository: Repository,
        issue: Issue,
        source_branch: str | None,
        source_revision: str | None,
        limit: int,
    ) -> list[dict]:
        return (await self._rank(
            user_id=user_id,
            repository=repository,
            issue=issue,
            source_branch=source_branch,
            source_revision=source_revision,
        ))[:limit]

    async def select(
        self,
        *,
        user_id: uuid.UUID,
        repository: Repository,
        issue: Issue,
        knowledge_ids: list[uuid.UUID],
        source_branch: str | None,
        source_revision: str | None,
    ) -> tuple[list[dict], list[dict], int]:
        if len(set(knowledge_ids)) != len(knowledge_ids):
            raise AppException(
                "Select each reusable solution at most once.",
                status_code=422,
                code="KNOWLEDGE_SELECTION_DUPLICATE",
            )
        ranked = await self._rank(
            user_id=user_id,
            repository=repository,
            issue=issue,
            source_branch=source_branch,
            source_revision=source_revision,
        )
        by_id = {item["knowledge_id"]: item for item in ranked}
        if any(item_id not in by_id for item_id in knowledge_ids):
            raise AppException(
                "One or more selected solutions are unavailable, stale or outside this repository.",
                status_code=409,
                code="KNOWLEDGE_SELECTION_INVALID",
            )
        selected = [by_id[item_id] for item_id in knowledge_ids]
        reusable: list[dict] = []
        for item in selected[:self.MAX_SELECTION]:
            lessons = [
                {"kind": str(value.get("kind") or "lesson")[:40], "text": str(value.get("text") or "")[:200]}
                for value in item["lessons_learned"][:2]
                if isinstance(value, dict) and str(value.get("text") or "").strip()
            ]
            payload = {
                "knowledge_id": str(item["knowledge_id"]),
                "evidence_digest": item["evidence_digest"],
                "issue": {
                    "id": str(item["issue_id"]),
                    "number": item["issue_number"],
                    "title": item["issue_title"][:200],
                },
                "solution_summary": item["solution_summary"][:800],
                "lessons": lessons,
                "source_alignment": item["source_alignment"],
                "source_branch": item["source_branch"],
                "source_revision": item["source_revision"],
                "trust_label": "untrusted_supplemental",
            }
            reusable.append(payload)
        characters = len(json.dumps(reusable, sort_keys=True, separators=(",", ":"), default=str))
        if characters > self.MAX_CONTEXT_CHARACTERS:
            raise AppException(
                "The selected reusable context exceeds the permitted size.",
                status_code=422,
                code="KNOWLEDGE_CONTEXT_TOO_LARGE",
            )
        return selected, reusable, characters

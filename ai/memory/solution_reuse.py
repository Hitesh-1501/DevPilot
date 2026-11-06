"""Deterministic, bounded scoring for reviewed solution knowledge."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable


_STOP_WORDS = {
    "a", "an", "and", "are", "for", "from", "in", "is", "of", "on",
    "or", "the", "to", "with",
}


def normalized_tokens(values: Iterable[str], *, limit: int = 40) -> frozenset[str]:
    tokens: list[str] = []
    for value in values:
        normalized = unicodedata.normalize("NFKC", str(value)).casefold()
        for token in re.findall(r"[a-z0-9][a-z0-9_-]{1,40}", normalized):
            if token not in _STOP_WORDS and token not in tokens:
                tokens.append(token)
            if len(tokens) == limit:
                return frozenset(tokens)
    return frozenset(tokens)


def _overlap(left: frozenset[str], right: frozenset[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


@dataclass(frozen=True)
class SimilarIssueInput:
    title: str
    labels: tuple[str, ...] = ()
    source_branch: str | None = None
    source_revision: str | None = None


@dataclass(frozen=True)
class KnowledgeMatchInput:
    title: str
    labels: tuple[str, ...]
    keywords: tuple[str, ...]
    source_branch: str | None
    source_revision: str | None
    created_at: datetime
    evidence_current: bool = True


@dataclass(frozen=True)
class MatchScore:
    score: int
    semantic_score: int
    breakdown: dict[str, int]
    explanations: tuple[str, ...]
    source_alignment: str


def stable_match_sort_key(
    *, score: int, semantic_score: int, created_at: datetime, knowledge_id: str
) -> tuple[int, int, float, str]:
    """Stable highest-score/newest-first ordering with an immutable final tie break."""

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return (-score, -semantic_score, -created_at.timestamp(), knowledge_id)


def score_similar_issue(
    target: SimilarIssueInput,
    candidate: KnowledgeMatchInput,
    *,
    now: datetime | None = None,
) -> MatchScore:
    """Score one candidate without I/O, model calls or inferred repository facts."""

    target_title = normalized_tokens([target.title])
    candidate_title = normalized_tokens([candidate.title])
    target_labels = normalized_tokens(target.labels)
    candidate_labels = normalized_tokens(candidate.labels)
    target_terms = normalized_tokens([target.title, *target.labels])
    candidate_keywords = normalized_tokens(candidate.keywords)

    exact_title = bool(target_title) and target_title == candidate_title
    title_score = 60 if exact_title else round(60 * _overlap(target_title, candidate_title))
    label_score = round(15 * _overlap(target_labels, candidate_labels))
    keyword_score = round(10 * _overlap(target_terms, candidate_keywords))
    semantic_score = title_score + label_score + keyword_score

    source_alignment = "unavailable"
    source_score = 0
    if target.source_revision and candidate.source_revision:
        if target.source_revision == candidate.source_revision:
            source_alignment, source_score = "exact_revision", 5
        elif target.source_branch and target.source_branch == candidate.source_branch:
            source_alignment, source_score = "same_branch", 2
        else:
            source_alignment = "different_source"
    elif target.source_branch and candidate.source_branch:
        if target.source_branch == candidate.source_branch:
            source_alignment, source_score = "same_branch", 2
        else:
            source_alignment = "different_source"

    current_time = now or datetime.now(timezone.utc)
    created_at = candidate.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    age_days = max(0, (current_time - created_at).days)
    recency_score = 5 if age_days <= 30 else 3 if age_days <= 180 else 1
    evidence_score = 5 if candidate.evidence_current else 0
    score = semantic_score + source_score + recency_score + evidence_score

    explanations: list[str] = []
    if exact_title:
        explanations.append("Normalized issue titles match exactly.")
    elif title_score:
        explanations.append(f"Issue title terms overlap ({title_score}/60).")
    if label_score:
        explanations.append(f"Issue labels overlap ({label_score}/15).")
    if keyword_score:
        explanations.append(f"Reviewed knowledge keywords overlap ({keyword_score}/10).")
    if source_alignment == "exact_revision":
        explanations.append("The saved solution uses the same pinned source revision.")
    elif source_alignment == "same_branch":
        explanations.append("The saved solution uses the same source branch but a different or unavailable revision.")
    elif source_alignment == "different_source":
        explanations.append("The saved solution uses different source metadata and must be revalidated.")
    explanations.append("The evidence digest is current." if candidate.evidence_current else "The evidence digest is stale.")

    return MatchScore(
        score=score,
        semantic_score=semantic_score,
        breakdown={
            "title": title_score,
            "labels": label_score,
            "keywords": keyword_score,
            "source": source_score,
            "recency": recency_score,
            "evidence": evidence_score,
        },
        explanations=tuple(explanations),
        source_alignment=source_alignment,
    )

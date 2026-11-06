from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class IssueComment:
    """A single comment on the issue, for discussion-thread context."""

    author_login: str | None
    body: str


@dataclass(frozen=True)
class RepositoryContext:
    """The repository metadata an agent needs, not the whole ORM row.

    Agents depend on this small, explicit shape rather than the
    SQLAlchemy ``Repository`` model directly, so the AI layer has no
    dependency on the backend's database layer — it only knows about
    plain data it was handed.
    """

    owner: str
    name: str
    full_name: str
    description: str | None
    language: str | None
    default_branch: str


@dataclass(frozen=True)
class ReusableKnowledgeExcerpt:
    """Explicitly selected, bounded and untrusted reviewed evidence."""

    knowledge_id: str
    citation: str
    issue_title: str
    solution_summary: str
    lessons: tuple[str, ...] = ()
    source_alignment: str = "unavailable"
    source_revision: str | None = None


@dataclass(frozen=True)
class IssueAnalysisContext:
    """Everything the Issue Analyzer agent needs to analyze one issue.

    This is the "Context Builder" step from the AI architecture,
    scoped to the issue-analysis agent specifically: it assembles
    repository metadata, the issue itself, and (optionally) its
    discussion thread into one immutable object that the prompt
    builder turns into text and nothing else touches.
    """

    repository: RepositoryContext

    issue_number: int
    issue_title: str
    issue_body: str | None
    issue_state: str
    issue_labels: list[str]
    issue_author_login: str | None

    comments: list[IssueComment] = field(default_factory=list)
    reusable_knowledge: list[ReusableKnowledgeExcerpt] = field(default_factory=list)


def build_issue_analysis_context(
    *,
    repository_owner: str,
    repository_name: str,
    repository_full_name: str,
    repository_description: str | None,
    repository_language: str | None,
    repository_default_branch: str,
    issue_number: int,
    issue_title: str,
    issue_body: str | None,
    issue_state: str,
    issue_labels: list[str],
    issue_author_login: str | None,
    comments: list[IssueComment] | None = None,
    reusable_knowledge: list[ReusableKnowledgeExcerpt] | None = None,
) -> IssueAnalysisContext:
    """Assemble an ``IssueAnalysisContext`` from plain field values.

    Takes plain values rather than ORM objects or raw GitHub dicts on
    purpose — the caller (the backend service layer) is responsible
    for translating whatever it has (a ``Repository``/``Issue`` model,
    a live GitHub comments response) into these fields. That keeps
    this function testable without a database or an HTTP mock, and
    keeps the `ai/` package free of any dependency on `backend/`.
    """

    return IssueAnalysisContext(
        repository=RepositoryContext(
            owner=repository_owner,
            name=repository_name,
            full_name=repository_full_name,
            description=repository_description,
            language=repository_language,
            default_branch=repository_default_branch,
        ),
        issue_number=issue_number,
        issue_title=issue_title,
        issue_body=issue_body,
        issue_state=issue_state,
        issue_labels=issue_labels,
        issue_author_login=issue_author_login,
        comments=comments or [],
        reusable_knowledge=reusable_knowledge or [],
    )


def build_reusable_knowledge_excerpts(
    values: list[dict] | None,
) -> list[ReusableKnowledgeExcerpt]:
    """Re-validate persisted/API reuse payloads at the AI boundary."""

    excerpts: list[ReusableKnowledgeExcerpt] = []
    for value in (values or [])[:3]:
        if not isinstance(value, dict):
            continue
        knowledge_id = str(value.get("knowledge_id") or "")[:36]
        evidence_digest = str(value.get("evidence_digest") or "")[:64]
        issue = value.get("issue") if isinstance(value.get("issue"), dict) else {}
        solution = str(value.get("solution_summary") or "").strip()[:800]
        if not knowledge_id or not evidence_digest or not solution:
            continue
        lessons = tuple(
            str(item.get("text") or "").strip()[:200]
            for item in (value.get("lessons") or [])[:2]
            if isinstance(item, dict) and str(item.get("text") or "").strip()
        )
        excerpts.append(ReusableKnowledgeExcerpt(
            knowledge_id=knowledge_id,
            citation=f"knowledge:{knowledge_id}@{evidence_digest[:12]}",
            issue_title=str(issue.get("title") or "Prior reviewed issue")[:200],
            solution_summary=solution,
            lessons=lessons,
            source_alignment=str(value.get("source_alignment") or "unavailable")[:32],
            source_revision=(str(value.get("source_revision"))[:64] if value.get("source_revision") else None),
        ))
    return excerpts

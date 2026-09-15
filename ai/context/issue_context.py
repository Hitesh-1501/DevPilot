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
    )

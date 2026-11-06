from __future__ import annotations

from dataclasses import dataclass, field

from ai.context.issue_context import RepositoryContext, ReusableKnowledgeExcerpt


@dataclass(frozen=True)
class EngineeringPlanContext:
    """Everything the Engineering Planner agent needs.

    Deliberately built from the *analysis*, not the raw issue — the
    flow is Issue → Issue Analysis → Engineering Plan, and the plan is
    meant to act on the analyzed problem, not re-derive it from scratch.
    The issue's title/number are carried through only for orientation
    (so the plan can reference "the issue" naturally), not as the
    primary input.
    """

    repository: RepositoryContext

    issue_number: int
    issue_title: str

    analysis_problem_summary: str
    analysis_possible_cause: str
    analysis_severity: str
    analysis_affected_areas: list[str] = field(default_factory=list)
    analysis_recommendations: list[str] = field(default_factory=list)
    reusable_knowledge: list[ReusableKnowledgeExcerpt] = field(default_factory=list)


def build_engineering_plan_context(
    *,
    repository: RepositoryContext,
    issue_number: int,
    issue_title: str,
    analysis_problem_summary: str,
    analysis_possible_cause: str,
    analysis_severity: str,
    analysis_affected_areas: list[str] | None = None,
    analysis_recommendations: list[str] | None = None,
    reusable_knowledge: list[ReusableKnowledgeExcerpt] | None = None,
) -> EngineeringPlanContext:
    """Assemble an ``EngineeringPlanContext`` from plain field values.

    Takes an already-built ``RepositoryContext`` (the same dataclass
    the Issue Analyzer uses — see ``ai/context/issue_context.py``)
    rather than raw repository fields, since the caller will typically
    already have one built for the analysis step immediately before
    this one in the flow.
    """

    return EngineeringPlanContext(
        repository=repository,
        issue_number=issue_number,
        issue_title=issue_title,
        analysis_problem_summary=analysis_problem_summary,
        analysis_possible_cause=analysis_possible_cause,
        analysis_severity=analysis_severity,
        analysis_affected_areas=analysis_affected_areas or [],
        analysis_recommendations=analysis_recommendations or [],
        reusable_knowledge=reusable_knowledge or [],
    )

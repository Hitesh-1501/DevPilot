from ai.context.engineering_plan_context import build_engineering_plan_context
from ai.context.issue_context import RepositoryContext


def _repo() -> RepositoryContext:
    return RepositoryContext(
        owner="octo",
        name="repo",
        full_name="octo/repo",
        description="A test repo",
        language="Python",
        default_branch="main",
    )


def test_build_context_carries_all_fields_through():
    context = build_engineering_plan_context(
        repository=_repo(),
        issue_number=42,
        issue_title="Something broke",
        analysis_problem_summary="It broke.",
        analysis_possible_cause="A bug.",
        analysis_severity="high",
        analysis_affected_areas=["auth"],
        analysis_recommendations=["Fix it."],
    )

    assert context.repository == _repo()
    assert context.issue_number == 42
    assert context.issue_title == "Something broke"
    assert context.analysis_problem_summary == "It broke."
    assert context.analysis_severity == "high"
    assert context.analysis_affected_areas == ["auth"]
    assert context.analysis_recommendations == ["Fix it."]


def test_build_context_defaults_lists_to_empty():
    context = build_engineering_plan_context(
        repository=_repo(),
        issue_number=1,
        issue_title="Title",
        analysis_problem_summary="Summary",
        analysis_possible_cause="Cause",
        analysis_severity="low",
    )

    assert context.analysis_affected_areas == []
    assert context.analysis_recommendations == []


def test_context_is_immutable():
    import dataclasses
    import pytest

    context = build_engineering_plan_context(
        repository=_repo(),
        issue_number=1,
        issue_title="Title",
        analysis_problem_summary="Summary",
        analysis_possible_cause="Cause",
        analysis_severity="low",
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        context.issue_title = "Changed"

import pytest

from ai.agents.task_breakdown.execution import execution_method
from ai.agents.task_breakdown.findings import saved_inspection


@pytest.mark.parametrize("title,method", [
    ("Review existing Kotlin codebase and layout structure", "repository_inspection"),
    ("Define UI requirements and design specifications", "clarification"),
    ("Research user preferences", "clarification"),
    ("Prepare design specifications", "clarification"),
    ("Document implementation requirements", "clarification"),
    ("Inspect repository structure", "repository_inspection"),
    ("Implement empty date validation", "coding_agent"),
    ("Document date input requirements in README", "coding_agent"),
])
def test_conservative_dispatch(title, method):
    assert execution_method({"title": title}) == method


def test_inspection_reuses_only_scoped_fetched_evidence():
    task = {"id": "T2", "related_files": ["MainActivity.kt"]}
    context = {"source_revision": "a" * 40, "verified_file_contents": {"MainActivity.kt": "fun render() {}"}, "repository_understanding": {"relevant_files": [{"path": "MainActivity.kt", "role": "Date input screen"}, {"path": "Other.kt", "role": "Excluded"}]}}
    result = saved_inspection(task, context, "plan-1")
    assert result.status == "review_required"
    assert [f.path for f in result.findings] == ["MainActivity.kt"]
    assert result.findings[0].provenance == "saved_ai_inference"
    assert result.plan_id == "plan-1" and result.source_revision == "a" * 40
    context["verified_file_contents"] = {}
    with pytest.raises(ValueError):
        saved_inspection(task, context, "plan-1")
    context["source_revision"] = "main"
    with pytest.raises(ValueError):
        saved_inspection(task, context, "plan-1")

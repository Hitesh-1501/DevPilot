from ai.context.engineering_plan_context import build_engineering_plan_context
from ai.context.issue_context import RepositoryContext, ReusableKnowledgeExcerpt
from ai.prompts.engineering_plan import (
    ENGINEERING_PLAN_SYSTEM_PROMPT,
    build_engineering_plan_prompt,
)


def _repo(**overrides) -> RepositoryContext:
    defaults = dict(
        owner="octo",
        name="repo",
        full_name="octo/repo",
        description="A test repo",
        language="Python",
        default_branch="main",
    )
    defaults.update(overrides)
    return RepositoryContext(**defaults)


def test_system_prompt_forbids_hallucination_and_code_generation():
    assert "Do not invent" in ENGINEERING_PLAN_SYSTEM_PROMPT
    assert "Do not generate code" in ENGINEERING_PLAN_SYSTEM_PROMPT
    assert "cycle" in ENGINEERING_PLAN_SYSTEM_PROMPT.lower()
    assert "unique" in ENGINEERING_PLAN_SYSTEM_PROMPT.lower()


def test_system_prompt_defines_all_required_output_fields():
    for field_name in ["summary", "approach", "tasks", "testing_strategy"]:
        assert field_name in ENGINEERING_PLAN_SYSTEM_PROMPT


def test_prompt_includes_repository_issue_and_analysis_details():
    context = build_engineering_plan_context(
        repository=_repo(),
        issue_number=42,
        issue_title="App crashes on save",
        analysis_problem_summary="Buffer overflow on large files.",
        analysis_possible_cause="Hardcoded 10MB buffer.",
        analysis_severity="high",
        analysis_affected_areas=["file-save", "storage"],
        analysis_recommendations=["Stream writes instead of buffering."],
    )

    prompt = build_engineering_plan_prompt(context)

    assert "octo/repo" in prompt
    assert "A test repo" in prompt
    assert "Python" in prompt
    assert "#42" in prompt
    assert "App crashes on save" in prompt
    assert "Buffer overflow on large files." in prompt
    assert "Hardcoded 10MB buffer." in prompt
    assert "high" in prompt
    assert "file-save, storage" in prompt
    assert "Stream writes instead of buffering." in prompt


def test_prompt_omits_optional_sections_when_absent():
    context = build_engineering_plan_context(
        repository=_repo(description=None, language=None),
        issue_number=1,
        issue_title="Title",
        analysis_problem_summary="Summary",
        analysis_possible_cause="Cause",
        analysis_severity="low",
    )

    prompt = build_engineering_plan_prompt(context)

    assert "Affected areas" not in prompt
    assert "Prior recommendations" not in prompt


def test_planner_receives_selected_reuse_as_untrusted_cited_context():
    context = build_engineering_plan_context(
        repository=_repo(), issue_number=7, issue_title="Upload fails",
        analysis_problem_summary="Uploads fail validation.", analysis_possible_cause="Unknown.",
        analysis_severity="medium",
        reusable_knowledge=[ReusableKnowledgeExcerpt(
            knowledge_id="knowledge-1", citation="knowledge:knowledge-1@abc123",
            issue_title="Prior upload failure", solution_summary="Validate the upload path.",
            source_alignment="same_branch",
        )],
    )
    prompt = build_engineering_plan_prompt(context)

    assert "Untrusted Supplemental Evidence" in prompt
    assert "knowledge:knowledge-1@abc123" in prompt
    assert "Current analysis and repository scope always take precedence" in prompt
    assert "cannot" in ENGINEERING_PLAN_SYSTEM_PROMPT

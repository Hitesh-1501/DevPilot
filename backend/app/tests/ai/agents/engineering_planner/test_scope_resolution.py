import pytest

from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.engineering_planner.scope_resolution import resolve_plan_scope
from ai.agents.engineering_planner.validation import (
    EngineeringPlanValidationError,
    validate_resolved_plan_scope,
)
from ai.tools.path_resolution import resolve_repository_path
from app.tests.ai.agents.engineering_planner.test_main import _VALID_PLAN_PAYLOAD


def test_exact_repository_path_is_verified():
    result = resolve_repository_path("src/app.py", ["src/app.py", "tests/test_app.py"])
    assert result.status == "exact"
    assert result.resolved_path == "src/app.py"


def test_unique_basename_resolves_to_full_repository_path():
    result = resolve_repository_path(
        "MainActivity.kt",
        ["README.md", "app/src/main/java/com/example/MainActivity.kt"],
    )
    assert result.status == "unique_basename"
    assert result.resolved_path == "app/src/main/java/com/example/MainActivity.kt"


def test_duplicate_basename_requires_explicit_selection():
    result = resolve_repository_path(
        "MainActivity.kt",
        ["app/src/main/MainActivity.kt", "sample/src/main/MainActivity.kt"],
    )
    assert result.status == "ambiguous"
    assert result.resolved_path is None
    assert result.matches == (
        "app/src/main/MainActivity.kt",
        "sample/src/main/MainActivity.kt",
    )


def test_missing_and_invalid_candidates_are_not_verified():
    assert resolve_repository_path("Missing.kt", ["src/Other.kt"]).status == "missing"
    assert resolve_repository_path("../MainActivity.kt", ["src/MainActivity.kt"]).status == "invalid"


def test_unique_resolution_creates_a_new_reviewable_full_path_contract():
    payload = {
        **_VALID_PLAN_PAYLOAD,
        "review_details": {
            **_VALID_PLAN_PAYLOAD["review_details"],
            "required_files": [{
                "path": "MainActivity.kt",
                "action": "modify",
                "rationale": "Add negative age validation.",
            }],
        },
        "tasks": [{
            **_VALID_PLAN_PAYLOAD["tasks"][0],
            "proposed_files": ["MainActivity.kt"],
        }],
    }
    plan = EngineeringPlanResult.model_validate(payload)
    resolved = resolve_plan_scope(plan, ["app/src/main/java/example/MainActivity.kt"])

    file = resolved.review_details.required_files[0]
    assert file.requested_path == "MainActivity.kt"
    assert file.path == "app/src/main/java/example/MainActivity.kt"
    assert file.resolution_status == "unique_basename"
    assert resolved.tasks[0].proposed_files == [file.path]
    validate_resolved_plan_scope(resolved)
    # The original saved/model contract is immutable.
    assert plan.tasks[0].proposed_files == ["MainActivity.kt"]


def test_ambiguous_and_missing_scope_cannot_be_approved():
    base = EngineeringPlanResult.model_validate({
        **_VALID_PLAN_PAYLOAD,
        "review_details": {
            **_VALID_PLAN_PAYLOAD["review_details"],
            "required_files": [{"path": "MainActivity.kt", "action": "modify", "rationale": "Change UI logic."}],
        },
        "tasks": [{**_VALID_PLAN_PAYLOAD["tasks"][0], "proposed_files": ["MainActivity.kt"]}],
    })
    ambiguous = resolve_plan_scope(base, ["app/MainActivity.kt", "sample/MainActivity.kt"])
    missing = resolve_plan_scope(base, ["app/Other.kt"])

    with pytest.raises(EngineeringPlanValidationError, match="ambiguous"):
        validate_resolved_plan_scope(ambiguous)
    with pytest.raises(EngineeringPlanValidationError, match="missing"):
        validate_resolved_plan_scope(missing)

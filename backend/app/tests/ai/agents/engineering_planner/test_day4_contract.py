import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from pydantic import ValidationError
from ai.agents.engineering_planner.schemas import RequiredFile, EngineeringPlanResult
from ai.agents.engineering_planner.validation import validate_engineering_plan, EngineeringPlanValidationError
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.llm.base import LLMGenerationError
from ai.llm.structured import generate_validated
from app.tests.ai.agents.engineering_planner.test_main import _VALID_PLAN_PAYLOAD


@pytest.mark.parametrize("path", ["../secret", "/tmp/a", "C:/file", "src\\a.py", "src//a.py",
    "src/.git/config", "nested/.env.local", "a/.ssh/key", "a/.aws/config", "a/.github/workflows/a.yml",
    "package.json", "src/../a.py", "src/%2e%2e/a.py", "src/a\x00.py", "src/a.py.", "src/CON.py", "config/settings.yaml"])
def test_reject_unsafe_file_candidates(path):
    with pytest.raises(ValidationError):
        RequiredFile(path=path, rationale="Candidate")


def test_no_model_can_claim_repository_verification():
    with pytest.raises(ValidationError):
        RequiredFile(path="src/app.py", rationale="Claim", provenance="repository_verified")


def test_optional_file_action_is_strict_and_backward_compatible():
    assert RequiredFile(path="src/app.py", rationale="Candidate").action is None
    assert RequiredFile(path="src/app.py", rationale="Candidate", action="modify").action == "modify"
    assert RequiredFile(path="src/app.py", rationale="Candidate").relevance is None
    assert RequiredFile(path="src/app.py", rationale="Candidate", relevance="high").relevance == "high"
    with pytest.raises(ValidationError):
        RequiredFile(path="src/app.py", rationale="Candidate", action="rename")
    with pytest.raises(ValidationError):
        RequiredFile(path="src/app.py", rationale="Candidate", relevance="certain")


def test_task_file_candidates_must_reference_plan_candidates():
    payload = {
        **_VALID_PLAN_PAYLOAD,
        "tasks": [{**_VALID_PLAN_PAYLOAD["tasks"][0], "proposed_files": ["src/missing.py"]}],
    }
    plan = EngineeringPlanResult.model_validate(payload)
    with pytest.raises(EngineeringPlanValidationError, match="not present"):
        validate_engineering_plan(plan)


def test_legacy_plan_readable_but_not_approvable():
    legacy = EngineeringPlanResult.model_validate({**_VALID_PLAN_PAYLOAD, "review_details": None})
    validate_engineering_plan(legacy)
    with pytest.raises(EngineeringPlanValidationError, match="review details"):
        validate_engineering_plan(legacy, require_review=True)


@pytest.mark.parametrize("field,value", [("summary", " "), ("approach", ""), ("tasks", [{"id": "T 1"}])])
def test_malformed_plan_rejected(field, value):
    with pytest.raises(ValidationError):
        EngineeringPlanResult.model_validate({**_VALID_PLAN_PAYLOAD, field: value})


@pytest.mark.asyncio
async def test_provider_timeout_is_bounded():
    async def slow(**kwargs):
        await asyncio.sleep(1)
    client = AsyncMock()
    client.generate_structured = slow
    with patch("ai.llm.structured.GENERATION_TIMEOUT_SECONDS", .01):
        with pytest.raises(LLMGenerationError, match="timed out"):
            await generate_validated(client, system_prompt="", user_prompt="", response_model=IssueAnalysisResult)


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [{"private": "sensitive output"}, IssueAnalysisResult.model_construct(problem_summary="", possible_cause="", severity="invalid")])
async def test_malformed_provider_results_never_leak(payload):
    client = AsyncMock()
    client.generate_structured.return_value = payload
    with pytest.raises(LLMGenerationError, match="invalid structured output") as caught:
        await generate_validated(client, system_prompt="", user_prompt="", response_model=IssueAnalysisResult)
    assert "sensitive" not in str(caught.value)

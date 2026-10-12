import pytest

from ai.agents.engineering_planner.main import EngineeringPlannerAgent
from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.engineering_planner.validation import (
    EngineeringPlanValidationError,
)
from ai.context.engineering_plan_context import build_engineering_plan_context
from ai.context.issue_context import RepositoryContext
from ai.llm.base import LLMClient, LLMGenerationError
from app.tests.plan_fixtures import REVIEW_DETAILS


def _make_context():
    return build_engineering_plan_context(
        repository=RepositoryContext(
            owner="octo",
            name="repo",
            full_name="octo/repo",
            description="A test repo",
            language="Python",
            default_branch="main",
        ),
        issue_number=42,
        issue_title="App crashes on save",
        analysis_problem_summary="Buffer overflow.",
        analysis_possible_cause="Hardcoded buffer size.",
        analysis_severity="high",
        analysis_affected_areas=["file-save"],
        analysis_recommendations=["Stream writes."],
    )


class _FakeLLMClient(LLMClient):
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error
        self.received_system_prompt = None
        self.received_user_prompt = None

    @property
    def model_name(self) -> str:
        return "fake-model"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        self.received_system_prompt = system_prompt
        self.received_user_prompt = user_prompt

        if self._error is not None:
            raise self._error

        return response_model.model_validate(self._result)


_VALID_PLAN_PAYLOAD = {
    "review_details": REVIEW_DETAILS,
    "summary": "Fix the buffer overflow.",
    "approach": "Stream writes instead of buffering the whole file.",
    "tasks": [
        {
            "id": "T1",
            "title": "Replace fixed buffer with streaming writes",
            "description": "Rewrite the save path to stream to disk.",
            "type": "backend",
            "priority": "high",
            "dependencies": [],
            "estimated_complexity": "medium",
        },
        {
            "id": "T2",
            "title": "Add a regression test for large file saves",
            "description": "Cover files larger than the old buffer size.",
            "type": "testing",
            "priority": "high",
            "dependencies": ["T1"],
            "estimated_complexity": "small",
        },
    ],
    "testing_strategy": ["Save a file larger than 10MB and confirm no crash."],
}


@pytest.mark.asyncio
async def test_agent_defaults_to_mock_client():
    agent = EngineeringPlannerAgent()

    assert agent.model_name == "mock"

    result = await agent.generate(_make_context())

    assert isinstance(result, EngineeringPlanResult)
    assert len(result.tasks) >= 1


@pytest.mark.asyncio
async def test_agent_returns_a_valid_plan_from_injected_client():
    fake_client = _FakeLLMClient(result=_VALID_PLAN_PAYLOAD)
    agent = EngineeringPlannerAgent(llm_client=fake_client)

    assert agent.model_name == "fake-model"

    result = await agent.generate(_make_context())

    assert result.summary == "Fix the buffer overflow."
    assert len(result.tasks) == 2
    assert result.tasks[1].dependencies == ["T1"]


@pytest.mark.asyncio
async def test_agent_passes_repository_issue_and_analysis_into_the_prompt():
    fake_client = _FakeLLMClient(result=_VALID_PLAN_PAYLOAD)
    agent = EngineeringPlannerAgent(llm_client=fake_client)

    await agent.generate(_make_context())

    assert "octo/repo" in fake_client.received_user_prompt
    assert "App crashes on save" in fake_client.received_user_prompt
    assert "Buffer overflow." in fake_client.received_user_prompt
    assert "Engineering Planner agent" in fake_client.received_system_prompt
    assert "Do not add tasks to" in fake_client.received_system_prompt
    assert "pull requests" in fake_client.received_system_prompt


@pytest.mark.asyncio
async def test_agent_rejects_a_plan_with_a_dependency_cycle():
    bad_payload = {
        **_VALID_PLAN_PAYLOAD,
        "tasks": [
            {**_VALID_PLAN_PAYLOAD["tasks"][0], "id": "T1", "dependencies": ["T2"]},
            {**_VALID_PLAN_PAYLOAD["tasks"][1], "id": "T2", "dependencies": ["T1"]},
        ],
    }

    fake_client = _FakeLLMClient(result=bad_payload)
    agent = EngineeringPlannerAgent(llm_client=fake_client)

    with pytest.raises(EngineeringPlanValidationError, match="Circular"):
        await agent.generate(_make_context())


@pytest.mark.asyncio
async def test_agent_rejects_a_plan_with_duplicate_task_ids():
    bad_payload = {
        **_VALID_PLAN_PAYLOAD,
        "tasks": [
            {**_VALID_PLAN_PAYLOAD["tasks"][0], "id": "T1"},
            {**_VALID_PLAN_PAYLOAD["tasks"][1], "id": "T1", "dependencies": []},
        ],
    }

    fake_client = _FakeLLMClient(result=bad_payload)
    agent = EngineeringPlannerAgent(llm_client=fake_client)

    with pytest.raises(EngineeringPlanValidationError, match="Duplicate"):
        await agent.generate(_make_context())


@pytest.mark.asyncio
async def test_agent_wraps_unexpected_errors_as_llm_generation_error():
    fake_client = _FakeLLMClient(error=RuntimeError("provider is down"))
    agent = EngineeringPlannerAgent(llm_client=fake_client)

    with pytest.raises(LLMGenerationError, match="AI provider unavailable"):
        await agent.generate(_make_context())


@pytest.mark.asyncio
async def test_agent_does_not_double_wrap_llm_generation_error():
    fake_client = _FakeLLMClient(error=LLMGenerationError("rate limited"))
    agent = EngineeringPlannerAgent(llm_client=fake_client)

    with pytest.raises(LLMGenerationError, match="rate limited"):
        await agent.generate(_make_context())

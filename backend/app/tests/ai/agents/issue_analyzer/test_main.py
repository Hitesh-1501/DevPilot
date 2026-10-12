import pytest

from ai.agents.issue_analyzer.main import IssueAnalyzerAgent
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult, IssueSeverity
from ai.context.issue_context import IssueComment, build_issue_analysis_context
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.mock_client import MockLLMClient


def _make_context(**overrides):
    defaults = dict(
        repository_owner="Hitesh-1501",
        repository_name="DevPilot",
        repository_full_name="Hitesh-1501/DevPilot",
        repository_description="AI engineering execution platform",
        repository_language="TypeScript",
        repository_default_branch="main",
        issue_number=42,
        issue_title="App crashes when saving large files",
        issue_body="Steps to reproduce:\n1. Open a large file\n2. Save",
        issue_state="open",
        issue_labels=["bug", "priority:high"],
        issue_author_login="octocat",
        comments=[IssueComment(author_login="hubot", body="Repros on v2.1")],
    )
    defaults.update(overrides)
    return build_issue_analysis_context(**defaults)


class _FakeLLMClient(LLMClient):
    """A controllable fake used to test the agent's own logic,
    independent of MockLLMClient's specific canned payload."""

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


@pytest.mark.asyncio
async def test_agent_defaults_to_mock_client():
    agent = IssueAnalyzerAgent()

    assert agent.model_name == "mock"

    result = await agent.analyze(_make_context())

    assert isinstance(result, IssueAnalysisResult)
    assert result.severity == IssueSeverity.MEDIUM


@pytest.mark.asyncio
async def test_agent_uses_injected_client_and_reports_its_model_name():
    fake_client = _FakeLLMClient(
        result={
            "problem_summary": "Large files overflow a fixed buffer.",
            "possible_cause": "Buffer size is hardcoded to 10MB.",
            "severity": "high",
            "affected_areas": ["file-save", "storage"],
            "recommendations": ["Stream writes instead of buffering."],
            "confidence": 0.7,
        }
    )

    agent = IssueAnalyzerAgent(llm_client=fake_client)

    assert agent.model_name == "fake-model"

    result = await agent.analyze(_make_context())

    assert result.problem_summary == "Large files overflow a fixed buffer."
    assert result.severity == IssueSeverity.HIGH
    assert result.affected_areas == ["file-save", "storage"]
    assert result.confidence == 0.7


@pytest.mark.asyncio
async def test_agent_passes_issue_and_repository_details_into_the_prompt():
    fake_client = _FakeLLMClient(
        result={
            "problem_summary": "x",
            "possible_cause": "y",
            "severity": "low",
            "affected_areas": [],
            "recommendations": [],
        }
    )

    agent = IssueAnalyzerAgent(llm_client=fake_client)

    await agent.analyze(_make_context())

    assert "Hitesh-1501/DevPilot" in fake_client.received_user_prompt
    assert "App crashes when saving large files" in (
        fake_client.received_user_prompt
    )
    assert "hubot" in fake_client.received_user_prompt
    assert "Issue Analyzer agent" in fake_client.received_system_prompt


@pytest.mark.asyncio
async def test_agent_wraps_unexpected_errors_as_llm_generation_error():
    fake_client = _FakeLLMClient(error=RuntimeError("provider is down"))
    agent = IssueAnalyzerAgent(llm_client=fake_client)

    with pytest.raises(LLMGenerationError, match="AI provider unavailable"):
        await agent.analyze(_make_context())


@pytest.mark.asyncio
async def test_agent_does_not_double_wrap_llm_generation_error():
    fake_client = _FakeLLMClient(
        error=LLMGenerationError("rate limited")
    )
    agent = IssueAnalyzerAgent(llm_client=fake_client)

    with pytest.raises(LLMGenerationError, match="rate limited"):
        await agent.analyze(_make_context())


@pytest.mark.asyncio
async def test_agent_handles_issue_with_no_comments_or_body():
    fake_client = _FakeLLMClient(
        result={
            "problem_summary": "x",
            "possible_cause": "y",
            "severity": "low",
            "affected_areas": [],
            "recommendations": [],
        }
    )

    agent = IssueAnalyzerAgent(llm_client=fake_client)

    context = _make_context(issue_body=None, comments=[])

    result = await agent.analyze(context)

    assert isinstance(result, IssueAnalysisResult)
    assert "no description provided" in fake_client.received_user_prompt


def test_mock_llm_client_raises_for_unknown_schema():
    from pydantic import BaseModel

    class SomeOtherSchema(BaseModel):
        foo: str

    import asyncio

    client = MockLLMClient()

    with pytest.raises(NotImplementedError):
        asyncio.run(
            client.generate_structured(
                system_prompt="",
                user_prompt="",
                response_model=SomeOtherSchema,
            )
        )

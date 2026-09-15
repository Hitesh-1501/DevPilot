import pytest

from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.llm.mock_client import MockLLMClient


@pytest.mark.asyncio
async def test_mock_client_reports_its_own_model_name():
    client = MockLLMClient()
    assert client.model_name == "mock"


@pytest.mark.asyncio
async def test_mock_client_returns_a_valid_issue_analysis_result():
    client = MockLLMClient()

    result = await client.generate_structured(
        system_prompt="system",
        user_prompt="user",
        response_model=IssueAnalysisResult,
    )

    assert isinstance(result, IssueAnalysisResult)
    assert result.problem_summary
    assert result.possible_cause
    assert 0.0 <= result.confidence <= 1.0


@pytest.mark.asyncio
async def test_mock_client_rejects_unrecognized_schemas():
    from pydantic import BaseModel

    class UnrelatedSchema(BaseModel):
        x: int

    client = MockLLMClient()

    with pytest.raises(NotImplementedError):
        await client.generate_structured(
            system_prompt="system",
            user_prompt="user",
            response_model=UnrelatedSchema,
        )

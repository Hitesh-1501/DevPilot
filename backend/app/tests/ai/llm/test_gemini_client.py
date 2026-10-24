from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from google.genai import errors as genai_errors

from ai.agents.issue_analyzer.schemas import IssueAnalysisResult, IssueSeverity
from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.llm.base import LLMGenerationError
from ai.llm.gemini_client import GeminiClient, _gemini_schema, _provider_error


def _valid_result() -> IssueAnalysisResult:
    return IssueAnalysisResult(
        problem_summary="Summary",
        possible_cause="Cause",
        severity=IssueSeverity.HIGH,
        affected_areas=["auth"],
        recommendations=["Do X"],
        confidence=0.8,
    )


def test_requires_an_api_key():
    with pytest.raises(ValueError, match="API key is required"):
        GeminiClient(api_key="")


def test_model_name_reflects_configured_model():
    with patch("ai.llm.gemini_client.genai.Client") as client_class:
        client = GeminiClient(api_key="fake-key", model="gemini-2.5-pro")
        assert client.model_name == "gemini-2.5-pro"
        assert client_class.call_args.kwargs["http_options"].timeout == 45_000


def test_defaults_to_the_cheap_flash_model():
    with patch("ai.llm.gemini_client.genai.Client"):
        client = GeminiClient(api_key="fake-key")
        assert client.model_name == "gemini-3.6-flash"


def test_engineering_plan_schema_converts_single_literal_const_to_enum():
    schema = _gemini_schema(EngineeringPlanResult.model_json_schema())

    serialized = str(schema)
    assert "additionalProperties" not in serialized
    assert "'const'" not in serialized
    assert schema["$defs"]["RequiredFile"]["properties"]["provenance"][
        "enum"
    ] == ["ai_suggestion"]


@pytest.mark.parametrize("status,provider_status,message,code,retryable", [
    (404, "NOT_FOUND", "model not found", "AI_PROVIDER_MODEL_UNAVAILABLE", False),
    (402, "PAYMENT_REQUIRED", "billing account disabled", "AI_PROVIDER_BILLING_REQUIRED", False),
    (401, "UNAUTHENTICATED", "bad key", "AI_PROVIDER_AUTH_FAILED", False),
    (429, "RESOURCE_EXHAUSTED", "quota exceeded", "AI_PROVIDER_QUOTA_EXHAUSTED", False),
    (503, "UNAVAILABLE", "service unavailable", "AI_PROVIDER_BUSY", True),
    (400, "INVALID_ARGUMENT", "invalid payload", "AI_PROVIDER_INVALID_REQUEST", False),
])
def test_provider_error_classification_is_safe_and_actionable(status, provider_status, message, code, retryable):
    error = genai_errors.ClientError(
        code=status,
        response_json={"error": {"message": message, "status": provider_status}},
    )

    classified = _provider_error(error)

    assert classified.code == code
    assert classified.retryable is retryable
    assert classified.http_status == status
    assert message not in str(classified)


@pytest.mark.asyncio
async def test_generate_structured_returns_the_parsed_result():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            return_value=SimpleNamespace(parsed=_valid_result())
        )

        client = GeminiClient(api_key="fake-key")

        result = await client.generate_structured(
            system_prompt="system",
            user_prompt="user",
            response_model=IssueAnalysisResult,
        )

        assert result.problem_summary == "Summary"
        assert result.severity == IssueSeverity.HIGH

        mock_sdk_client.aio.models.generate_content.assert_awaited_once()
        _, kwargs = mock_sdk_client.aio.models.generate_content.call_args
        assert kwargs["model"] == "gemini-3.6-flash"
        assert kwargs["contents"] == "user"
        assert kwargs["config"].system_instruction == "system"
        assert kwargs["config"].response_schema["title"] == "IssueAnalysisResult"
        assert "additionalProperties" not in str(kwargs["config"].response_schema)


@pytest.mark.asyncio
async def test_generate_structured_raises_when_parsed_is_none():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            return_value=SimpleNamespace(
                parsed=None,
                candidates=[SimpleNamespace(finish_reason="SAFETY")],
            )
        )

        client = GeminiClient(api_key="fake-key")

        with pytest.raises(LLMGenerationError, match="SAFETY"):
            await client.generate_structured(
                system_prompt="system",
                user_prompt="user",
                response_model=IssueAnalysisResult,
            )


@pytest.mark.asyncio
async def test_generate_structured_wraps_api_errors():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value

        api_error = genai_errors.ClientError(
            code=429,
            response_json={
                "error": {"message": "rate limited", "status": "RESOURCE_EXHAUSTED"}
            },
        )

        mock_sdk_client.aio.models.generate_content = AsyncMock(
            side_effect=api_error
        )

        client = GeminiClient(api_key="fake-key")

        with pytest.raises(LLMGenerationError, match="Gemini quota is exhausted") as caught:
            await client.generate_structured(
                system_prompt="system",
                user_prompt="user",
                response_model=IssueAnalysisResult,
            )
        assert caught.value.code == "AI_PROVIDER_QUOTA_EXHAUSTED"
        assert caught.value.retryable is False
        assert "rate limited" not in str(caught.value)


@pytest.mark.asyncio
async def test_retired_model_is_non_retryable_and_does_not_use_schema_fallback():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            side_effect=genai_errors.ClientError(
                code=404,
                response_json={"error": {"message": "model not found", "status": "NOT_FOUND"}},
            )
        )

        with pytest.raises(LLMGenerationError) as caught:
            await GeminiClient(api_key="fake-key").generate_structured(
                system_prompt="system", user_prompt="user", response_model=IssueAnalysisResult
            )

        assert caught.value.code == "AI_PROVIDER_MODEL_UNAVAILABLE"
        assert caught.value.retryable is False
        assert caught.value.http_status == 404
        assert mock_sdk_client.aio.models.generate_content.await_count == 1


@pytest.mark.asyncio
async def test_transient_provider_failure_retries_once():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(side_effect=[
            genai_errors.ClientError(
                code=503,
                response_json={"error": {"message": "temporarily unavailable", "status": "UNAVAILABLE"}},
            ),
            SimpleNamespace(parsed=_valid_result()),
        ])

        result = await GeminiClient(api_key="fake-key").generate_structured(
            system_prompt="system", user_prompt="user", response_model=IssueAnalysisResult
        )

        assert result.problem_summary == "Summary"
        assert mock_sdk_client.aio.models.generate_content.await_count == 2


@pytest.mark.asyncio
async def test_non_schema_bad_request_is_not_retried():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            side_effect=genai_errors.ClientError(
                code=400,
                response_json={"error": {"message": "invalid payload", "status": "INVALID_ARGUMENT"}},
            )
        )

        with pytest.raises(LLMGenerationError) as caught:
            await GeminiClient(api_key="fake-key").generate_structured(
                system_prompt="system", user_prompt="user", response_model=IssueAnalysisResult
            )

        assert caught.value.code == "AI_PROVIDER_INVALID_REQUEST"
        assert caught.value.retryable is False
        assert mock_sdk_client.aio.models.generate_content.await_count == 1


@pytest.mark.asyncio
async def test_schema_rejection_retries_json_mode_and_revalidates():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        schema_error = genai_errors.ClientError(
            code=400,
            response_json={"error": {"message": "invalid schema", "status": "INVALID_ARGUMENT"}},
        )
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            side_effect=[
                schema_error,
                SimpleNamespace(
                    parsed=None,
                    text=(
                        '{"problem_summary":"Summary","possible_cause":"Cause",'
                        '"severity":"low","affected_areas":[],"recommendations":[],'
                        '"confidence":0.4}'
                    ),
                ),
            ]
        )

        result = await GeminiClient(api_key="fake-key").generate_structured(
            system_prompt="system", user_prompt="user", response_model=IssueAnalysisResult
        )

        assert result.problem_summary == "Summary"
        assert result.severity == IssueSeverity.LOW
        assert mock_sdk_client.aio.models.generate_content.await_count == 2
        fallback_config = mock_sdk_client.aio.models.generate_content.await_args_list[1].kwargs["config"]
        assert fallback_config.response_schema is None
        fallback_contents = mock_sdk_client.aio.models.generate_content.await_args_list[1].kwargs["contents"]
        assert "validates against this schema" in fallback_contents
        assert "IssueAnalysisResult" in fallback_contents


@pytest.mark.asyncio
async def test_generate_structured_wraps_unexpected_errors():
    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            side_effect=RuntimeError("network exploded")
        )

        client = GeminiClient(api_key="fake-key")

        with pytest.raises(LLMGenerationError, match="Gemini request failed"):
            await client.generate_structured(
                system_prompt="system",
                user_prompt="user",
                response_model=IssueAnalysisResult,
            )


@pytest.mark.asyncio
async def test_generate_structured_revalidates_if_parsed_is_not_the_model():
    """Defensive path: don't trust the SDK's typing blindly."""

    with patch("ai.llm.gemini_client.genai.Client") as mock_client_cls:
        mock_sdk_client = mock_client_cls.return_value
        mock_sdk_client.aio.models.generate_content = AsyncMock(
            return_value=SimpleNamespace(
                parsed={
                    "problem_summary": "Summary",
                    "possible_cause": "Cause",
                    "severity": "low",
                    "affected_areas": [],
                    "recommendations": [],
                    "confidence": 0.1,
                }
            )
        )

        client = GeminiClient(api_key="fake-key")

        result = await client.generate_structured(
            system_prompt="system",
            user_prompt="user",
            response_model=IssueAnalysisResult,
        )

        assert isinstance(result, IssueAnalysisResult)
        assert result.severity == IssueSeverity.LOW

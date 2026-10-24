import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from ai.agents.coding_agent.schemas import CodeChangeResult
from ai.llm.base import LLMGenerationError
from ai.llm.gemini_client import _provider_error
from ai.llm.structured import generate_validated


@pytest.mark.asyncio
async def test_malformed_output_has_safe_code_without_response_body():
    class Invalid:
        async def generate_structured(self, **kwargs):
            return {"private_response": "do-not-store-provider-body"}
    with pytest.raises(LLMGenerationError) as caught:
        await generate_validated(Invalid(), system_prompt="system", user_prompt="private prompt", response_model=CodeChangeResult)
    assert caught.value.code == "AI_OUTPUT_INVALID"
    assert "do-not-store" not in str(caught.value) and "private prompt" not in str(caught.value)


@pytest.mark.asyncio
async def test_timeout_is_bounded_and_coded():
    class Slow:
        async def generate_structured(self, **kwargs):
            await asyncio.Event().wait()
    with patch("ai.llm.structured.GENERATION_TIMEOUT_SECONDS", 0.01):
        with pytest.raises(LLMGenerationError) as caught:
            await generate_validated(Slow(), system_prompt="s", user_prompt="p", response_model=CodeChangeResult)
    assert caught.value.code == "AI_TIMEOUT"


@pytest.mark.parametrize("status, code, retryable", [(402, "AI_PROVIDER_BILLING_REQUIRED", False), (429, "AI_PROVIDER_RATE_LIMITED", True), (503, "AI_PROVIDER_BUSY", True), (401, "AI_PROVIDER_AUTH_FAILED", False)])
def test_provider_diagnostics_never_include_raw_provider_errors(status, code, retryable):
    error = _provider_error(SimpleNamespace(code=status, message="secret body or credentials"))
    assert error.code == code and error.retryable is retryable
    assert error.http_status == status
    assert "secret" not in str(error)

from __future__ import annotations

import logging

from ai.llm.base import LLMClient
from ai.llm.gemini_client import GeminiClient
from ai.llm.mock_client import MockLLMClient
from app.core.config import settings

logger = logging.getLogger(__name__)


def get_llm_client() -> LLMClient:
    """Return the LLMClient DevPilot should use right now.

    This is the one place that decides *policy* — which real provider
    is active, and what to do when it isn't configured — so that
    decision lives in `backend/`, not in the provider-agnostic `ai/`
    package. Gemini is DevPilot's only real provider (see the
    GeminiClient docstring for why); if ``GEMINI_API_KEY`` isn't set,
    this falls back to the mock client rather than failing outright,
    so the app — and its test suite — keeps working without a live key.
    """

    if settings.GEMINI_API_KEY:
        return GeminiClient(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
        )

    logger.warning(
        "GEMINI_API_KEY is not set — falling back to MockLLMClient. "
        "Set GEMINI_API_KEY in the environment to enable real AI "
        "issue analysis."
    )

    return MockLLMClient()

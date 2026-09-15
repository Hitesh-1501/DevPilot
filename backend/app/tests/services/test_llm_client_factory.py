from unittest.mock import patch

from ai.llm.gemini_client import GeminiClient
from ai.llm.mock_client import MockLLMClient
from app.services.llm_client_factory import get_llm_client


def test_falls_back_to_mock_when_no_api_key_configured():
    with patch("app.services.llm_client_factory.settings") as mock_settings:
        mock_settings.GEMINI_API_KEY = None

        client = get_llm_client()

        assert isinstance(client, MockLLMClient)


def test_uses_gemini_when_api_key_is_configured():
    with (
        patch("app.services.llm_client_factory.settings") as mock_settings,
        patch("ai.llm.gemini_client.genai.Client"),
    ):
        mock_settings.GEMINI_API_KEY = "real-looking-key"
        mock_settings.GEMINI_MODEL = "gemini-2.5-pro"

        client = get_llm_client()

        assert isinstance(client, GeminiClient)
        assert client.model_name == "gemini-2.5-pro"

from __future__ import annotations

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from ai.llm.base import LLMClient, LLMGenerationError, ResponseModel

# A cheap, fast model is the right default for structured triage output
# — this isn't creative writing, and DevPilot is deliberately running
# on Gemini alone for cost reasons, so the default here should be the
# affordable option, not the priciest available model.
DEFAULT_GEMINI_MODEL = "gemini-3.6-flash"
GEMINI_HTTP_TIMEOUT_MS = 45_000


class GeminiClient(LLMClient):
    """Google Gemini implementation of the LLM abstraction layer.

    This is DevPilot's only real model provider today — OpenAI/Claude/
    local models stay as documented-but-unimplemented options in the
    architecture until there's a reason (and budget) to wire them up.
    Nothing above this class knows that: the agent and the backend
    service layer depend on ``LLMClient`` only, so adding a second real
    provider later is a new class implementing this same interface,
    not a change to how analysis works.
    """

    def __init__(
        self,
        *,
        api_key: str,
        model: str = DEFAULT_GEMINI_MODEL,
    ) -> None:
        if not api_key:
            raise ValueError("Gemini API key is required.")

        self._model = model
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=GEMINI_HTTP_TIMEOUT_MS),
        )

    @property
    def model_name(self) -> str:
        return self._model

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[ResponseModel],
    ) -> ResponseModel:
        try:
            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    # google-genai 1.20 rejects JSON Schema's
                    # additionalProperties keyword emitted by strict Pydantic
                    # models. Send the compatible schema and still revalidate
                    # every returned value with the original model below.
                    response_schema=_gemini_schema(response_model.model_json_schema()),
                    # Low temperature: this is structured triage
                    # output that should be consistent given the same
                    # issue, not creative writing.
                    temperature=0.2,
                ),
            )
        except genai_errors.APIError as error:
            raise LLMGenerationError(
                "Gemini API error. Check provider availability and retry."
            ) from error
        except Exception as error:
            raise LLMGenerationError(
                "Gemini request failed. Please retry."
            ) from error

        parsed = response.parsed

        if parsed is None:
            raise LLMGenerationError(
                f"Gemini did not return output matching "
                f"{response_model.__name__} "
                f"(finish_reason={_finish_reason(response)})."
            )

        if isinstance(parsed, response_model):
            return parsed

        # Defensive: the SDK's contract is that `parsed` is already an
        # instance of the schema passed as response_schema, but that's
        # an assumption about a third-party library, not a guarantee —
        # validate rather than trust it blindly.
        return response_model.model_validate(parsed)


def _finish_reason(response: types.GenerateContentResponse) -> str:
    candidates = getattr(response, "candidates", None) or []

    if not candidates:
        return "unknown"

    return str(getattr(candidates[0], "finish_reason", "unknown"))


def _gemini_schema(value):
    if isinstance(value, dict):
        return {
            key: _gemini_schema(item)
            for key, item in value.items()
            if key != "additionalProperties"
        }
    if isinstance(value, list):
        return [_gemini_schema(item) for item in value]
    return value

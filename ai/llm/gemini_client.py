from __future__ import annotations

import json
import httpx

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
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            # google-genai 1.20 rejects JSON Schema's additionalProperties
            # keyword emitted by strict Pydantic models. Send the compatible
            # schema and still revalidate every returned value below.
            response_schema=_gemini_schema(response_model.model_json_schema()),
            temperature=0.2,
        )
        try:
            response = await self._client.aio.models.generate_content(
                model=self._model, contents=user_prompt, config=config
            )
        except genai_errors.APIError as error:
            if getattr(error, "code", None) != 400:
                raise _provider_error(error) from error
            # Gemini 1.20 can reject valid but deeply nested response schemas
            # before generation. Retry that provider-specific limitation in
            # JSON mode, then enforce the complete Pydantic contract locally.
            # Other provider failures remain single-attempt and fail closed.
            try:
                response = await self._client.aio.models.generate_content(
                    model=self._model,
                    contents=(
                        f"{user_prompt}\n\n"
                        "Return only one JSON object that validates against this schema:\n"
                        + json.dumps(
                            _gemini_schema(response_model.model_json_schema()),
                            separators=(",", ":"),
                        )
                    ),
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                )
            except genai_errors.APIError as fallback_error:
                raise _provider_error(fallback_error) from fallback_error
            except Exception as fallback_error:
                raise _request_error(fallback_error) from fallback_error
        except Exception as error:
            raise _request_error(error) from error

        parsed = getattr(response, "parsed", None)
        if parsed is None:
            raw_text = getattr(response, "text", None)
            if isinstance(raw_text, str):
                try:
                    parsed = json.loads(raw_text)
                except json.JSONDecodeError:
                    parsed = None

        if parsed is None:
            raise LLMGenerationError(
                f"Gemini did not return output matching "
                f"{response_model.__name__} "
                f"(finish_reason={_finish_reason(response)}).", code="AI_OUTPUT_INVALID"
            )

        if isinstance(parsed, response_model):
            return parsed

        # Defensive: the SDK's contract is that `parsed` is already an
        # instance of the schema passed as response_schema, but that's
        # an assumption about a third-party library, not a guarantee —
        # validate rather than trust it blindly.
        return response_model.model_validate(parsed)


def _request_error(error) -> LLMGenerationError:
    code = "AI_TIMEOUT" if isinstance(error, (TimeoutError, httpx.TimeoutException)) else "AI_PROVIDER_FAILED"
    return LLMGenerationError("Gemini request failed. Please retry.", code=code)


def _provider_error(error) -> LLMGenerationError:
    status = getattr(error, "code", None)
    code = "AI_PROVIDER_RATE_LIMITED" if status == 429 else "AI_PROVIDER_AUTH_FAILED" if status in {401, 403} else "AI_PROVIDER_BUSY" if status in {500, 502, 503, 504} else "AI_PROVIDER_FAILED"
    return LLMGenerationError("Gemini provider request failed. Check provider availability and configuration.", code=code, retryable=status not in {401, 403}, http_status=status)


def _finish_reason(response: types.GenerateContentResponse) -> str:
    candidates = getattr(response, "candidates", None) or []

    if not candidates:
        return "unknown"

    return str(getattr(candidates[0], "finish_reason", "unknown"))


def _gemini_schema(value):
    if isinstance(value, dict):
        compatible = {
            key: _gemini_schema(item)
            for key, item in value.items()
            if key not in {"additionalProperties", "const"}
        }
        # Pydantic emits ``const`` for Literal fields with one value, but
        # Gemini's response-schema subset accepts ``enum`` instead. Preserve
        # the same constraint in the provider schema; the original Pydantic
        # model remains the final authority during response revalidation.
        if "const" in value:
            compatible["enum"] = [value["const"]]
        return compatible
    if isinstance(value, list):
        return [_gemini_schema(item) for item in value]
    return value

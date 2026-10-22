from __future__ import annotations

import json
import asyncio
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
MAX_TRANSIENT_ATTEMPTS = 2


class _SchemaRejected(Exception):
    """Internal signal for the one safe JSON-mode schema fallback."""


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
            response = await self._generate_content(
                contents=user_prompt, config=config, permit_schema_fallback=True
            )
        except _SchemaRejected:
            # Gemini 1.20 can reject valid but deeply nested response schemas
            # before generation. Retry that provider-specific limitation in
            # JSON mode, then enforce the complete Pydantic contract locally.
            # Other provider failures remain single-attempt and fail closed.
            response = await self._generate_content(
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
                permit_schema_fallback=False,
            )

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

    async def _generate_content(self, *, contents: str, config, permit_schema_fallback: bool):
        """Call Gemini with one retry for transient transport/service failures only."""

        for attempt in range(MAX_TRANSIENT_ATTEMPTS):
            try:
                return await self._client.aio.models.generate_content(
                    model=self._model, contents=contents, config=config
                )
            except genai_errors.APIError as error:
                if permit_schema_fallback and _is_schema_rejection(error):
                    raise _SchemaRejected() from error
                classified = _provider_error(error)
                if attempt + 1 < MAX_TRANSIENT_ATTEMPTS and classified.retryable and classified.code == "AI_PROVIDER_BUSY":
                    await asyncio.sleep(0)
                    continue
                raise classified from error
            except Exception as error:
                classified = _request_error(error)
                if attempt + 1 < MAX_TRANSIENT_ATTEMPTS and classified.retryable:
                    await asyncio.sleep(0)
                    continue
                raise classified from error


def _request_error(error) -> LLMGenerationError:
    if isinstance(error, (TimeoutError, httpx.TimeoutException)):
        return LLMGenerationError("Gemini request timed out. Retry the saved stage.", code="AI_TIMEOUT", retryable=True)
    if isinstance(error, httpx.TransportError):
        return LLMGenerationError("Gemini could not be reached. Check network access and retry.", code="AI_PROVIDER_UNREACHABLE", retryable=True)
    return LLMGenerationError("Gemini request failed before a provider response was received.", code="AI_PROVIDER_FAILED", retryable=False)


def _provider_error(error) -> LLMGenerationError:
    status = getattr(error, "code", None)
    provider_status, provider_message = _provider_detail(error)
    lowered = provider_message.lower()
    if status == 404:
        return LLMGenerationError("The configured Gemini model is unavailable. Select a supported model and restart the backend.", code="AI_PROVIDER_MODEL_UNAVAILABLE", retryable=False, http_status=status)
    if status == 402:
        return LLMGenerationError("Gemini billing is unavailable for this project. Review the provider billing account before retrying.", code="AI_PROVIDER_BILLING_REQUIRED", retryable=False, http_status=status)
    if status in {401, 403}:
        return LLMGenerationError("Gemini authentication was rejected. Check the configured API key and project access.", code="AI_PROVIDER_AUTH_FAILED", retryable=False, http_status=status)
    if status == 429 and ("quota" in lowered or provider_status == "RESOURCE_EXHAUSTED"):
        return LLMGenerationError("Gemini quota is exhausted. Review provider quota before retrying.", code="AI_PROVIDER_QUOTA_EXHAUSTED", retryable=False, http_status=status)
    if status == 429:
        return LLMGenerationError("Gemini rate-limited this request. Retry after the provider limit resets.", code="AI_PROVIDER_RATE_LIMITED", retryable=True, http_status=status)
    if status in {500, 502, 503, 504}:
        return LLMGenerationError("Gemini is temporarily unavailable. Retry the saved stage.", code="AI_PROVIDER_BUSY", retryable=True, http_status=status)
    if status == 400:
        return LLMGenerationError("Gemini rejected the structured request. Check the model and request contract.", code="AI_PROVIDER_INVALID_REQUEST", retryable=False, http_status=status)
    return LLMGenerationError("Gemini provider request failed.", code="AI_PROVIDER_FAILED", retryable=False, http_status=status)


def _provider_detail(error) -> tuple[str, str]:
    payload = getattr(error, "response_json", None) or getattr(error, "details", None)
    detail = payload.get("error", {}) if isinstance(payload, dict) else {}
    return (
        str(detail.get("status") or getattr(error, "status", "") or ""),
        str(detail.get("message") or getattr(error, "message", "") or ""),
    )


def _is_schema_rejection(error) -> bool:
    status, message = _provider_detail(error)
    return getattr(error, "code", None) == 400 and status == "INVALID_ARGUMENT" and "schema" in message.lower()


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

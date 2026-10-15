"""Bounded, provider-independent structured generation; never expose raw provider data."""
import asyncio

from pydantic import BaseModel, ValidationError

from ai.llm.base import LLMClient, LLMGenerationError, ResponseModel

GENERATION_TIMEOUT_SECONDS = 45


async def generate_validated(client: LLMClient, *, system_prompt: str, user_prompt: str,
                             response_model: type[ResponseModel]) -> ResponseModel:
    try:
        async with asyncio.timeout(GENERATION_TIMEOUT_SECONDS):
            result = await client.generate_structured(
                system_prompt=system_prompt, user_prompt=user_prompt, response_model=response_model)
        # Even model instances can have been constructed without validation.
        payload = result.model_dump(mode="json", warnings=False) if isinstance(result, BaseModel) else result
        return response_model.model_validate(payload)
    except TimeoutError as error:
        raise LLMGenerationError("AI generation timed out. Please retry.", code="AI_TIMEOUT") from error
    except ValidationError as error:
        raise LLMGenerationError("AI returned invalid structured output. Please retry.", code="AI_OUTPUT_INVALID") from error
    except LLMGenerationError:
        raise
    except Exception as error:
        raise LLMGenerationError("AI provider unavailable or request failed. Please retry.", code="AI_PROVIDER_FAILED") from error

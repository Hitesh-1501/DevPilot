from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class LLMGenerationError(Exception):
    """Raised when an LLM call fails or returns something unusable.

    Agents catch this at the boundary and decide how to record failure
    (e.g. an IssueAnalysis row with status="failed") — the abstraction
    layer itself never swallows errors silently.
    """

    def __init__(self, message: str, *, code: str = "AI_GENERATION_FAILED", retryable: bool = True, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.http_status = http_status


class LLMClient(ABC):
    """Provider-agnostic contract every AI agent depends on.

    Concrete implementations (Gemini, OpenAI, a mock for testing/local
    development, and eventually Claude or local models) all implement
    this same interface. Agents are written once against `LLMClient`
    and never import a provider SDK directly — swapping the model
    backing an agent, or adding failover between two, is a change to
    which client gets constructed, not to any agent's logic.
    """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifies which model actually produced a result.

        Recorded alongside every analysis (see ``IssueAnalysis.
        model_used``) so results stay attributable even as the
        backing model changes over time or between runs.
        """

        raise NotImplementedError

    @abstractmethod
    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[ResponseModel],
    ) -> ResponseModel:
        """Run a prompt and parse the result into ``response_model``.

        Implementations are responsible for getting the underlying
        model to emit something that validates against
        ``response_model`` (e.g. via native structured-output /
        function-calling support, or by prompting for JSON and parsing
        it) and for raising ``LLMGenerationError`` if they can't.
        """

        raise NotImplementedError

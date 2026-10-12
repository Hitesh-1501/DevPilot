from __future__ import annotations

from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.context.issue_context import IssueAnalysisContext
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.mock_client import MockLLMClient
from ai.llm.structured import generate_validated
from ai.prompts.issue_analysis import (
    ISSUE_ANALYSIS_SYSTEM_PROMPT,
    build_issue_analysis_prompt,
)


class IssueAnalyzerAgent:
    """Analyzes a single GitHub issue and returns a structured triage.

    This is Layer 4's "Issue Analyzer" from the AI architecture,
    narrowed to exactly what Day 17 asks for. It depends only on
    ``LLMClient`` (the abstraction layer) — never on a specific model
    provider's SDK — so it doesn't change when Day 18 swaps the mock
    for a real Gemini/OpenAI client, and it doesn't know or care that
    its caller is a FastAPI service backed by PostgreSQL.
    """

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        # Defaults to the mock so the whole pipeline is runnable today
        # without an API key. Day 18 passes a real LLMClient in here
        # instead — no other line in this class changes.
        self._llm_client = llm_client or MockLLMClient()

    @property
    def model_name(self) -> str:
        return self._llm_client.model_name

    async def analyze(
        self,
        context: IssueAnalysisContext,
    ) -> IssueAnalysisResult:
        """Run the full analyze pipeline: context → prompt → model.

        Raises ``LLMGenerationError`` (unchanged, not wrapped) if the
        underlying client can't produce a usable result — the service
        layer above decides what a failure means for persistence
        (e.g. recording an IssueAnalysis row with status="failed").
        """

        user_prompt = build_issue_analysis_prompt(context)

        try:
            return await generate_validated(self._llm_client,
                system_prompt=ISSUE_ANALYSIS_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_model=IssueAnalysisResult,
            )
        except LLMGenerationError:
            raise
        except Exception as error:
            # Never let a provider-specific exception leak past the
            # abstraction layer's own error type.
            raise LLMGenerationError(
                "Issue analysis failed. Please retry."
            ) from error

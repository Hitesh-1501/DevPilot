from __future__ import annotations

from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.engineering_planner.validation import validate_engineering_plan
from ai.context.engineering_plan_context import EngineeringPlanContext
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.mock_client import MockLLMClient
from ai.llm.structured import generate_validated
from ai.prompts.engineering_plan import (
    ENGINEERING_PLAN_SYSTEM_PROMPT,
    build_engineering_plan_prompt,
)


class EngineeringPlannerAgent:
    """Turns an issue analysis into a structured implementation plan.

    Mirrors ``IssueAnalyzerAgent`` from Day 17/18 exactly: depends only
    on ``LLMClient`` (never a provider SDK directly), so it doesn't
    change based on which model is actually configured. The one thing
    this agent does that ``IssueAnalyzerAgent`` doesn't is the
    "Validation" stage from the Day 19 flow diagram — Gemini's
    structured-output mode guarantees the *shape* of a plan, not that
    it makes sense as a graph of tasks, so every plan is checked with
    ``validate_engineering_plan`` before being returned. A plan that
    fails validation raises ``EngineeringPlanValidationError`` (not
    silently repaired) — the caller decides what a rejected plan means
    (Day 19's backend service records it as a failed run).
    """

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm_client = llm_client or MockLLMClient()

    @property
    def model_name(self) -> str:
        return self._llm_client.model_name

    async def generate(
        self,
        context: EngineeringPlanContext,
    ) -> EngineeringPlanResult:
        """Generate and validate an engineering plan.

        Raises ``LLMGenerationError`` if the model call itself fails,
        or ``EngineeringPlanValidationError`` if it succeeds but the
        resulting plan doesn't hold together (duplicate task ids,
        dependencies on unknown tasks, or a dependency cycle).
        """

        user_prompt = build_engineering_plan_prompt(context)

        try:
            result = await generate_validated(self._llm_client,
                system_prompt=ENGINEERING_PLAN_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_model=EngineeringPlanResult,
            )
        except LLMGenerationError:
            raise
        except Exception as error:
            # Never let a provider-specific exception leak past the
            # abstraction layer's own error type.
            raise LLMGenerationError(
                "Engineering plan generation failed. Please retry."
            ) from error

        validate_engineering_plan(result, require_review=True)

        return result

"""Provider-independent structured review of validated code proposals."""

import json
from typing import Any

from ai.agents.post_change_schemas import ReviewAgentOutput, ReviewResult
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.structured import generate_validated

SYSTEM_PROMPT = """You are DevPilot's Review Agent. Review only the supplied validated change evidence.
Return structured security, performance, and maintainability findings. Every finding path must exactly
match a supplied changed path. Do not claim tests, benchmarks, exploits, or runtime behavior were observed.
Use an empty findings list when evidence does not support a finding. The maintainability score is an AI
assessment from 1 (poor) to 10 (strong), not a measured quality guarantee."""


class ReviewAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    async def review(self, changes: list[dict[str, Any]], impact: dict[str, Any]) -> ReviewResult:
        evidence = []
        allowed_paths: set[str] = set()
        remaining = 40_000
        for change in changes:
            for file in change.get("files") or []:
                path = file.get("path")
                patch = file.get("patch")
                if not isinstance(path, str) or not isinstance(patch, str):
                    continue
                allowed_paths.add(path)
                excerpt = patch[: min(6_000, remaining)]
                remaining -= len(excerpt)
                evidence.append({"path": path, "action": file.get("action"), "patch": excerpt})
                if remaining <= 0:
                    break
            if remaining <= 0:
                break
        if not evidence:
            raise LLMGenerationError("Review requires a validated server-derived diff.")

        output = await generate_validated(
            self._llm,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=json.dumps({"changes": evidence, "impact": impact}, ensure_ascii=True),
            response_model=ReviewAgentOutput,
        )
        invalid = sorted({finding.path for finding in output.findings if finding.path not in allowed_paths})
        if invalid:
            raise LLMGenerationError("Review output referenced paths outside the validated patch.")
        return ReviewResult(
            **output.model_dump(mode="json"),
            analysis_mode="mock" if self._llm.model_name == "mock" else "ai",
            model_used=self._llm.model_name,
            limitations=[
                "The review is a model assessment of bounded diff evidence; it is not an executed security scan or benchmark."
            ],
        )

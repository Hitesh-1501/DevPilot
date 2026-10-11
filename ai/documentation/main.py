"""Documentation Agent for an editable, unpublished PR preview."""

import json
from typing import Any

from ai.agents.post_change_schemas import DocumentationAgentOutput, DocumentationResult
from ai.llm.base import LLMClient
from ai.llm.structured import generate_validated

SYSTEM_PROMPT = """You are DevPilot's Documentation Agent. Prepare an editable pull-request preview
from verified change, impact, testing, and review records. Do not claim a test ran when its status is
not_run. Do not claim that code was committed, pushed, merged, deployed, or that a pull request exists.
The description must include Summary, Implementation, Testing, and Risks sections."""


class DocumentationAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    async def generate(self, *, issue: dict[str, Any], changes: list[dict[str, Any]],
                       impact: dict[str, Any], testing: dict[str, Any],
                       review: dict[str, Any]) -> DocumentationResult:
        compact_changes = [
            {
                "task_id": change.get("task_id"),
                "summary": change.get("summary"),
                "files": [
                    {"path": item.get("path"), "action": item.get("action"), "explanation": item.get("explanation")}
                    for item in (change.get("files") or [])
                ],
                "risk_notes": change.get("risk_notes"),
            }
            for change in changes
        ]
        output = await generate_validated(
            self._llm,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=json.dumps({
                "issue": issue,
                "validated_changes": compact_changes,
                "impact": impact,
                "testing": testing,
                "review": review,
            }, ensure_ascii=True)[:40_000],
            response_model=DocumentationAgentOutput,
        )
        return DocumentationResult(
            **output.model_dump(mode="json"),
            model_used=self._llm.model_name,
            publication_status="preview_only",
        )

from __future__ import annotations

import difflib
from typing import Any

from ai.agents.coding_agent.schemas import CodeChangeResult, FileAction, FileModification
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.structured import generate_validated
from ai.prompts.coding_agent import CODING_AGENT_SYSTEM_PROMPT, build_coding_prompt
from ai.agents.coding_agent.acceptance import require_code_task, validate_acceptance


def generate_unified_diff(path: str, original_content: str | None, new_content: str | None) -> str:
    return "".join(
        line if line.endswith("\n") else f"{line}\n\\ No newline at end of file\n"
        for line in difflib.unified_diff(
            (original_content or "").splitlines(keepends=True),
            (new_content or "").splitlines(keepends=True),
            fromfile="/dev/null" if original_content is None else f"a/{path}",
            tofile="/dev/null" if new_content is None and original_content is not None else f"b/{path}",
        )
    )


class CodingAgent:
    """Generates one bounded proposal through the configured LLMClient."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    @property
    def model_name(self) -> str:
        return self._llm_client.model_name

    async def generate_code_change(self, context: dict[str, Any]) -> CodeChangeResult:
        task = context.get("task") or {}
        task_id = task.get("id")
        if not task_id:
            raise LLMGenerationError("Coding context is missing the executable task.")
        require_code_task(task)

        generated = await generate_validated(
            self._llm_client,
            system_prompt=CODING_AGENT_SYSTEM_PROMPT,
            user_prompt=build_coding_prompt(context),
            response_model=CodeChangeResult,
        )
        result = CodeChangeResult.model_validate(generated.model_dump(mode="json"))
        if result.task_id != task_id:
            raise LLMGenerationError("AI returned a result for a different task.", code="AI_TASK_MISMATCH")

        trusted = {
            item["path"]: item["content"]
            for item in context.get("files", [])
            if item.get("path") and isinstance(item.get("content"), str)
        }
        enriched: list[FileModification] = []
        for item in result.files:
            original = trusted.get(item.path)
            if item.action in (FileAction.MODIFY, FileAction.DELETE) and original is None:
                raise LLMGenerationError("AI referenced a file without a trusted original.", code="AI_BASELINE_MISMATCH")
            if item.action == FileAction.CREATE and original is not None:
                raise LLMGenerationError("AI attempted to create a file that already exists.", code="AI_BASELINE_MISMATCH")
            if item.original_content is not None and item.original_content != original:
                raise LLMGenerationError("AI returned original content that does not match repository evidence.", code="AI_BASELINE_MISMATCH")

            proposed = None if item.action == FileAction.DELETE else item.new_content
            patch = generate_unified_diff(item.path, original, proposed)
            if item.patch is not None and item.patch != patch:
                raise LLMGenerationError("AI returned a patch inconsistent with the proposed content.", code="AI_PATCH_MISMATCH")
            enriched.append(
                item.model_copy(update={"original_content": original, "patch": patch})
            )

        result = result.model_copy(update={"files": enriched})
        validate_acceptance(result, context)
        return result

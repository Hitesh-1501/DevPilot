from __future__ import annotations

import difflib
from typing import Any

from ai.agents.coding_agent.schemas import CodeChangeResult, FileAction, FileModification
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.mock_client import MockLLMClient
from ai.prompts.coding_agent import CODING_AGENT_SYSTEM_PROMPT, build_coding_prompt


def generate_unified_diff(
    path: str,
    original_content: str | None,
    new_content: str | None,
) -> str:
    """Generate a standard unified diff between original and new file content."""

    orig_lines = (original_content or "").splitlines(keepends=True)
    new_lines = (new_content or "").splitlines(keepends=True)

    diff = difflib.unified_diff(
        orig_lines,
        new_lines,
        fromfile=f"a/{path}",
        tofile=f"b/{path}",
    )
    return "".join(diff)


class CodingAgent:
    """Specialized AI Agent that generates code modifications for an ExecutableTask.

    Follows Layer 4 'Coding Agent' in the DevPilot AI architecture.
    Interacts with LLMs strictly through the provider-agnostic ``LLMClient`` protocol.
    """

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm_client = llm_client or MockLLMClient()

    @property
    def model_name(self) -> str:
        return self._llm_client.model_name

    async def generate_code_change(
        self,
        context: dict[str, Any],
    ) -> CodeChangeResult:
        """Run the coding pipeline: context slice -> prompt -> LLMClient -> structured result."""

        task = context.get("task", {})
        task_id = task.get("id", "unknown-task")

        user_prompt = build_coding_prompt(context)

        # Index known original file contents from context for diff generation
        known_files: dict[str, str] = {}
        for f in context.get("files", []):
            p = f.get("path")
            c = f.get("content") or f.get("excerpt") or ""
            if p:
                known_files[p] = c

        try:
            result = await self._llm_client.generate_structured(
                system_prompt=CODING_AGENT_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_model=CodeChangeResult,
            )
        except LLMGenerationError:
            raise
        except Exception as error:
            raise LLMGenerationError(f"Coding Agent failed to generate code change: {error}") from error

        # Ensure task_id consistency
        if not result.task_id or result.task_id == "task-1":
            result.task_id = task_id

        # Enhance file modifications with unified diffs if not already populated
        enriched_files: list[FileModification] = []
        for file_mod in result.files:
            original = file_mod.original_content or known_files.get(file_mod.path)
            new_c = file_mod.new_content

            patch = file_mod.patch
            if not patch and (original is not None or new_c is not None):
                if file_mod.action == FileAction.DELETE:
                    patch = generate_unified_diff(file_mod.path, original, "")
                else:
                    patch = generate_unified_diff(file_mod.path, original or "", new_c or "")

            enriched_files.append(
                FileModification(
                    path=file_mod.path,
                    action=file_mod.action,
                    explanation=file_mod.explanation,
                    new_content=new_c,
                    original_content=original,
                    patch=patch,
                )
            )

        result.files = enriched_files
        return result

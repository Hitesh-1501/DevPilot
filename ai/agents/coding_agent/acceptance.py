"""Bounded adequacy guards. Passing these is not proof of requirement fulfillment."""
from __future__ import annotations

import ast
import re
from pathlib import PurePosixPath

from ai.llm.base import LLMGenerationError

WORD = re.compile(r"\w+")


class CodingAcceptanceError(LLMGenerationError):
    def __init__(self, message: str, *, code: str, blocked: bool = False):
        super().__init__(message, code=code, retryable=not blocked)
        self.blocked = blocked


def inspection_only(task: dict) -> bool:
    title = str(task.get("title", "")).casefold()
    inspection = re.match(r"^(inspect|investigate|analyse|analyze|audit|review|research|explore|understand)\b", title)
    gathering = re.match(r"^(define|gather|collect|clarify|finalize|finalise|prepare)\b", title) and re.search(r"requirements?|specifications?|wireframes?|mockups?", title)
    # Producing a named documentation file is an implementation task; an
    # unspecified request to document requirements is a clarification handoff.
    if re.match(r"^document\b", title) and re.search(r"requirements?|specifications?", title):
        gathering = not re.search(r"\b(readme|changelog|markdown)\b|\.[a-z0-9]{1,8}\b", title)
    implementation = re.search(r"\b(implement|fix|add|create|modify|update|remove|refactor|write)\b", title)
    return bool((inspection or gathering) and not implementation)


def require_code_task(task: dict) -> None:
    if inspection_only(task):
        raise CodingAcceptanceError(
            "This task requests inspection or requirements gathering. Use the inspection findings workflow when repository evidence is available; otherwise revise and approve the plan with explicit requirements before coding.",
            code="NON_CODE_TASK_UNSUPPORTED", blocked=True,
        )
    description = str(task.get("description", "")).strip().casefold()
    if re.fullmatch(r"(?:please\s+)?(?:redesign|improve|modernize|modernise|update)\s+(?:the\s+)?(?:ui|user interface|design)(?:\s+(?:properly|completely|to look modern))?[.!]?", description):
        raise CodingAcceptanceError(
            "Specify the target UI and requested behavior with acceptance criteria before coding.",
            code="TASK_CLARIFICATION_REQUIRED", blocked=True,
        )


def _documentation_task(task: dict) -> bool:
    text = f"{task.get('title', '')} {task.get('description', '')}".casefold()
    return task.get("type", "other") in {"documentation", "other"} and bool(re.search(r"\b(document|markdown|readme|changelog|documentation|comments?|docstrings?)\b", text))


def _code_tokens(path: str, content: str | None):
    content = content or ""
    suffix = PurePosixPath(path).suffix.casefold()
    if suffix in {".kt", ".kts", ".java"}:
        # Package/import churn alone is not a behavioral implementation.
        content = re.sub(r"(?m)^\s*(?:package|import)\s+[^\n]*", "", content)
    if suffix == ".py":
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
                        node.body.pop(0)
            return ast.dump(tree, include_attributes=False)
        except SyntaxError:
            # The structural validator will reject invalid Python separately.
            return None
    if suffix not in {".kt", ".kts", ".java", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".c", ".cpp", ".h", ".css", ".scss", ".html", ".xml", ".sql", ".sh", ".rb"}:
        return None
    tokens = []
    i = 0
    while i < len(content):
        if content[i].isspace():
            i += 1
            continue
        if content.startswith("<!--", i):
            end = content.find("-->", i + 4)
            i = len(content) if end < 0 else end + 3
            continue
        if content.startswith("/*", i):
            depth = 1
            i += 2
            while i < len(content) and depth:
                if content.startswith("/*", i):
                    depth += 1
                    i += 2
                elif content.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            continue
        if content.startswith("//", i) or (suffix == ".sql" and content.startswith("--", i)) or (suffix in {".sh", ".rb"} and content[i] == "#"):
            end = content.find("\n", i)
            i = len(content) if end < 0 else end + 1
            continue
        if content[i] in "\"'`":
            start = i
            quote = content[i] * 3 if content.startswith(content[i] * 3, i) else content[i]
            i += len(quote)
            while i < len(content) and not content.startswith(quote, i):
                i += 2 if content[i] == "\\" and len(quote) == 1 else 1
            i = min(len(content), i + len(quote))
            tokens.append(content[start:i])
            continue
        word = WORD.match(content, i)
        token = word.group() if word else content[i]
        tokens.append(token)
        i += len(token)
    return tokens


def validate_acceptance(result, context: dict) -> None:
    task = context.get("task") or {}
    if result.outcome == "clarification_required":
        raise CodingAcceptanceError(
            "Clarification required: specify the requested behavior or target UI, acceptance checks, and sufficient repository context in a revised approved plan before coding.",
            code="TASK_CLARIFICATION_REQUIRED", blocked=True,
        )
    require_code_task(task)
    claims = [result.summary, result.risk_notes or "", *(file.explanation for file in result.files), *(item.explanation for item in result.requirement_evidence)]
    if any(re.search(r"\b(?:tests?|test suite|regressions?)\s+(?:have\s+|are\s+)?(?:passed|passing|succeeded)\b|\ball tests pass\b|\btested successfully\b", claim, re.IGNORECASE) for claim in claims):
        raise CodingAcceptanceError("A generated proposal cannot claim tests passed before an isolated test run.", code="PROPOSAL_UNSUPPORTED_TEST_CLAIM")
    approved = f"{task.get('title', '')}\n{task.get('description', '')}".casefold()
    paths = {file.path for file in result.files}
    evidence_paths = set()
    for evidence in result.requirement_evidence:
        if evidence.requirement.casefold() not in approved or not set(evidence.paths) <= paths:
            raise CodingAcceptanceError("Proposal evidence must cite the approved task and only changed files.", code="PROPOSAL_EVIDENCE_INVALID")
        evidence_paths.update(evidence.paths)
    if evidence_paths != paths:
        raise CodingAcceptanceError("The proposal must explain how each changed file addresses a quoted approved task requirement.", code="PROPOSAL_EVIDENCE_MISSING")
    # Preserve whitespace inside strings and Python block structure. The token/AST
    # comparison below rejects formatting and comment-only functional edits.
    changed = [file for file in result.files if (file.original_content or "") != (file.new_content or "")]
    if not changed or (_documentation_task(task) and all("".join((file.original_content or "").split()) == "".join((file.new_content or "").split()) for file in changed)):
        raise CodingAcceptanceError("Whitespace-only changes do not fulfill this task.", code="PROPOSAL_NON_IMPLEMENTATION")
    if not _documentation_task(task):
        for file in changed:
            original_tokens = _code_tokens(file.path, file.original_content)
            proposed_tokens = _code_tokens(file.path, file.new_content)
            if original_tokens is not None and proposed_tokens is not None and original_tokens == proposed_tokens:
                raise CodingAcceptanceError(
                    "A functional proposal requires a substantive change in each source file. This file changes only comments or formatting; remove filler edits or revise the approved documentation scope.",
                    code="PROPOSAL_NON_IMPLEMENTATION",
                )
    if not _documentation_task(task) and not any(
        (old := _code_tokens(file.path, file.original_content)) is not None
        and (new := _code_tokens(file.path, file.new_content)) is not None and old != new
        for file in changed
    ):
        raise CodingAcceptanceError(
            "A functional task requires a substantive source change. Comments, documentation, or formatting alone are insufficient; clarify the requirements or produce an implementation proposal.",
            code="PROPOSAL_NON_IMPLEMENTATION",
        )

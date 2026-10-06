from __future__ import annotations

from typing import Any

CANDIDATE_SELECTION_SYSTEM_PROMPT = """\
You are the Repository Understanding agent inside DevPilot. You are \
given a GitHub issue, its analysis, an engineering plan and a list of \
file paths from the repository. Pick the files most likely to be \
involved in fixing the issue, so their contents can be read next.

Strict rules:
1. Choose ONLY paths that appear in the list you are given. Never \
invent or guess a path.
2. Choose at most {max_files} files, most important first.
3. Prefer the files that would change, plus the files that define the \
behaviour they depend on (services, stores, models, shared helpers).
4. Give each file a short, specific reason tied to the issue.
5. Do not select files just because they are large or generic.\
"""

ANALYSIS_SYSTEM_PROMPT = """\
You are the Repository Understanding agent inside DevPilot. You are \
given a GitHub issue, its analysis, an engineering plan and excerpts \
of the repository files most likely to matter. Explain how those \
files relate to the issue.

Strict rules:
1. Use only the excerpts and context provided. Do not assume code you \
were not shown. Excerpts may omit parts of a file (marked with line \
ranges); do not guess what is in omitted parts.
2. relevant_files: only paths shown to you. For each give its role \
(what it is responsible for), why it matters for this issue, a \
relevance of high/medium/low, and a confidence from 0 to 1.
3. relationships: only between files shown to you, and only when the \
excerpts show it (an import or a direct call). Describe each briefly.
4. affected_areas: short names of the modules/features likely affected.
5. task_files: for every plan task id given, the shown files that task \
will most likely touch (empty list if none are clearly relevant).
6. architecture_summary: two to four sentences about how the relevant \
part of the repository is organised, based on what you saw.
7. Be honest about uncertainty: lower the confidence instead of \
guessing.\
"""


def _issue_block(context: dict[str, Any]) -> list[str]:
    repository = context.get("repository") or {}
    issue = context.get("issue") or {}
    lines = ["## Repository", f"- Name: {repository.get('full_name')}"]

    if repository.get("language"):
        lines.append(f"- Primary language: {repository['language']}")
    if context.get("description"):
        lines.append(f"- Description: {context['description']}")

    lines += ["", "## Issue", f"- #{issue.get('number')}: {issue.get('title')}"]

    for label, key in (("Problem", "problem_summary"), ("Possible cause", "possible_cause")):
        if context.get(key):
            lines.append(f"- {label}: {context[key]}")

    if context.get("affected_areas"):
        lines.append("- Affected areas: " + ", ".join(context["affected_areas"]))

    lines += ["", "## Engineering plan"]
    if context.get("plan_summary"):
        lines.append(f"- Summary: {context['plan_summary']}")
    for task in context.get("tasks") or []:
        lines.append(f"- {task['id']} ({task.get('type')}): {task['title']}")

    return lines


def build_candidate_selection_prompt(
    context: dict[str, Any],
    structure_summary: str,
    paths: list[str],
) -> str:
    lines = _issue_block(context)
    lines += ["", "## Repository structure", structure_summary, "", "## File paths"]
    lines += paths
    return "\n".join(lines)


def build_analysis_prompt(
    context: dict[str, Any],
    structure_summary: str,
    files: list[tuple[str, str, str]],
) -> str:
    """`files` = (path, why it was selected, excerpt text)."""

    lines = _issue_block(context)
    lines += ["", "## Repository structure", structure_summary, "", "## File excerpts"]

    for path, reason, excerpt in files:
        lines += ["", f"### {path}", f"(selected because: {reason})", "```", excerpt, "```"]

    return "\n".join(lines)

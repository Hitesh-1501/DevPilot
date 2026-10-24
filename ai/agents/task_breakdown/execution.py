"""Conservative dispatch derived from approved intent, never a plan rewrite."""
import re

from ai.agents.coding_agent.acceptance import inspection_only


def execution_method(task: dict) -> str:
    if not inspection_only(task):
        return "coding_agent"
    title = str(task.get("title", "")).casefold()
    if re.search(r"requirements?|specifications?|wireframes?|mockups?", title):
        return "clarification"
    if re.search(r"repository|codebase|code|layout|source|architecture|structure", title):
        return "repository_inspection"
    return "clarification"

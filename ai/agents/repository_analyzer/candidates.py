"""Path filtering and ranking: tree -> at most MAX_PATHS_TO_LLM candidates."""

import posixpath
from collections import defaultdict
from typing import Any

from ai.agents.repository_analyzer.limits import MAX_FILE_BYTES, MAX_PATHS_TO_LLM
from ai.tools.repository_source import TreeEntry
from ai.tools.tokens import tokenize, tokens_match

IGNORED_PARTS = {
    "node_modules", ".git", "dist", "build", "__pycache__", ".venv", "venv",
    ".idea", ".vscode", "coverage", ".next", "target", "vendor", "third_party",
    "out", "__snapshots__", ".mypy_cache", ".pytest_cache", ".gradle",
}
IGNORED_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
    "composer.lock", "gemfile.lock", "cargo.lock",
}
IGNORED_SUFFIXES = (".min.js", ".min.css", ".bundle.js", ".d.ts", ".snap", ".map")
IGNORED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".pdf", ".zip", ".woff",
    ".woff2", ".ttf", ".mp4", ".lock", ".pyc", ".jar", ".exe", ".bin",
}
CANDIDATE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".java", ".kt", ".go",
    ".rs", ".rb", ".php", ".cs", ".cpp", ".c", ".h", ".swift", ".dart", ".vue",
    ".svelte", ".sql", ".css", ".scss", ".html", ".yml", ".yaml", ".toml",
}
MAX_KEYWORDS = 60


def is_relevant_path(path: str) -> bool:
    """Not vendored, generated, binary or a lock file."""

    parts = path.split("/")
    name = parts[-1].lower()

    if IGNORED_PARTS.intersection(parts[:-1]) or name in IGNORED_FILES:
        return False

    if name.endswith(IGNORED_SUFFIXES):
        return False

    return posixpath.splitext(name)[1] not in IGNORED_EXTENSIONS


def is_candidate(entry: TreeEntry, max_bytes: int = MAX_FILE_BYTES) -> bool:
    """A readable source/config file small enough to download."""

    if not is_relevant_path(entry.path):
        return False

    if entry.size and entry.size > max_bytes:
        return False

    return posixpath.splitext(entry.path.lower())[1] in CANDIDATE_EXTENSIONS


def build_keywords(context: dict[str, Any]) -> dict[str, float]:
    """Weighted keywords from the issue, analysis and plan context slice."""

    weighted: dict[str, float] = {}

    def add(text: str | None, weight: float) -> None:
        for token in tokenize(text or ""):
            weighted[token] = max(weighted.get(token, 0.0), weight)

    add((context.get("issue") or {}).get("title"), 3.0)

    for area in context.get("affected_areas") or []:
        add(area, 3.0)

    add(context.get("problem_summary"), 1.5)
    add(context.get("possible_cause"), 1.5)
    add(context.get("plan_summary"), 1.0)
    add(context.get("approach"), 1.0)

    for task in context.get("tasks") or []:
        add(task.get("title"), 2.0)
        add(task.get("description"), 1.0)

    ranked = sorted(weighted.items(), key=lambda item: (-item[1], item[0]))
    return dict(ranked[:MAX_KEYWORDS])


def _score(path: str, keywords: dict[str, float], by_prefix: dict[str, list[str]]) -> float:
    parts = path.split("/")
    score = 0.0
    matched: set[str] = set()

    for index, part in enumerate(parts):
        is_file = index == len(parts) - 1
        stem = posixpath.splitext(part)[0] if is_file else part
        factor = 2.0 if is_file else 1.0

        for token in set(tokenize(stem)):
            candidates = [token] if token in keywords else []
            if len(token) >= 4:
                candidates += by_prefix.get(token[:4], [])

            for keyword in candidates:
                if keyword not in matched and tokens_match(keyword, token):
                    matched.add(keyword)
                    score += keywords[keyword] * factor

    return score


def rank_paths(
    entries: list[TreeEntry],
    keywords: dict[str, float],
    *,
    limit: int = MAX_PATHS_TO_LLM,
    max_bytes: int = MAX_FILE_BYTES,
) -> list[TreeEntry]:
    """Best `limit` candidate files for the LLM to choose from."""

    by_prefix: dict[str, list[str]] = defaultdict(list)
    for keyword in keywords:
        if len(keyword) >= 4:
            by_prefix[keyword[:4]].append(keyword)

    pool = [e for e in entries if is_candidate(e, max_bytes)]
    scored = [(_score(e.path, keywords, by_prefix), e) for e in pool]

    scored.sort(key=lambda item: (-item[0], item[1].path.count("/"), item[1].path))
    return [entry for _, entry in scored[:limit]]

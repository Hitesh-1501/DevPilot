"""Keyword tokenizing shared by candidate ranking and excerpt selection."""

import re

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "then",
    "have", "has", "are", "was", "were", "not", "but", "can", "should", "will",
    "after", "before", "issue", "bug", "fix", "add", "use", "using", "make",
    "need", "needs", "must", "all", "any", "new", "etc", "also", "task",
    "update", "implement", "ensure", "check", "file", "files", "code",
}

_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_WORDS = re.compile(r"[A-Za-z][A-Za-z0-9]*")


def tokenize(text: str, min_length: int = 3) -> list[str]:
    """Lower-case word tokens; splits camelCase and snake_case."""

    tokens: list[str] = []

    for word in _WORDS.findall(text or ""):
        for part in _CAMEL.sub(" ", word).split():
            part = part.lower()
            if len(part) >= min_length and part not in STOPWORDS:
                tokens.append(part)

    return tokens


def tokens_match(left: str, right: str) -> bool:
    """Exact match, or a shared prefix of 4+ chars (login ~ logins)."""

    if left == right:
        return True

    shorter, longer = sorted((left, right), key=len)
    return len(shorter) >= 4 and longer.startswith(shorter)

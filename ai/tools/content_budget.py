"""Bounded, relevance-aware file excerpts for LLM prompts.

A file larger than its character budget is NOT cut at `content[:N]`.
Instead we keep: a short header (imports), the symbols (functions /
classes / methods) that best match the issue keywords - windowed around
the best-matching lines if one is too big - then signatures of the
rest, and finally a list of what was left out.
"""

from collections import Counter
from dataclasses import dataclass, field

from ai.tools.code_parser import Symbol, extract_symbols
from ai.tools.tokens import tokenize, tokens_match

MAX_LINE_CHARS = 240
DEFAULT_WINDOW_LINES = 30
OUTLINE_RESERVE = 500


@dataclass
class Excerpt:
    text: str
    truncated: bool
    strategy: str  # full | keyword_blocks | structure
    total_lines: int
    shown_lines: int
    omitted_symbols: list[str] = field(default_factory=list)


def allocate_budgets(lengths: list[int], per_file_cap: int, total_cap: int) -> list[int]:
    """Split a total character budget over files.

    Small files only take what they need; the surplus flows to larger
    files, each capped at `per_file_cap`.
    """

    budgets = [0] * len(lengths)
    remaining_total = total_cap
    order = sorted(range(len(lengths)), key=lambda i: lengths[i])

    for position, index in enumerate(order):
        remaining_files = len(order) - position
        share = remaining_total // remaining_files
        give = max(0, min(lengths[index], per_file_cap, share))
        budgets[index] = give
        remaining_total -= give

    return budgets


@dataclass
class _Block:
    name: str
    start: int  # 1-based inclusive
    end: int
    score: float = 0.0


def _clamp(line: str) -> str:
    return line if len(line) <= MAX_LINE_CHARS else line[: MAX_LINE_CHARS - 1] + "…"


def _score_text(text: str, keywords: dict[str, float]) -> float:
    counts = Counter(tokenize(text))
    score = 0.0

    for keyword, weight in keywords.items():
        hits = sum(c for token, c in counts.items() if tokens_match(keyword, token))
        score += weight * min(hits, 3)

    return score


def _render(groups: list[list[int]], lines: list[str]) -> str:
    chosen = sorted({n for group in groups for n in group})

    if not chosen:
        return ""

    runs: list[list[int]] = []
    for number in chosen:
        if runs and number == runs[-1][-1] + 1:
            runs[-1].append(number)
        else:
            runs.append([number])

    parts: list[str] = []
    for run in runs:
        parts.append(f"[lines {run[0]}-{run[-1]}]")
        parts.extend(lines[n - 1] for n in run)

    hidden = len(lines) - len(chosen)
    if hidden:
        parts.append(f"[{hidden} lines not shown]")

    return "\n".join(parts)


def _leaf_blocks(symbols: list[Symbol], lines: list[str], budget: int) -> list[_Block]:
    """Top-level symbols; very large classes are split into members."""

    blocks: list[_Block] = []
    top = [s for s in symbols if s.depth == 0]

    for symbol in top:
        size = sum(len(lines[n - 1]) + 1 for n in range(symbol.start, symbol.end + 1))
        members = [
            s for s in symbols
            if s.depth == 1 and symbol.start < s.start <= symbol.end
        ]

        if size > budget // 2 and members:
            blocks.append(_Block(symbol.name, symbol.start, symbol.start))  # signature
            blocks.extend(_Block(f"{symbol.name}.{m.name}", m.start, m.end) for m in members)
        else:
            blocks.append(_Block(symbol.name, symbol.start, symbol.end))

    return blocks


def _window_blocks(total: int) -> list[_Block]:
    return [
        _Block(f"lines {start}-{min(start + DEFAULT_WINDOW_LINES - 1, total)}",
               start, min(start + DEFAULT_WINDOW_LINES - 1, total))
        for start in range(1, total + 1, DEFAULT_WINDOW_LINES)
    ]


def select_excerpt(
    path: str,
    content: str,
    budget: int,
    keywords: dict[str, float],
) -> Excerpt:
    lines = [_clamp(line) for line in content.splitlines()]
    total = len(lines)
    full = "\n".join(lines)

    if len(full) <= budget:
        return Excerpt(full, False, "full", total, total)

    symbols = extract_symbols(path, content)
    blocks = _leaf_blocks(symbols, lines, budget) if symbols else _window_blocks(total)

    for block in blocks:
        text = "\n".join(lines[block.start - 1: block.end])
        block.score = _score_text(text, keywords) + 3 * _score_text(block.name, keywords)

    limit = budget - OUTLINE_RESERVE
    groups: list[list[int]] = []

    def try_add(numbers: list[int]) -> bool:
        if not numbers or len(_render(groups + [numbers], lines)) > limit:
            return False
        groups.append(numbers)
        return True

    # 1. header (imports / module docstring) - at most a quarter of the budget
    first_symbol = min((b.start for b in blocks), default=min(total, 30) + 1)
    header: list[int] = []
    for number in range(1, min(first_symbol, 60)):
        if len(_render(groups + [header + [number]], lines)) > budget // 4:
            break
        header.append(number)
    try_add(header)

    # 2. best-matching blocks first, windowed around the best line if too big
    ranked = sorted((b for b in blocks if b.score > 0), key=lambda b: (-b.score, b.start))
    for block in ranked:
        numbers = list(range(block.start, block.end + 1))
        if try_add(numbers):
            continue

        scores = {n: _score_text(lines[n - 1], keywords) for n in numbers}
        center = max(numbers, key=lambda n: (scores[n], -n))
        window = [center]
        low, high = center - 1, center + 1

        while low >= block.start or high <= block.end:
            for candidate in (low, high):
                if block.start <= candidate <= block.end:
                    if len(_render(groups + [sorted(window + [candidate])], lines)) <= limit:
                        window.append(candidate)
                    else:
                        low, high = block.start - 1, block.end + 1
                        break
            else:
                low -= 1
                high += 1
                continue
            break

        try_add(sorted(window))

    strategy = "keyword_blocks" if ranked else "structure"

    # 3. signatures of everything not yet shown (gives the file's shape)
    shown = {n for group in groups for n in group}
    for block in blocks:
        if block.start not in shown:
            try_add([block.start])

    # 4. spend any leftover budget on the remaining blocks, in file order
    for block in blocks:
        try_add([n for n in range(block.start, block.end + 1) if n not in {x for g in groups for x in g}])

    text = _render(groups, lines)
    shown = {n for group in groups for n in group}

    omitted = [
        b.name for b in blocks
        if not any(n in shown for n in range(b.start, b.end + 1))
    ]

    if omitted:
        outline = "[not shown: " + ", ".join(omitted)
        room = budget - len(text) - 1
        if room > 20:
            text += "\n" + (outline[: room - 1] + "]" if len(outline) + 1 > room else outline + "]")

    return Excerpt(text[:budget], True, strategy, total, len(shown), omitted)

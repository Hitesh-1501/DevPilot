"""Light, dependency-free code parsing: symbols and import edges.

Used to (a) cut large files into meaningful blocks and (b) ground file
relationships in real import statements instead of LLM guesses.
"""

import ast
import posixpath
import re
from dataclasses import dataclass

LANGUAGE_BY_EXTENSION = {
    ".py": "python",
    ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js",
    ".ts": "js", ".tsx": "js",
    ".go": "go", ".rs": "rust",
    ".java": "java", ".kt": "java", ".cs": "java",
}

JS_RESOLVE_SUFFIXES = (
    "", ".ts", ".tsx", ".js", ".jsx", ".mjs",
    "/index.ts", "/index.tsx", "/index.js", "/index.jsx",
)

CONTROL_WORDS = {
    "if", "for", "while", "switch", "catch", "function", "return", "else",
    "with", "do", "try", "new", "await", "typeof",
}


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str  # function | class | type | method
    start: int  # 1-based, inclusive
    end: int  # 1-based, inclusive
    depth: int = 0


@dataclass(frozen=True)
class ImportEdge:
    source: str
    target: str
    statement: str


def language_of(path: str) -> str | None:
    return LANGUAGE_BY_EXTENSION.get(posixpath.splitext(path.lower())[1])


# ---------------------------------------------------------------- symbols

_JS_PATTERNS = [
    (re.compile(r"^(\s*)(?:export\s+)?(?:default\s+)?(?:async\s+)?function\*?\s+(\w+)"), "function"),
    (re.compile(r"^(\s*)(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(\w+)"), "class"),
    (re.compile(r"^(\s*)(?:export\s+)?(?:const|let|var)\s+(\w+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*(?::[^=]+)?=>"), "function"),
    (re.compile(r"^(\s*)(?:export\s+)?(?:interface|type|enum)\s+(\w+)"), "type"),
    (re.compile(r"^(\s*)(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:\{|\[|create\w*\(|use\w*\()"), "function"),
]
_JS_METHOD = re.compile(
    r"^(\s{2,6})(?:(?:public|private|protected|static|async|get|set|readonly)\s+)*(\w+)\s*\([^)]*\)\s*(?::[^{]+)?\{\s*$"
)
_GO = re.compile(r"^()func\s+(?:\([^)]*\)\s*)?(\w+)")
_RUST = re.compile(r"^(\s*)(?:pub\s+)?(?:async\s+)?fn\s+(\w+)")
_JAVA = re.compile(
    r"^(\s{0,8})(?:(?:public|private|protected|static|final|abstract|override|suspend)\s+)+[\w<>\[\],.? ]+?\s+(\w+)\s*\([^)]*\)[^;{]*\{\s*$"
)


def _python_symbols(content: str) -> list[Symbol] | None:
    try:
        tree = ast.parse(content)
    except (SyntaxError, ValueError):
        return None

    found: list[Symbol] = []

    def visit(body, depth: int) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                start = min(
                    [node.lineno] + [d.lineno for d in node.decorator_list]
                )
                is_class = isinstance(node, ast.ClassDef)
                kind = "class" if is_class else ("method" if depth else "function")
                found.append(Symbol(node.name, kind, start, node.end_lineno or node.lineno, depth))
                if is_class:
                    visit(node.body, depth + 1)

    visit(tree.body, 0)
    return found


def _regex_symbols(path: str, lines: list[str], language: str) -> list[Symbol]:
    starts: list[tuple[int, str, str, int]] = []  # line, name, kind, depth

    for number, line in enumerate(lines, start=1):
        if not line.strip() or line.lstrip().startswith(("//", "*", "/*", "#")):
            continue

        match = None
        kind = "function"

        if language == "js":
            for pattern, pattern_kind in _JS_PATTERNS:
                match = pattern.match(line)
                if match:
                    kind = pattern_kind
                    break
            if match is None:
                method = _JS_METHOD.match(line)
                if method and method.group(2) not in CONTROL_WORDS:
                    starts.append((number, method.group(2), "method", 1))
                continue
        elif language == "go":
            match = _GO.match(line)
        elif language == "rust":
            match = _RUST.match(line)
        elif language == "java":
            match = _JAVA.match(line)

        if match:
            indent = len(match.group(1).expandtabs(4))
            starts.append((number, match.group(2), kind, 0 if indent == 0 else 1))

    symbols: list[Symbol] = []
    total = len(lines)

    for index, (line, name, kind, depth) in enumerate(starts):
        end = total
        for later_line, _, _, later_depth in starts[index + 1:]:
            if later_depth <= depth:
                end = later_line - 1
                break
        while end > line and not lines[end - 1].strip():
            end -= 1
        symbols.append(Symbol(name, kind, line, max(end, line), depth))

    return symbols


def extract_symbols(path: str, content: str) -> list[Symbol]:
    """Top-level and member symbols with 1-based line ranges."""

    language = language_of(path)

    if language is None:
        return []

    if language == "python":
        parsed = _python_symbols(content)
        if parsed is not None:
            return parsed

    return _regex_symbols(path, content.splitlines(), language)


# ---------------------------------------------------------------- imports

_JS_IMPORTS = [
    re.compile(r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]"""),
    re.compile(r"""require\(\s*['"]([^'"]+)['"]\s*\)"""),
    re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)"""),
]


def extract_imports(path: str, content: str) -> list[str]:
    """Raw import specifiers (python: dotted, relative with leading dots)."""

    language = language_of(path)
    specs: list[str] = []

    if language == "python":
        try:
            tree = ast.parse(content)
        except (SyntaxError, ValueError):
            return []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                specs.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = "." * node.level + (node.module or "")
                if base.strip("."):
                    specs.append(base)
                for alias in node.names:
                    if alias.name != "*":
                        specs.append(f"{base}.{alias.name}" if base.strip(".") else f"{base}{alias.name}")
    elif language == "js":
        for pattern in _JS_IMPORTS:
            specs.extend(pattern.findall(content))

    seen: set[str] = set()
    return [s for s in specs if not (s in seen or seen.add(s))]


def resolve_import(importer: str, spec: str, known_paths: set[str]) -> str | None:
    """Map an import specifier to a path that exists in the repository."""

    language = language_of(importer)

    if language == "python":
        return _resolve_python(importer, spec, known_paths)

    if language == "js":
        return _resolve_js(importer, spec, known_paths)

    return None


def _resolve_python(importer: str, spec: str, known: set[str]) -> str | None:
    level = len(spec) - len(spec.lstrip("."))
    module = spec.lstrip(".").replace(".", "/")

    if not module:
        return None

    if level:
        base = posixpath.dirname(importer)
        for _ in range(level - 1):
            base = posixpath.dirname(base)
        candidates = [f"{base}/{module}.py", f"{base}/{module}/__init__.py"]
        candidates = [posixpath.normpath(c).lstrip("/") for c in candidates]
        return next((c for c in candidates if c in known), None)

    wanted = (f"{module}.py", f"{module}/__init__.py")
    matches = [
        p for p in known
        if any(p == w or p.endswith("/" + w) for w in wanted)
    ]
    return min(matches, key=len) if matches else None


def _resolve_js(importer: str, spec: str, known: set[str]) -> str | None:
    if spec.startswith("."):
        base = posixpath.normpath(posixpath.join(posixpath.dirname(importer), spec))
        return next((base + s for s in JS_RESOLVE_SUFFIXES if (base + s) in known), None)

    if spec.startswith(("@/", "~/")):
        tail = spec[2:]
        matches = [
            p for p in known
            for s in JS_RESOLVE_SUFFIXES
            if p == tail + s or p.endswith("/" + tail + s)
        ]
        return min(matches, key=len) if matches else None

    return None  # bare package (react, fastapi...) - not part of the repo


def build_import_edges(
    files: dict[str, str],
    known_paths: set[str],
) -> list[ImportEdge]:
    """Real import edges between the given files only."""

    edges: list[ImportEdge] = []
    seen: set[tuple[str, str]] = set()

    for source, content in files.items():
        for spec in extract_imports(source, content):
            target = resolve_import(source, spec, known_paths)

            if target and target != source and target in files and (source, target) not in seen:
                seen.add((source, target))
                edges.append(ImportEdge(source, target, f"imports '{spec}'"))

    return edges

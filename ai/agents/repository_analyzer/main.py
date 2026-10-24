"""Repository Understanding Agent: bounded, read-only, LLM-assisted.

Pipeline: tree -> filter/rank -> LLM picks files -> fetch only those
(size-capped) -> relevance-aware excerpts -> LLM analysis -> validate
against what was really read. Any failure degrades to the heuristic
structure summary instead of failing the workflow.
"""

import asyncio
import posixpath
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from ai.agents.repository_analyzer.candidates import (
    build_keywords,
    is_relevant_path,
    rank_paths,
)
from ai.agents.repository_analyzer.limits import (
    FETCH_CONCURRENCY,
    MAX_CANDIDATE_FILES,
    MAX_CHARS_PER_FILE,
    MAX_FILE_BYTES,
    MAX_TOTAL_CHARS,
)
from ai.agents.repository_analyzer.schemas import (
    CandidateSelectionResult,
    FileRelationship,
    RelevantFile,
    FileRelevance,
    RepositoryAnalysisResult,
)
from ai.tools.path_resolution import resolve_repository_paths
from ai.context.issue_context import RepositoryContext
from ai.graph.state import RepositoryUnderstanding
from ai.llm.base import LLMClient, LLMGenerationError
from ai.prompts.repository_understanding import (
    ANALYSIS_SYSTEM_PROMPT,
    CANDIDATE_SELECTION_SYSTEM_PROMPT,
    build_analysis_prompt,
    build_candidate_selection_prompt,
)
from ai.tools.code_parser import build_import_edges
from ai.tools.content_budget import allocate_budgets, select_excerpt
from ai.tools.repository_source import (
    FileContent,
    RepositoryRateLimited,
    RepositorySource,
    RepositorySourceError,
)

MAX_SOURCE_PATHS = 300
MAX_TASK_FILES = 5
MAX_AFFECTED_AREAS = 12
RELEVANCE_ORDER = {"high": 0, "medium": 1, "low": 2}

LANGUAGES = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
    ".jsx": "JavaScript", ".java": "Java", ".kt": "Kotlin", ".go": "Go",
    ".rs": "Rust", ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".cpp": "C++",
    ".c": "C", ".swift": "Swift", ".dart": "Dart", ".html": "HTML", ".css": "CSS",
    ".sql": "SQL",
}
KEY_FILE_NAMES = {
    "readme.md", "package.json", "requirements.txt", "pyproject.toml", "pom.xml",
    "build.gradle", "go.mod", "cargo.toml", "dockerfile", "docker-compose.yml",
    "main.py", "app.py", "manage.py", "index.js", "index.ts", "app.tsx", "main.tsx",
    "vite.config.ts", "tsconfig.json", "alembic.ini", ".env.example",
}
FRAMEWORK_HINTS = {
    "package.json": "Node.js", "requirements.txt": "Python (pip)", "pyproject.toml": "Python",
    "pom.xml": "Maven/Java", "build.gradle": "Gradle", "go.mod": "Go modules",
    "cargo.toml": "Rust/Cargo", "dockerfile": "Docker", "docker-compose.yml": "Docker Compose",
    "vite.config.ts": "Vite", "alembic.ini": "Alembic migrations", "manage.py": "Django",
    "tsconfig.json": "TypeScript",
}


@dataclass
class AnalysisOutcome:
    understanding: RepositoryUnderstanding
    notes: list[str] = field(default_factory=list)  # become timeline events


class _Degrade(Exception):
    """The AI path can't continue; use the heuristic result."""


class RepositoryAnalyzerAgent:
    # ------------------------------------------------------------ public

    async def understand(
        self,
        repository: RepositoryContext,
        *,
        context: dict[str, Any],
        source: RepositorySource | None,
        llm: LLMClient | None,
        unavailable_reason: str | None = None,
    ) -> AnalysisOutcome:
        notes: list[str] = []

        if source is None:
            return AnalysisOutcome(
                self.fallback(repository, "Repository access is not available."), notes
            )

        try:
            tree = await source.load_tree(repository)
        except RepositoryRateLimited:
            return AnalysisOutcome(
                self.fallback(repository, "GitHub rate limit reached while reading the file tree."),
                notes,
            )
        except Exception as error:
            return AnalysisOutcome(
                self.fallback(repository, f"File tree unavailable ({error})."), notes
            )

        structure = self.analyze(repository, tree.paths, truncated=tree.truncated)
        notes.append(f"Read repository tree: {structure.total_files} source files.")

        scope_resolutions: dict[str, list[dict[str, Any]]] = {}
        preferred: list[tuple[str, str]] = []
        for task in context.get("tasks") or []:
            evidence = resolve_repository_paths(task.get("proposed_files") or [], tree.paths)
            scope_resolutions[str(task.get("id"))] = [item.as_dict() for item in evidence]
            for item in evidence:
                if item.verified and item.resolved_path:
                    preferred.append((item.resolved_path, f"Repository match for plan candidate '{item.requested_path}'."))
                if item.status == "unique_basename":
                    notes.append(
                        f"Plan candidate '{item.requested_path}' uniquely matches '{item.resolved_path}'. "
                        "A new plan version must record the full path before coding."
                    )
                elif item.status == "ambiguous":
                    notes.append(
                        f"Plan candidate '{item.requested_path}' is ambiguous: {', '.join(item.matches[:12])}."
                    )
                elif item.status in {"missing", "invalid"}:
                    notes.append(f"Plan candidate '{item.requested_path}' is {item.status} in the pinned repository tree.")
        preferred = list(dict(preferred).items())[:MAX_CANDIDATE_FILES]
        scope_files = await self._fetch(source, repository, preferred, notes) if preferred else []
        scope_read = {path: text for path, _, text in scope_files}
        scope_relevant = [
            RelevantFile(
                path=path,
                relevance=FileRelevance.HIGH,
                role="Repository file matched to approved plan scope.",
                reason=reason,
                confidence=1.0,
            )
            for path, reason in preferred
            if path in scope_read
        ]
        exact_task_files = {
            task_id: [
                item["resolved_path"] for item in evidence
                if item["status"] == "exact" and item.get("resolved_path") in scope_read
            ]
            for task_id, evidence in scope_resolutions.items()
        }
        exact_task_files = {key: value for key, value in exact_task_files.items() if value}
        structure = structure.model_copy(update={
            "relevant_files": scope_relevant,
            "task_files": exact_task_files,
            "task_scope_resolutions": scope_resolutions,
            "files_read": len(scope_read),
        })

        if llm is None:
            reason = unavailable_reason or "AI analysis is not available."
            notes.append(reason)
            return AnalysisOutcome(structure.model_copy(update={"fallback_reason": reason}), notes)

        try:
            understanding = await self._ai_analysis(
                repository, context, source, llm, tree, structure, notes, scope_files
            )
            verified = {item.path: item for item in understanding.relevant_files}
            for item in structure.relevant_files:
                verified.setdefault(item.path, item)
            mapped = {key: list(value) for key, value in understanding.task_files.items()}
            for task_id, paths in structure.task_files.items():
                mapped[task_id] = list(dict.fromkeys([*mapped.get(task_id, []), *paths]))
            understanding = understanding.model_copy(update={
                "relevant_files": list(verified.values()),
                "task_files": mapped,
                "task_scope_resolutions": scope_resolutions,
                "files_read": max(understanding.files_read, len(getattr(source, "read_files", scope_read))),
            })
        except _Degrade as reason:
            understanding = structure.model_copy(update={"fallback_reason": str(reason)})
            notes.append(f"{reason} Used the heuristic summary instead.")
        except LLMGenerationError as error:
            reason = f"AI analysis failed ({error})."
            understanding = structure.model_copy(update={"fallback_reason": reason})
            notes.append(f"{reason} Used the heuristic summary instead.")
        except Exception as error:
            reason = f"AI analysis failed ({type(error).__name__}: {error})."
            understanding = structure.model_copy(update={"fallback_reason": reason})
            notes.append(f"{reason} Used the heuristic summary instead.")

        return AnalysisOutcome(understanding, notes)

    # --------------------------------------------------------- AI pipeline

    async def _ai_analysis(self, repository, context, source, llm, tree, structure, notes, scope_files):
        keywords = build_keywords(context)
        scoped_paths = {path for path, _, _ in scope_files}
        ranked = [entry for entry in rank_paths(tree.entries, keywords) if entry.path not in scoped_paths]

        if not ranked and not scope_files:
            raise _Degrade("No readable source files were found in the repository.")

        remaining = max(0, MAX_CANDIDATE_FILES - len(scope_files))
        chosen = await self._select_candidates(llm, context, structure, ranked, notes, limit=remaining) if remaining and ranked else []
        reasons = dict(chosen)
        files = list(scope_files) + await self._fetch(source, repository, chosen, notes)
        reasons.update({path: reason for path, reason, _ in scope_files})
        excerpts = self._excerpts(files, keywords, notes)

        prompt = build_analysis_prompt(
            context,
            structure.summary,
            [(path, reasons[path], excerpt.text) for path, _, excerpt in excerpts],
        )

        result = await llm.generate_structured(
            system_prompt=ANALYSIS_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_model=RepositoryAnalysisResult,
        )

        texts = {path: text for path, text, _ in excerpts}
        return self._validated(
            result, structure, context, llm, tree.paths, texts,
            chars=sum(len(e.text) for _, _, e in excerpts), notes=notes,
        )

    async def _select_candidates(self, llm, context, structure, ranked, notes, *, limit=MAX_CANDIDATE_FILES):
        allowed = {entry.path for entry in ranked}
        result = await llm.generate_structured(
            system_prompt=CANDIDATE_SELECTION_SYSTEM_PROMPT.format(max_files=MAX_CANDIDATE_FILES),
            user_prompt=build_candidate_selection_prompt(
                context, structure.summary, [e.path for e in ranked]
            ),
            response_model=CandidateSelectionResult,
        )

        chosen: list[tuple[str, str]] = []
        seen: set[str] = set()

        for item in result.files:
            path = item.path.strip()
            if path in allowed and path not in seen:
                seen.add(path)
                chosen.append((path, item.reason.strip() or "Selected by the AI."))

        chosen = chosen[:limit]
        dropped = len(result.files) - len(chosen)

        if not chosen:
            chosen = [
                (e.path, "Best keyword match in the path ranking.")
                for e in ranked[:limit]
            ]
            notes.append("The AI returned no valid paths; used the keyword ranking instead.")
        else:
            notes.append(
                f"AI selected {len(chosen)} candidate file(s)"
                + (f" ({dropped} invalid or duplicate path(s) ignored)." if dropped else ".")
            )

        return chosen

    async def _fetch(self, source, repository, chosen, notes) -> list[tuple[str, str, str]]:
        semaphore = asyncio.Semaphore(FETCH_CONCURRENCY)

        async def one(path: str) -> FileContent:
            async with semaphore:
                try:
                    return await source.load_file(repository, path)
                except RepositoryRateLimited:
                    return FileContent(path, None, 0, "rate_limited")
                except RepositorySourceError as error:
                    return FileContent(path, None, 0, f"error: {error}")

        fetched = await asyncio.gather(*(one(path) for path, _ in chosen))
        reasons = dict(chosen)

        readable: list[tuple[str, str, str]] = []
        skipped: Counter[str] = Counter()

        for f in fetched:
            usable = (
                f.text
                and f.text.strip()
                and len(f.text.encode("utf-8", "ignore")) <= MAX_FILE_BYTES
            )
            if usable:
                readable.append((f.path, reasons[f.path], f.text))
            else:
                skipped[(f.skipped_reason or "empty").split(":")[0]] += 1

        if any(f.skipped_reason == "rate_limited" for f in fetched):
            notes.append("GitHub rate limit reached; analysed the files already fetched.")

        if not readable:
            detail = ", ".join(f"{n} {r}" for r, n in skipped.items()) or "no content"
            raise _Degrade(f"None of the selected files could be read ({detail}).")

        if skipped:
            notes.append("Skipped files: " + ", ".join(f"{n} {r}" for r, n in skipped.items()) + ".")

        return readable

    def _excerpts(self, files, keywords, notes):
        budgets = allocate_budgets([len(t) for _, _, t in files], MAX_CHARS_PER_FILE, MAX_TOTAL_CHARS)
        out = []

        for (path, _, text), budget in zip(files, budgets):
            out.append((path, text, select_excerpt(path, text, max(budget, 200), keywords)))

        trimmed = sum(1 for _, _, e in out if e.truncated)
        total = sum(len(e.text) for _, _, e in out)
        notes.append(
            f"Read {len(out)} file(s); sending {total} characters to the AI "
            f"({trimmed} trimmed to their most relevant sections)."
        )
        return out

    def _validated(self, result, structure, context, llm, known_paths, texts, *, chars, notes):
        read = set(texts)

        kept: list[RelevantFile] = []
        seen: set[str] = set()
        for item in result.relevant_files:
            if item.path in read and item.path not in seen:
                seen.add(item.path)
                kept.append(item)

        if not kept:
            raise _Degrade("The AI returned no files that could be verified against the fetched contents.")

        kept.sort(key=lambda f: (RELEVANCE_ORDER[f.relevance.value], -f.confidence, f.path))
        if len(kept) < len(result.relevant_files):
            notes.append(f"Ignored {len(result.relevant_files) - len(kept)} unverifiable file entr(ies).")

        edges = build_import_edges(texts, set(known_paths))
        described = {
            frozenset((r.source, r.target)): r.description.strip()
            for r in result.relationships
        }
        relationships = [
            FileRelationship(
                source=e.source,
                target=e.target,
                kind="imports",
                description=described.get(frozenset((e.source, e.target))) or e.statement,
            )
            for e in edges
        ]
        unsupported = len(
            [p for p in described if not any(frozenset((e.source, e.target)) == p for e in edges)]
        )
        if unsupported:
            notes.append(f"Dropped {unsupported} relationship(s) not backed by an import statement.")

        task_ids = {t["id"] for t in context.get("tasks") or []}
        task_files: dict[str, list[str]] = {}
        for entry in result.task_files:
            if entry.task_id in task_ids:
                files = list(dict.fromkeys(f for f in entry.files if f in read))[:MAX_TASK_FILES]
                if files:
                    task_files[entry.task_id] = files

        areas = list(dict.fromkeys(a.strip() for a in result.affected_areas if a.strip()))

        notes.append(
            f"AI verified {len(kept)} relevant file(s) and {len(relationships)} import relationship(s)."
        )

        return structure.model_copy(
            update={
                "summary": result.architecture_summary.strip() or structure.summary,
                "analysis_mode": "ai",
                "model_used": llm.model_name,
                "relevant_files": kept,
                "relationships": relationships,
                "affected_areas": areas[:MAX_AFFECTED_AREAS],
                "task_files": task_files,
                "confidence": result.confidence,
                "files_read": len(texts),
                "content_chars_sent": chars,
            }
        )

    # --------------------------------------------------- structure summary

    def analyze(
        self,
        repository: RepositoryContext,
        paths: list[str],
        *,
        truncated: bool = False,
    ) -> RepositoryUnderstanding:
        files = [p for p in paths if is_relevant_path(p)]

        languages: Counter[str] = Counter()
        modules: Counter[str] = Counter()
        key_files: list[str] = []
        frameworks: list[str] = []

        for path in files:
            name = posixpath.basename(path).lower()
            language = LANGUAGES.get(posixpath.splitext(name)[1])

            if language:
                languages[language] += 1

            modules[self._module_of(path)] += 1

            if name in KEY_FILE_NAMES and len(key_files) < 25:
                key_files.append(path)

            hint = FRAMEWORK_HINTS.get(name)
            if hint and hint not in frameworks:
                frameworks.append(hint)

        top_languages = dict(languages.most_common(6))
        top_modules = dict(modules.most_common(12))

        return RepositoryUnderstanding(
            summary=self._summary(repository, len(files), top_languages, top_modules, frameworks),
            languages=top_languages,
            frameworks=frameworks,
            modules=top_modules,
            key_files=key_files,
            source_paths=sorted(files, key=lambda p: (p.count("/"), p))[:MAX_SOURCE_PATHS],
            total_files=len(files),
            truncated=truncated,
        )

    def fallback(self, repository: RepositoryContext, reason: str | None = None) -> RepositoryUnderstanding:
        """Metadata-only understanding when the file tree is unavailable."""

        language = repository.language or "unknown language"
        return RepositoryUnderstanding(
            summary=(
                f"{repository.full_name} ({language}). File tree unavailable, "
                "so only repository metadata was used."
            ),
            languages={repository.language: 0} if repository.language else {},
            degraded=True,
            fallback_reason=reason,
        )

    @staticmethod
    def _module_of(path: str) -> str:
        parts = path.split("/")

        if len(parts) == 1:
            return "(root)"

        if parts[0] in {"src", "app", "backend", "frontend", "lib"} and len(parts) > 2:
            return f"{parts[0]}/{parts[1]}"

        return parts[0]

    @staticmethod
    def _summary(repository, total, languages, modules, frameworks) -> str:
        langs = ", ".join(languages) or "no recognised source languages"
        mods = ", ".join(list(modules)[:5]) or "a flat layout"
        stack = f" Tooling: {', '.join(frameworks[:5])}." if frameworks else ""
        return (
            f"{repository.full_name}: {total} source files; main languages: "
            f"{langs}. Main areas: {mods}.{stack}"
        )

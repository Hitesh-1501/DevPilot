"""Task Breakdown Agent: approved plan -> ordered, executable tasks."""

import re

from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.engineering_planner.validation import validate_engineering_plan
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.graph.state import ExecutableTask, RepositoryUnderstanding, TaskStatus
from ai.tools.tokens import tokenize, tokens_match
from ai.agents.task_breakdown.execution import execution_method

MAX_RELATED_FILES = 12
PRIORITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}

PATH_HINTS = {
    "frontend": ("frontend/", "src/components", "src/pages", "src/features"),
    "backend": ("backend/", "app/", "api/", "services/"),
    "database": ("alembic", "migrations", "models/", "schema"),
    "testing": ("test", "spec"),
    "documentation": ("docs/", "readme"),
    "devops": ("docker", ".github", "ci"),
}


class TaskBreakdownAgent:
    def break_down(
        self,
        plan: EngineeringPlanResult,
        analysis: IssueAnalysisResult | None = None,
        understanding: RepositoryUnderstanding | None = None,
    ) -> list[ExecutableTask]:
        validate_engineering_plan(plan)  # duplicate ids / bad deps / cycles

        order = self._execution_order(plan)
        areas = analysis.affected_areas if analysis else []

        tasks: list[ExecutableTask] = []
        required_files = (
            {item.path: item for item in plan.review_details.required_files}
            if plan.review_details else {}
        )
        required_paths = list(required_files)
        source_paths = set(understanding.source_paths if understanding else [])

        for position, task in enumerate(order, start=1):
            task_type = task.type.value
            related, verified = self._related(task, areas, understanding)
            task_text = f"{task.title}\n{task.description}".casefold()
            scoped_required = list(task.proposed_files) or [
                path for path in required_paths if path.casefold() in task_text
            ]
            scope_resolutions = (
                list(understanding.task_scope_resolutions.get(task.id, []))
                if understanding else []
            )
            if len(scoped_required) > MAX_RELATED_FILES:
                raise ValueError(
                    f"Task {task.id} authorizes {len(scoped_required)} files; "
                    f"the bounded Coding Agent limit is {MAX_RELATED_FILES}. "
                    "Split the approved task into smaller dependency-ordered tasks."
                )
            authorized_creates = [
                path for path in scoped_required
                if path not in source_paths
                and required_files[path].action == "create"
            ]
            if scoped_required:
                # Human-approved plan scope outranks model-ranked repository
                # context. Existing candidates must also have been read before
                # they become executable; absent candidates are explicit creates.
                relevant_paths = {
                    item.path for item in (understanding.relevant_files if understanding else [])
                }
                existing_required = set(scoped_required) - set(authorized_creates)
                related = scoped_required[:MAX_RELATED_FILES]
                verified = bool(existing_required) and existing_required <= relevant_paths
            else:
                related = related[:MAX_RELATED_FILES]
            tasks.append(
                ExecutableTask(
                    id=task.id,
                    title=task.title,
                    description=task.description,
                    type=task_type,
                    priority=task.priority.value,
                    dependencies=list(task.dependencies),
                    estimated_complexity=task.estimated_complexity.value,
                    related_files=related,
                    related_files_verified=verified,
                    authorized_create_files=authorized_creates,
                    scope_resolutions=scope_resolutions,
                    expected_outcome=task.description,
                    status=TaskStatus.READY if not task.dependencies else TaskStatus.PENDING,
                    order=position,
                    # Derive the supported executor from approved intent;
                    # classification never edits the approved plan itself.
                    agent=execution_method(task.model_dump(mode="json")),
                )
            )

        return tasks

    @staticmethod
    def _execution_order(plan: EngineeringPlanResult):
        """Dependency-respecting order; ties by priority then plan order."""

        remaining = {t.id: t for t in plan.tasks}
        position = {t.id: i for i, t in enumerate(plan.tasks)}
        done: set[str] = set()
        ordered = []

        while remaining:
            ready = [t for t in remaining.values() if set(t.dependencies) <= done]

            if not ready:  # unreachable after validation; fail loudly
                raise ValueError("Task dependencies cannot be ordered.")

            ready.sort(key=lambda t: (PRIORITY_RANK[t.priority.value], position[t.id]))
            chosen = ready[0]
            ordered.append(chosen)
            done.add(chosen.id)
            del remaining[chosen.id]

        return ordered

    @classmethod
    def _related(cls, task, areas, understanding) -> tuple[list[str], bool]:
        """Related files, best evidence first.

        1. files the AI mapped to this task (read + validated)
        2. other AI-verified relevant files, scored against the task
        3. path-keyword heuristic over the repository tree (unverified)
        """

        paths: list[str] = []

        if understanding is not None:
            mapped = understanding.task_files.get(task.id)
            if mapped:
                return mapped[:MAX_RELATED_FILES], True

            if understanding.relevant_files:
                scored = cls._score_verified(task, areas, understanding.relevant_files)
                if scored:
                    return scored, True

            paths = understanding.source_paths

        return cls._path_heuristic(task, areas, paths), False

    @staticmethod
    def _score_verified(task, areas, relevant_files) -> list[str]:
        weights: dict[str, float] = {}
        for token in tokenize(task.title):
            weights[token] = max(weights.get(token, 0), 2.0)
        for token in tokenize(task.description) + tokenize(" ".join(areas)):
            weights[token] = max(weights.get(token, 0), 1.0)

        bonus = {"high": 1.5, "medium": 0.5, "low": 0.0}
        hints = PATH_HINTS.get(task.type.value, ())
        scored = []

        for item in relevant_files:
            text_tokens = set(tokenize(f"{item.path} {item.role} {item.reason}"))
            match = sum(
                weight
                for word, weight in weights.items()
                if any(tokens_match(word, t) for t in text_tokens)
            )

            if match > 0:
                total = match + bonus[item.relevance.value] + item.confidence
                total += sum(1 for h in hints if h in item.path.lower())
                scored.append((-total, item.path))

        scored.sort()
        return [path for _, path in scored[:MAX_RELATED_FILES]]

    @staticmethod
    def _path_heuristic(task, areas: list[str], paths: list[str]) -> list[str]:
        if not paths:
            return []

        words = {
            w
            for w in re.findall(r"[a-z0-9_]{4,}", f"{task.title} {' '.join(areas)}".lower())
        }
        hints = PATH_HINTS.get(task.type.value, ())

        scored = []
        for path in paths:
            lowered = path.lower()
            score = sum(2 for w in words if w in lowered)
            score += sum(1 for h in hints if h in lowered)
            if score:
                scored.append((-score, path.count("/"), path))

        scored.sort()
        return [p for _, _, p in scored[:MAX_RELATED_FILES]]

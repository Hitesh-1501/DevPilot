"""Context Manager: builds the minimal context slice each agent needs."""

from typing import Any

from ai.graph.state import DevPilotState, ExecutableTask, WorkflowStage

MAX_FILES = 20
MAX_TASKS_IN_SUMMARY = 30


class ContextManager:
    """Pure functions over DevPilotState; never mutates it."""

    def for_stage(
        self,
        stage: WorkflowStage,
        state: DevPilotState,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        builder = {
            WorkflowStage.REPOSITORY_ANALYSIS: self._repository_analysis,
            WorkflowStage.TASK_BREAKDOWN: self._task_breakdown,
            WorkflowStage.COORDINATOR: self._coordinator,
            WorkflowStage.CODING: self._task_slice,
            WorkflowStage.TESTING: self._task_slice,
            WorkflowStage.REVIEW: self._task_slice,
        }.get(stage)

        if builder is None:
            return self._base(state)

        if builder == self._task_slice:
            return builder(state, task_id or state.get("current_task_id"))

        return builder(state)

    @staticmethod
    def _repo(state: DevPilotState) -> dict[str, Any]:
        repository = state["repository"]
        return {
            "full_name": repository.full_name,
            "language": repository.language,
            "default_branch": repository.default_branch,
        }

    def _base(self, state: DevPilotState) -> dict[str, Any]:
        issue = state.get("issue", {})
        return {
            "repository": self._repo(state),
            "issue": {"number": issue.get("number"), "title": issue.get("title")},
        }

    def _repository_analysis(self, state: DevPilotState) -> dict[str, Any]:
        """Issue + analysis + plan essentials for the Repository Analyzer."""

        analysis = state.get("analysis")
        plan = state.get("plan")
        context = self._base(state)
        context["description"] = state["repository"].description

        if analysis:
            context.update(
                {
                    "problem_summary": analysis.problem_summary,
                    "possible_cause": analysis.possible_cause,
                    "affected_areas": analysis.affected_areas[:MAX_FILES],
                }
            )

        if plan:
            context["plan_summary"] = plan.summary
            context["tasks"] = [
                {
                    "id": t.id,
                    "title": t.title,
                    "type": t.type.value,
                    "description": t.description[:300],
                    "proposed_files": list(t.proposed_files),
                }
                for t in plan.tasks
            ]

        return context

    def _task_breakdown(self, state: DevPilotState) -> dict[str, Any]:
        context = self._base(state)
        plan = state["plan"]
        analysis = state.get("analysis")
        understanding = state.get("repository_understanding")
        context.update(
            {
                "approach": plan.approach,
                "tasks": [task.model_dump(mode="json") for task in plan.tasks],
                "affected_areas": analysis.affected_areas if analysis else [],
            }
        )

        if understanding:
            context.update(
                {
                    "analysis_mode": understanding.analysis_mode,
                    "relevant_files": [
                        f.model_dump(mode="json") for f in understanding.relevant_files
                    ],
                    "task_files": understanding.task_files,
                    "relationships": [
                        r.model_dump(mode="json") for r in understanding.relationships
                    ],
                    # Path list only matters when no verified files exist.
                    "source_paths": (
                        [] if understanding.relevant_files else understanding.source_paths
                    ),
                    "key_files": understanding.key_files[:MAX_FILES],
                }
            )

        return context

    def _coordinator(self, state: DevPilotState) -> dict[str, Any]:
        tasks: list[ExecutableTask] = state.get("tasks", [])
        context = self._base(state)
        context.update(
            {
                "approval_status": state.get("approval_status"),
                "stage_status": dict(state.get("stage_status", {})),
                "tasks": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "status": t.status.value,
                        "dependencies": t.dependencies,
                        "agent": t.agent,
                    }
                    for t in tasks[:MAX_TASKS_IN_SUMMARY]
                ],
            }
        )
        return context

    def _task_slice(self, state: DevPilotState, task_id: str | None) -> dict[str, Any]:
        """Only what a coding/testing/review agent needs for ONE task."""

        task = next((t for t in state.get("tasks", []) if t.id == task_id), None)

        if task is None:
            return self._base(state)

        plan = state.get("plan")
        analysis = state.get("analysis")
        understanding = state.get("repository_understanding")
        context = self._base(state)
        context.update(
            {
                "task": task.model_dump(mode="json"),
                "issue_body": str(state.get("issue", {}).get("body") or "")[:6000],
                "approach": plan.approach if plan else None,
                "testing_strategy": plan.testing_strategy if plan else [],
                "problem_summary": analysis.problem_summary if analysis else None,
                "possible_cause": analysis.possible_cause if analysis else None,
                "repository_summary": understanding.summary if understanding else None,
                "frameworks": understanding.frameworks if understanding else [],
                "source_revision": state.get("source_revision"),
                "coding_constraints": [
                    "Only the current task and listed verified files are authorized.",
                    "Do not modify configuration, dependency, credential, or Git metadata files.",
                    "Return a proposal for developer review; do not claim it was committed or deployed.",
                ],
            }
        )

        if understanding:
            wanted = set(task.related_files)
            file_contents = state.get("file_contents", {})
            relevant = {item.path: item for item in understanding.relevant_files}
            context["files"] = []
            for path in task.related_files:
                item = relevant.get(path)
                if item is None and path not in file_contents:
                    continue
                context["files"].append(
                    {
                        "path": path,
                        "role": item.role if item else "validated prior-task baseline",
                        "reason": item.reason if item else "Produced by a completed dependency in this exact saved workflow.",
                        "relevance": item.relevance.value if item else "high",
                        "content": file_contents.get(path),
                    }
                )
            context["files"].extend(
                {
                    "path": path,
                    "role": "human-approved new file",
                    "reason": "Approved engineering-plan scope; this path does not exist at the pinned revision.",
                    "content": None,
                    "authorized_create": True,
                }
                for path in task.authorized_create_files
                if path in wanted
            )
            context["relationships"] = [
                r.model_dump(mode="json")
                for r in understanding.relationships
                if r.source in wanted and r.target in wanted
            ]

        return context

    def snapshot(self, state: DevPilotState) -> dict[str, Any]:
        """Compact, JSON-safe context persisted with the run."""

        understanding = state.get("repository_understanding")
        return {
            "repository": self._repo(state),
            "repository_understanding": (
                understanding.model_dump(mode="json", exclude={"source_paths"})
                if understanding
                else None
            ),
            "handoff": state.get("handoff", {}),
            "source_revision": state.get("source_revision"),
        }

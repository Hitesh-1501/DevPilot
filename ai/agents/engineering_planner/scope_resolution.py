"""Repository-backed normalization of plan file candidates before approval."""

from __future__ import annotations

from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.tools.path_resolution import resolve_repository_path


def resolve_plan_scope(
    plan: EngineeringPlanResult,
    repository_paths: list[str] | None,
) -> EngineeringPlanResult:
    """Return a new plan whose candidates carry deterministic tree evidence.

    Unique basename expansion happens before a plan is presented for approval,
    so the developer reviews the full path. Existing saved plans are untouched.
    """

    if plan.review_details is None:
        return plan

    replacements: dict[str, str] = {}
    files = []
    for required in plan.review_details.required_files:
        evidence = resolve_repository_path(required.path, repository_paths)
        status = evidence.status
        resolved_path = evidence.resolved_path

        # A create action authorizes the exact requested target after approval;
        # basename matching must never redirect a creation to an existing file.
        if required.action == "create" and status != "exact":
            status = "absent_create" if repository_paths is not None else "unavailable"
            resolved_path = None

        saved_path = resolved_path if status == "unique_basename" and resolved_path else required.path
        replacements[required.path] = saved_path
        files.append(required.model_copy(update={
            "path": saved_path,
            "requested_path": required.path if saved_path != required.path else None,
            "resolution_status": status,
            "resolution_matches": list(evidence.matches[:12]),
        }))

    tasks = [
        task.model_copy(update={
            "proposed_files": list(dict.fromkeys(replacements.get(path, path) for path in task.proposed_files))
        })
        for task in plan.tasks
    ]
    review = plan.review_details.model_copy(update={"required_files": files})
    return plan.model_copy(update={"tasks": tasks, "review_details": review})

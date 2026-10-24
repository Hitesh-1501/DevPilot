from __future__ import annotations

from collections import deque

from ai.agents.engineering_planner.schemas import EngineeringPlanResult, EngineeringTask


class EngineeringPlanValidationError(Exception):
    """Raised when a structured plan fails application-level validation.

    Gemini's structured-output mode guarantees the *shape* of a plan
    (the right fields, the right types) — it does not guarantee the
    plan makes sense as a graph of work. A model can easily produce
    two tasks with the same id, a dependency on a task that doesn't
    exist, or a dependency cycle, none of which JSON Schema validation
    catches. This is that second, semantic validation pass.
    """


def validate_engineering_plan(plan: EngineeringPlanResult, *, require_review: bool = False) -> None:
    """Validate an ``EngineeringPlanResult`` beyond its Pydantic schema.

    Collects every problem found rather than raising on the first one,
    so a caller (or a human debugging a failed generation) sees the
    full picture in one error instead of fixing issues one at a time.
    Raises ``EngineeringPlanValidationError`` if anything is wrong;
    returns nothing (does not mutate the plan) if it's valid.
    """

    errors: list[str] = []

    if require_review and plan.review_details is None:
        errors.append("Plan review details are missing. Regenerate the plan before approval.")
    if require_review and (not plan.testing_strategy or any(not item.strip() for item in plan.testing_strategy)):
        errors.append("A concrete testing strategy is required.")
    if plan.review_details:
        paths = [item.path.casefold() for item in plan.review_details.required_files]
        if len(paths) != len(set(paths)):
            errors.append("Duplicate required file candidates.")
        required_paths = set(paths)
        for task in plan.tasks:
            proposed = [path.casefold() for path in task.proposed_files]
            if len(proposed) != len(set(proposed)):
                errors.append(f"Task '{task.id}' has duplicate proposed file candidates.")
            unknown = sorted(set(proposed) - required_paths)
            if unknown:
                errors.append(
                    f"Task '{task.id}' references file candidates not present in "
                    f"review details: {', '.join(unknown)}."
                )
    elif any(task.proposed_files for task in plan.tasks):
        errors.append("Task file candidates require plan review details.")

    if not plan.tasks:
        # Nothing else to check without any tasks — report and stop.
        raise EngineeringPlanValidationError(
            "Engineering plan must include at least one task."
        )

    errors.extend(_find_duplicate_id_errors(plan.tasks))
    errors.extend(_find_invalid_dependency_errors(plan.tasks))
    errors.extend(_find_cycle_errors(plan.tasks))
    if require_review:
        positions = {task.id: index for index, task in enumerate(plan.tasks)}
        if any(positions.get(dep, -1) >= positions[task.id] for task in plan.tasks for dep in task.dependencies):
            errors.append("Tasks must be ordered after their dependencies.")

    if errors:
        raise EngineeringPlanValidationError(" ".join(errors))


def validate_resolved_plan_scope(plan: EngineeringPlanResult) -> None:
    """Require repository-backed scope for candidates used by executable tasks."""

    if plan.review_details is None:
        return
    by_path = {item.path.casefold(): item for item in plan.review_details.required_files}
    errors: list[str] = []
    # Historical/unavailable evidence remains reviewable, but cannot become an
    # executable Coding Agent scope until a workflow verifies content. Explicit
    # ambiguous, missing and invalid results must be corrected before approval.
    accepted = {"exact", "unique_basename", "absent_create", "unverified", "unavailable"}
    for task in plan.tasks:
        for path in task.proposed_files:
            item = by_path.get(path.casefold())
            status = item.resolution_status if item else "unverified"
            if status not in accepted:
                detail = ""
                if item and status == "ambiguous":
                    detail = f" Matches: {', '.join(item.resolution_matches)}."
                errors.append(
                    f"Task '{task.id}' file '{path}' is {status.replace('_', ' ')}.{detail} "
                    "Resolve the path in a new plan version before approval."
                )
            elif item and item.action == "create" and status == "exact":
                errors.append(
                    f"Task '{task.id}' declares '{path}' as create, but that exact path already exists."
                )
    if errors:
        raise EngineeringPlanValidationError(" ".join(errors))


def _find_duplicate_id_errors(tasks: list[EngineeringTask]) -> list[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()

    for task in tasks:
        if task.id in seen:
            duplicates.add(task.id)
        seen.add(task.id)

    if not duplicates:
        return []

    return [
        "Duplicate task IDs: "
        f"{', '.join(sorted(duplicates))}."
    ]


def _find_invalid_dependency_errors(
    tasks: list[EngineeringTask],
) -> list[str]:
    valid_ids = {task.id for task in tasks}
    errors: list[str] = []

    for task in tasks:
        if len(task.dependencies) != len(set(task.dependencies)):
            errors.append(f"Task '{task.id}' has duplicate dependencies.")
        for dependency_id in task.dependencies:
            if dependency_id == task.id:
                errors.append(
                    f"Task '{task.id}' lists itself as a dependency."
                )
            elif dependency_id not in valid_ids:
                errors.append(
                    f"Task '{task.id}' depends on unknown task "
                    f"'{dependency_id}'."
                )

    return errors


def _find_cycle_errors(tasks: list[EngineeringTask]) -> list[str]:
    cycle_task_ids = _find_tasks_in_a_cycle(tasks)

    if not cycle_task_ids:
        return []

    return [
        "Circular dependency detected among tasks: "
        f"{', '.join(sorted(cycle_task_ids))}."
    ]


def _find_tasks_in_a_cycle(tasks: list[EngineeringTask]) -> set[str]:
    """Kahn's algorithm: whatever's left unprocessed is in a cycle.

    Only considers dependency edges that point at a real, distinct
    task — self-dependencies and dependencies on unknown tasks are
    reported separately by ``_find_invalid_dependency_errors`` and are
    excluded here so one bad edge doesn't also get miscounted as part
    of a "cycle".
    """

    task_ids = {task.id for task in tasks}

    # dependents[x] = tasks that depend on x, i.e. edges "x must
    # finish before these can start".
    dependents: dict[str, list[str]] = {task_id: [] for task_id in task_ids}
    in_degree: dict[str, int] = {task_id: 0 for task_id in task_ids}

    for task in tasks:
        valid_dependencies = [
            dependency_id
            for dependency_id in task.dependencies
            if dependency_id in task_ids and dependency_id != task.id
        ]

        in_degree[task.id] = len(valid_dependencies)

        for dependency_id in valid_dependencies:
            dependents[dependency_id].append(task.id)

    queue: deque[str] = deque(
        task_id for task_id, degree in in_degree.items() if degree == 0
    )

    processed_count = 0

    while queue:
        task_id = queue.popleft()
        processed_count += 1

        for dependent_id in dependents[task_id]:
            in_degree[dependent_id] -= 1

            if in_degree[dependent_id] == 0:
                queue.append(dependent_id)

    if processed_count == len(task_ids):
        return set()

    return {
        task_id for task_id, degree in in_degree.items() if degree > 0
    }

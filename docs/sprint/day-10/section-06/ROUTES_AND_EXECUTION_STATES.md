# Section 06 routes and execution states

## Route audit

DevPilot keeps one workflow route:

`/issues/:repositoryId/:issueNumber/workflow`

The redesign uses query parameters to select persisted data and visual views. These parameters are read-only and never start an agent:

| Parameter | Meaning |
| --- | --- |
| `runId` | Exact persisted workflow run. Omitting it selects the newest returned run. |
| `view` | `overview`, `repository`, `coordinator`, `tasks`, `coding`, `changes`, `diff`, `completed`, or `failed`. |
| `task` | Exact persisted runtime task within the selected run. |
| `file` | Exact persisted proposed-change path within the selected task. |

Opening, refreshing, switching views, using browser Back/Forward, and selecting a historical run perform GET requests only. They do not create a workflow, regenerate a plan, call an AI provider, execute a task, or publish.

## Mutating actions

| User action | Existing endpoint | Backend authority |
| --- | --- | --- |
| Start approved workflow | `POST /api/v1/workflows` | Validates issue/plan/analysis association, current-plan validity and approval; reuses an existing open run. |
| Cancel open workflow | `POST /api/v1/workflows/{runId}/cancel` | Accepts only cancellable states and persists a cancellation event. |
| Execute or retry one coding task | `POST /api/v1/workflows/{runId}/tasks/{taskId}/execute` | Locks the run, revalidates the plan, ownership, task identity, dependencies, agent ownership, pinned revision, and authorized file scope. |
| Run post-coding agents | `POST /api/v1/workflows/{runId}/post-change` | Requires completed coding; executable tests remain an explicit opt-in to the allowlisted isolated runner. |

Publication remains in the existing, later lifecycle. Section 06 displays its existing panel only after post-coding review is complete; it does not add or relax any publication action.

## State-to-view mapping

With no explicit `view`, the page follows the authoritative saved state:

1. Any failed run, task, or stage opens **Failed**.
2. A completed coding run opens **Coding Stage Completed**.
3. An in-progress task or `ready_for_execution` run opens **Coding Agent Execution**.
4. Active repository understanding, task breakdown, or coordinator stages open their matching view.
5. Other states open **Workflow Overview**.

An explicit `view` means the user is inspecting saved information. A banner identifies the actual current stage and offers **Return to Current Stage**, which clears only `view`, `task`, and `file`.

## Terminal-state wording

`WorkflowRun.status == completed` means the coding stage produced persisted validated proposals for all runtime tasks. The UI labels this **Coding complete** and does not claim that isolated tests passed, review completed, documentation was prepared, publication was approved, a branch was created, or a pull request exists.


# Section 06.1 correction report

## Discrepancy audit recorded before implementation

The eight actual target images in `C:/Users/Asus/Documents/DevPilotAI_resouces/06_Workflow_Coding/target_screens/` were compared with the current Section 06 screenshots and source. The targets are design references; their sample percentages, test results, PR controls, and event copy are not evidence of application behavior.

| Target | Current discrepancy | Correction direction |
| --- | --- | --- |
| Workflow overview | The target gives the run identity and state a prominent hero and separates progress, tasks, and next action. The current narrow three-column workspace reduces these to several dense cards, with small type and truncated task labels. | Establish one strong run summary, readable task snapshot and truthful current action. |
| Coordinator execution | The target has a broad coordination canvas with clear stage navigation, relevant repository context, and task scheduling. Current 185px rail and 250px activity column compress the queue; stage completion and current position are easy to confuse. | Widen the central canvas and differentiate completed coordinator work from active coding work. |
| Task breakdown | The target uses a connected full-width task timeline with descriptions, dependencies, priorities and status. Current tasks are stacked inside a constrained center column with tiny badges and weak timeline continuity. | Use a legible connected runtime-task timeline with clear selection and eligibility. |
| Coding Agent execution | The target clearly emphasizes the selected task, action/progress and saved activity. Current view is a collection of generic scope/outcome cards; a failed request can leave a global error above a cancelled run. | Use distinct ready/running/completed/failed/cancelled states and show only the persisted facts or the current request outcome. |
| Code Changes | The target is a review workspace with file navigation, change totals and validation context. Current view is essentially a single file list; no successful proposal is shown in the user's failed run. | Build a navigable review summary from saved proposals and a truthful empty state. |
| Diff Viewer | The target shows a navigable, line-numbered unified diff with both additions and removals. Current renderer colors raw lines but has no line numbers and substitutes new content when no patch exists. | Parse persisted unified patches, preserve hunk headers/context, count additions/removals, and avoid presenting raw content as a diff. |
| Coding completed | The target has a decisive success hierarchy and output review. Current result is generic and risks confusing coding completion with the whole lifecycle. | Show coding-stage completion, proposal counts and review actions only. |
| Workflow failed | The target identifies the failed stage, details and recovery. Current generic banner can persist after cancellation, and retry controls depend insufficiently on overall run state. | Source failure from the saved run/task and gate recovery by actual backend-supported run status. |

Across screens, the first pass used border-heavy dark cards, 10–11px text, cramped spacing, and a narrow activity rail. The correction widens the workspace, increases the important type and card spacing, and makes activity history an accessible disclosure at tablet and mobile widths. It retains the existing application shell and does not copy unsupported sample metrics or controls from the mockups.

## Coding Agent failure investigation

The user's `CalculateAgeInMinutes` issue #3 screenshot corresponds to saved run `0da60279-7821-4654-a652-9de8f0854d46`. The authenticated read-only view shows overall status **cancelled**, last recorded stage **coordinator**, task T1 saved as **ready**, the Coding stage **pending**, and no persisted Coding Agent failure event or error. After reloading the page, the red request-error banner disappeared. It came from React Query mutation state, which outlived the request and was displayed globally even while inspecting a cancelled run. The view now confines a request error to the matching active run/task, refreshes saved state after either success or failure, and lets cancellation take precedence. The cancelled Coding Agent view no longer offers a Run control.

The exact original failed HTTP response for issue #3 was not recorded in the saved run or supplied screenshot. The pre-claim API path validates current plan, ownership, run status, task identity and dependencies, verified file scope, and pinned SHA before marking a task in progress. A post-claim Coding Agent failure would persist a failed task, stage, event, and error; none is present in this run. A timestamped POST `/workflows/{runId}/tasks/T1/execute` response and corresponding server request log would be needed to identify the original request failure. No cancelled run was retried and no Gemini credits were used.

A separate **AIExpenseTracker issue #1** saved run supplies a real historical failure view: repeated isolated-branch creation attempts returned GitHub `Not Found`, then a Coding Agent request reached the AI provider and received HTTP 503. Both failures are persisted in that run's event/error history. The GitHub `Not Found` result alone does not establish whether the repository, branch base, or permission was at fault. That historical branch message describes an earlier execution path; the active checkout's `prepare_isolated_branch` verifies a proposed branch without creating a remote ref. The UI now displays the provider 503 as a concise diagnostic instead of exposing the raw provider response body. Its run-level `ready_for_execution` status and failed Coding stage are presented as **Action required** with the failed stage identified; no unsupported retry is offered.

## Status and patch findings

Overall run status, saved stage status, selected inspection view, individual task status, and latest request outcome are now shown separately. A cancelled run labels its coordinator value **Last recorded stage**, not active execution. Saved-view navigation preserves the selected run, task and file in the URL and does not call an agent. A real backend inconsistency was found: after one task completed in a multi-task run, `execute_task` marked the entire Coding stage completed while the run was still `ready_for_execution`. It now keeps Coding pending until all tasks complete; the API integration test asserts both intermediate and final states.

The Coding Agent reconstructs original content from the pinned repository revision or prior validated proposals, derives unified diffs from trusted original and proposed content, and rejects an inconsistent model-supplied patch. The patch validator checks actions, paths, original content, and the generated patch before persistence. A missing-final-newline case caused `difflib.unified_diff` to concatenate a removed line with an added line; generation now emits correctly separated lines with a `\\ No newline at end of file` marker. The frontend renders saved patch headers, hunks, context, additions and removals with old/new line numbers. It never substitutes raw new content for a missing patch. Deterministic tests cover create, modify, delete, context, multiple hunks, empty/newline cases, long lines, and multiple file counts. An empty new file produces no unified hunk and is intentionally rejected as an unreviewable change; modifying an empty existing file to add content is accepted.

The two available successful `CalculateAgeInMinutes` publication-smoke runs each contain a saved **create** action with three additions and no removals. Their browser captures prove that a real persisted proposal is rendered, but cannot prove a saved modified-file proposal visually. A modified proposal with both additions and deletions would require an existing saved record; none was found among these two runs. The deterministic patch tests establish the parser behavior without generating a new live proposal.

## Browser verification and screenshots

The authenticated local browser used saved records for the overview, repository context, coordinator, cancelled task breakdown and Coding Agent, failed workflow, Code Changes, Diff Viewer, and Coding Stage Completed. The desktop diff is rendered across the wider center column; at 1440px the stage rail moves above an 804px central canvas, and at 1024px and 390px the page has no horizontal overflow. On mobile, the activity disclosure opens with keyboard-accessible button semantics and `aria-expanded`. The stage rail forms two rows instead of requiring horizontal scrolling. Only read-only workflow navigation was used.

Screenshots in [`screenshots/`](screenshots/) include:

- [`cancelled-task-breakdown.png`](screenshots/cancelled-task-breakdown.png) — connected task timeline and truthful cancelled state.
- [`cancelled-workflow-overview.png`](screenshots/cancelled-workflow-overview.png), [`repository-context.png`](screenshots/repository-context.png), and [`saved-coordinator.png`](screenshots/saved-coordinator.png) — saved overview, repository evidence and coordinator states.
- [`cancelled-coding-agent.png`](screenshots/cancelled-coding-agent.png) — saved task details with no Run action.
- [`persisted-workflow-failure.png`](screenshots/persisted-workflow-failure.png) — a real failed Coding stage and sanitized provider diagnostic.
- [`saved-code-changes.png`](screenshots/saved-code-changes.png), [`code-diff-desktop-full.png`](screenshots/code-diff-desktop-full.png), and [`coding-stage-completed.png`](screenshots/coding-stage-completed.png) — a real saved proposal, unified patch, and coding-only completion.
- [`code-diff-tablet.png`](screenshots/code-diff-tablet.png) and [`code-diff-mobile.png`](screenshots/code-diff-mobile.png) — responsive diff layouts.
- [`repository-context-laptop.png`](screenshots/repository-context-laptop.png) — 1440px laptop layout.

The browser did not capture a live Ready or Running Coding Agent state because the available runs were cancelled, failed or completed, and creating a new one would require new external workflow activity. The running UI uses an indeterminate indicator and saved events rather than an invented percentage. No live GitHub mutation, generated-code execution, merge, push, or deployment was performed.

## Files and checks

Section 06.1 changes: `frontend/src/features/workflow/pages/WorkflowPage.tsx`, `components/WorkflowWorkspace.tsx`, new `components/WorkflowCodeReview.tsx`, `hooks/useWorkflows.ts`, new `styles/section-06-1.css`, `utils/workflowWorkspaceState.ts`, new `utils/unifiedDiff.ts` and two Node test files; `ai/agents/coding_agent/main.py`; `backend/app/services/workflow_service.py`; focused Coding Agent and workflow API tests; this report and the Section 06 README. Earlier Section 06 files already in the working tree are preserved. There are no tracked dependency or migration changes. The original broken `backend/.venv` was not deleted or overwritten; an ignored `backend/.venv-section-06-1` was built from the repository's pinned requirements.

| Check | Result |
| --- | --- |
| Frontend production build and ESLint | Passed. Vite retains its chunk-size advisory. |
| Node workflow state/diff tests | 9 passed. |
| Isolated backend AI workflow tests | 89 passed, 4 skipped. |
| Workflow API tests on dedicated `_test` database | 22 passed, including intermediate Coding-stage persistence, ownership, dependencies and concurrent execution. |
| Browser | Saved success, cancellation and failure views inspected; desktop/tablet/mobile captures saved. |
| `git diff --check` | Passed. Git noted existing LF/CRLF working-copy warnings but no whitespace errors. |

The user should review the captured screens before Section 06.1 is accepted. The original issue #3 request response remains unavailable, and no saved modified-file proposal with real removals is available for an authenticated browser capture.

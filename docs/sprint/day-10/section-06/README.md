# Day 10, Section 06 — AI Workflow and Coding Agent redesign

The later [Task 1 functional repair](TASK_01_CODING_AGENT_FIX.md) supersedes the
earlier partial-Coding-stage `pending` behavior. It adds aggregate proposal
progress, clarification/adequacy guards, safe persisted diagnostics, and a real
Git deletion-patch correction. The original visual correction report remains a
historical record of that earlier pass.

Section 06 provides a run-oriented execution workspace. The user's visual review rejected the first pass; [the Section 06.1 correction report](SECTION_06_1_CORRECTION_REPORT.md) records the eight-screen target comparison, corrections, failure investigation, browser captures, and remaining limits. The revised layout is awaiting the user's visual approval.

## Implemented

- Added compact workflow identity/status controls plus three-column desktop structure: stage rail, selected stage, and persisted activity.
- Added nine URL-addressable read-only views covering the eight required target states plus repository understanding.
- Added direct task and file selection for Coding Agent and diff review without rerunning agents.
- Added an automatic current-state resolver and an explicit inspection banner with **Return to Current Stage**.
- Redesigned task coordination, authorized file scope, code-change list, multi-file diff viewer, coding completion and failure recovery.
- Kept task execution behind the existing backend checks. The UI eligibility check is explanatory only; it does not replace authorization.
- Kept post-coding impact/testing/review/documentation as an explicit handoff. Coding completion is not described as full lifecycle completion.
- Fixed selected-run polling and mutation cache updates so a `runId` route refreshes while its stage or task is active.
- Added desktop, intermediate and mobile layout rules plus reduced-motion behavior.
- Section 06.1 widened the central workspace and activity rail, added a connected runtime-task timeline, clarified cancelled and failed states, and replaced the production diff viewer with a line-numbered parser of saved unified patches. Tablet and mobile activity history is an expandable control.
- Section 06.1 fixed Coding-stage persistence for a successful task when later tasks still remain, and fixed malformed unified patches for files without a final newline.

No backend schema, migration, dependency, route, publication gate or GitHub mutation was added for Section 06.1.

## Target-reference decisions

The eight images under `06_Workflow_Coding/target_screens` were inspected. Their hierarchy, compact stage rail, dark blue execution surfaces, activity rail, task cards, changed-file navigator and diff presentation informed the implementation. Unsupported target content was deliberately excluded: no fabricated percentages, token counts, terminal commands, live logs, test success, security scan success or one-click PR creation appears.

## Verification

| Check | Result |
| --- | --- |
| Frontend production build | Passed: `npm.cmd run build`; 2,047 modules transformed. Vite reports the existing bundle-size advisory. |
| Frontend ESLint | Passed: `npm.cmd run lint`. |
| Frontend automated tests | Nine deterministic Node tests cover saved-view selection and unified diff parsing. |
| Backend workflow API regression | Passed: 22 API tests on the dedicated test database using `backend/.venv-section-06-1`. The original `backend/.venv` was left untouched. |
| Backend isolated AI workflow tests | Passed: 89 tests, 4 skipped. |
| Authenticated browser check | Verified saved cancelled, completed and failed runs, a saved create-file diff, and no page-level overflow at tablet and mobile widths. Screenshots are in `screenshots/`. |
| Provider/GitHub writes | Not run. Browser verification used saved records and read-only view navigation. |

## Browser evidence and remaining visual coverage

The authenticated in-app browser used existing persisted runs. The completed publication-smoke runs contain only a created Markdown file; there was no saved modified-file proposal with both additions and removals to capture without a new AI run. Deterministic parser and backend tests verify modifications, deletions, context, multiple hunks, and missing-final-newline behavior. No Gemini call was made for visual verification. A separate historical AIExpenseTracker run contains a persisted branch-creation failure and later provider 503; the user's cancelled CalculateAgeInMinutes run has no saved Coding Agent failure, so its red request banner was stale client state. See the correction report for evidence and limits.

## Files

- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/components/WorkflowWorkspace.tsx`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`
- `frontend/src/features/workflow/hooks/useWorkflows.ts`
- `frontend/src/features/workflow/styles/section-06.css`
- `docs/sprint/day-10/section-06/*`

Section 07 has not started. The branch remains `codex/day-10-ui-redesign`; nothing was merged, pushed or deployed.


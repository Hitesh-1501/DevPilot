# Section 06 Final Fix 07 — Coding Scope Resolution and Activity History

## Result

**PASS for deterministic scope resolution, approval binding, persisted Coding Agent inputs, and Activity History component behavior.** A live GitHub or Gemini execution was intentionally not performed. The browser screenshot pass is recorded as unavailable below.

## Root cause

The Engineering Planner saved the AI candidate `MainActivity.kt`, while GitHub repository understanding used the real tree path such as `app/src/main/java/.../MainActivity.kt`. Task Breakdown gave the approved plan candidate precedence and compared it literally with repository paths. A basename therefore was not guaranteed to be fetched and could not be associated with trusted original content. The Coordinator correctly produced `TASK_SCOPE_UNVERIFIED`, but its diagnostic did not preserve enough path-resolution evidence to offer a safe correction.

This was a data-flow defect rather than a visual warning defect:

1. the planner contract stored candidate paths;
2. repository analysis did not resolve candidate basenames against the complete bounded tree;
3. task snapshots preserved the unresolved basename;
4. Coding Agent validation rejected the candidate because no trusted original existed at that exact path.

## Fixes

### Repository-backed path resolution

- Added a bounded path resolver with explicit `exact`, `unique_basename`, `ambiguous`, `missing`, `invalid`, and `unavailable` results.
- Exact paths remain unchanged.
- A case-sensitive basename with exactly one match records the full path and supporting match.
- Multiple matches remain blocked and expose only the actual saved-tree choices.
- Missing and invalid paths remain blocked with a specific diagnostic.
- Plan candidates and task candidates retain their provenance. No guessed path becomes repository verified.
- Repository Understanding fetches the trusted content for exact and uniquely matched candidates within the existing 12-file and content limits.
- Resolution evidence is persisted into each workflow task and included in the immutable task snapshot digest.

### Immutable correction and renewed approval

- Added `POST /api/v1/workflows/{run_id}/scope-revision`.
- The endpoint uses only path evidence saved on the pinned workflow run. It does not call Gemini or GitHub.
- A unique match can create a corrected append-only plan version after the explicit user action.
- An ambiguous match requires the user to select one path from the saved match set. Arbitrary paths are rejected.
- Missing, invalid, inconsistent, stale, or unavailable evidence cannot create a correction.
- The old approved plan and old workflow snapshot remain unchanged and readable.
- The corrected plan starts at `awaiting_approval`. Workflow start is rejected until that new version is approved.
- After approval, the new workflow binds to the corrected plan ID and full path; Repository Understanding obtains trusted original content before Coding Agent execution.

### Coordinator and Coding Agent UX

- Added specific error codes and messages for unique matches requiring a new approval, ambiguous matches, and missing paths.
- Coding Agent now displays the requested path, resolved path or candidate matches, and the exact next permitted action.
- Duplicate basenames show a required full-path selector.
- The correction action is disabled while pending and navigates to the new plan review page after persistence.
- Opening a task still does not execute an agent.

### Activity History

- Summary items are built from persisted values only. A single value occupies the full row; no empty second column is rendered.
- Current task/status and completed task count appear only when those saved values exist.
- Events are sorted by persisted sequence newest first and retain real agent, task, stage, status, and timestamp values.
- Long messages wrap and can expand without clipping.
- The event list scrolls independently inside a bounded desktop panel.
- At tablet width the panel moves into the second layout column with a bounded height. At mobile width it becomes a collapsible full-width panel with a bounded event list.
- Zero-event, one-event, many-event, missing-summary, and long-message fixtures are covered by deterministic rendering tests.

## Files changed for Fix 07

### AI and backend

- `ai/tools/path_resolution.py`
- `ai/agents/engineering_planner/schemas.py`
- `ai/agents/engineering_planner/scope_resolution.py`
- `ai/agents/engineering_planner/validation.py`
- `ai/agents/repository_analyzer/main.py`
- `ai/agents/task_breakdown/main.py`
- `ai/graph/state.py`
- `ai/memory/context_manager.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/schemas/workflow.py`
- `backend/app/services/coding_diagnostics.py`
- `backend/app/services/engineering_plan_service.py`
- `backend/app/services/workflow_service.py`

### Frontend

- `frontend/src/features/issues/api/engineeringPlanApi.ts`
- `frontend/src/features/issues/pages/EngineeringPlanPage.tsx`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/hooks/useWorkflows.ts`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/components/WorkflowCoding.tsx`
- `frontend/src/features/workflow/components/WorkflowWorkspace.tsx`
- `frontend/src/features/workflow/styles/workflow-coding.css`
- `frontend/src/features/workflow/styles/workflow-workspace.css`
- `frontend/qa/workflow-task4.tsx`

### Tests

- `backend/app/tests/ai/agents/engineering_planner/test_scope_resolution.py`
- `backend/app/tests/ai/workflow/test_repository_analyzer.py`
- `backend/app/tests/api/test_workflows_api.py`
- `frontend/src/features/workflow/utils/workflowRendering.test.mjs`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs`

## Verification

- `python -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q`
  - **222 passed, 4 skipped**; skips are existing optional cases. Seven dependency deprecation warnings were reported.
- Selected workflow API tests covering unique basename evidence, append-only scope revision, renewed approval, ambiguous selection, snapshot binding, and trusted unified diff:
  - **5 passed, 46 deselected**.
- `python -m pytest backend/app/tests/api/test_engineering_plan.py -q`
  - **14 passed**.
- `node --test src/features/workflow/utils/workflowWorkspaceState.test.mjs src/features/workflow/utils/workflowRendering.test.mjs`
  - **55 passed**.
- `npm.cmd run build`
  - **passed**. Vite retained its existing warning for a JavaScript chunk over 500 kB.
- `npm.cmd run lint`
  - **passed**.
- `git diff --check`
  - **passed**; Git reported only Windows LF-to-CRLF working-copy notices.

The browser fixture server started successfully, but the in-app browser could not reach the local Vite server and returned `ERR_CONNECTION_TIMED_OUT`. A subsequent native Chrome inspection was stopped by the Computer Use policy because it could not determine the current browser URL with sufficient confidence. No screenshots are claimed. Responsive behavior was verified through the production build, the 55 deterministic rendering/state checks, and the explicit 1199px/760px layout rules; visual screenshot verification remains pending in a browser that can access the local fixture.

## Remaining limitations

- A corrected scope is derived from the repository tree saved on a workflow run. If the tree evidence is unavailable or stale, the user must run a new approved plan/workflow rather than bypass the evidence gate.
- A unique basename is case-sensitive. Case-insensitive or fuzzy matching is intentionally not used because it could authorize the wrong file.
- The deterministic tests prove trusted-original and unified-patch persistence. No live Gemini request, GitHub write, compilation, publication, push, or merge was performed.
- Real 1440px, 1024px, and 390px screenshots remain pending because the available browser automation could not safely access the local fixture in this run.

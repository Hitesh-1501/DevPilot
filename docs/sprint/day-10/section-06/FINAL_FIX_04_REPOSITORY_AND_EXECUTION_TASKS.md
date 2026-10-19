# Section 6 Final Fix 04 — Repository Understanding & Execution Tasks

Date: 19 October 2026

## Outcome

Repository Understanding, Task Breakdown, Coordinator Execution and Task Detail now use one consistent view of the exact saved workflow run. The UI exposes the pinned source revision and separates repository evidence from AI interpretation. Task readiness, counts and next actions are derived from persisted task state, dependencies, diagnostics and authorized scope.

No agent starts when a user opens a stage or inspects a task. Existing engineering-plan approval and separate GitHub publication approval remain unchanged.

## Root causes and fixes

### Repository Understanding provenance

The existing card labelled an AI-generated repository summary as `AI-verified`. That combined two different facts: source files had been fetched at a pinned revision, while relevance, roles, summaries, relationships and confidence remained model findings.

The workflow response now exposes the already persisted `source_revision`. The card displays:

- the pinned revision from the saved run;
- the number of repository files read;
- whether analysis used saved AI output or a structure-only heuristic;
- per-file `Content read` or `Path candidate` evidence status; and
- explicit `Saved AI finding` labels and an evidence-boundary explanation.

No repository behavior is described as verified merely because a model returned it.

### Task readiness and Coordinator totals

Coordinator totals and task cards previously used separate presentation conditions. A task could therefore be described differently in the queue and summary.

`taskExecutionState` now assigns each task one mutually exclusive display state:

- Completed
- Executing
- Ready now
- Waiting on dependencies
- Blocked
- Failed
- Cancelled

`executionCounts`, Coordinator summary cards and Task Breakdown all use that classification. Completed and failed task history remains visible when a run is cancelled; outstanding tasks are cancelled and no longer counted as executable.

The classification preserves backend rules: task execution still requires the saved approved run, completed prerequisites, a supported executor, verified existing-file evidence or explicit create authorization, and no blocking diagnostic or clarification requirement.

### Task Breakdown and Task Detail

Task cards are ordered by persisted `order` and now show saved task ID, category, priority, complexity, dependencies, scope provenance and current readiness. Each `Inspect task` button has a stable task-specific accessible label.

Task Detail continues to use the URL-backed `runId` and `task` selectors. It now presents:

- saved description;
- saved expected outcome/acceptance text;
- authorized and verified/unverified file scope;
- every prerequisite and its saved status; and
- the next permitted action derived from the run and task state.

Opening Task Detail remains read-only. Coding or inspection starts only from the explicit action button and is revalidated by the backend.

## Files changed for Fix 04

- `backend/app/schemas/workflow.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/tests/api/test_workflows_api.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/RepositoryUnderstandingCard.tsx`
- `frontend/src/features/workflow/components/WorkflowWorkspace.tsx`
- `frontend/src/features/workflow/components/WorkflowCoding.tsx`
- `frontend/src/features/workflow/styles/workflow-workspace.css`
- `frontend/src/features/workflow/styles/workflow-coding.css`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs`
- `frontend/src/features/workflow/utils/workflowRendering.test.mjs`
- `frontend/qa/workflowFixtures.ts`
- `frontend/qa/workflow-task4.tsx`
- `frontend/qa/README.md`
- `docs/sprint/day-10/section-06/FINAL_FIX_04_REPOSITORY_AND_EXECUTION_TASKS.md`

No dependencies were added or upgraded. Existing uncommitted Final Fix 03 changes were preserved.

## Verification

### Frontend

- `node --experimental-strip-types --test src/features/workflow/utils/*.test.mjs` — 61 passed.
- `npm.cmd run build` — passed. Vite retained its existing large-chunk advisory.
- `npm.cmd run lint` — passed.
- `node_modules\\.bin\\tsc.cmd -p qa\\tsconfig.json --noEmit` — passed.

The frontend regression coverage includes multi-step dependencies, mutually exclusive Coordinator counts, blocked and unverified scope, completed/failed state retention after cancellation, task-specific navigation parameters, saved acceptance data, next permitted actions, repository provenance labels, historical views and absence of automatic execution.

### Backend

The repository virtual environment contains an incomplete `pytest` package, so the installed system pytest executable was used with the project's existing environment and dedicated PostgreSQL test database.

- Start/read-back test with pinned source revision — 1 passed, 44 deselected.
- Evidence, dependency/ownership rejection, inspection review, history/list and cancellation group — 4 passed, 41 deselected.

Seven existing Pydantic `ForwardRef` deprecation warnings were reported. No test failed.

### Source audit

- `git diff --check` — passed; Git emitted only existing Windows line-ending conversion notices.
- No Gemini request, GitHub write, generated-code execution, publication, commit, push, merge or deployment occurred.

## Browser evidence

The deterministic fixture was updated to render the production Repository Understanding and task components with a pinned revision, content-read evidence, dependent tasks, saved acceptance text and no live services.

Browser-specific control was unavailable in the Codex browser inventory. The installed Chrome and Edge executables also exited without producing headless screenshots or DOM output in this environment. Because no trustworthy rendered artifact was returned, no screenshot is claimed for Fix 04. The responsive CSS is covered by the existing production build and the fixture remains available at:

- `/qa/workflow-task4.html?view=repository`
- `/qa/workflow-task4.html?view=tasks`
- `/qa/workflow-task4.html?view=coding&task=T3`

The Fix 03 desktop/mobile screenshots remain valid evidence for the shared three-column shell, connected execution rail and responsive Activity History, but they are not presented as Fix 04 screenshots.

## Remaining limitations

- The saved plan/task contract exposes one `expected_outcome` string rather than a separate acceptance-criteria array. The UI displays that saved value honestly and does not invent additional criteria.
- Per-file repository evidence is inferred from the repository-understanding contract's `analysis_mode=ai`, `files_read` count and relevant-file records. The API does not currently store an individual fetch receipt for each relevant file.
- Existing historical runs created before source revision persistence may display `Not recorded`.
- Visual screenshot capture should be repeated on a host where localhost browser control or headless Chromium output is available.

No commit, push, merge, publication or deployment was performed.

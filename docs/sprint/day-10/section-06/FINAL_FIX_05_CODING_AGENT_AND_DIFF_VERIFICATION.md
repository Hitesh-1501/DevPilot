# Final Fix 05 — Coding Agent and Diff Verification

Date: 2026-10-19  
Branch: `codex/day-10-ui-redesign`

## Scope and safety boundary

This correction inspected the production Coding Agent, workflow execution service, persisted task/run contracts, workflow UI state derivation, unified-diff renderer, Section 06 reports and target screens. It preserves plan approval, pinned-revision verification, authorized file scope, dependency gates, separate publication approval and historical runs.

No live Gemini request, GitHub read/write, generated-code execution, publication, commit, push, merge or deployment was performed. Verification used deterministic LLM and repository fixtures plus the guarded workflow API test database.

## Root causes and fixes

### 1. Unrelated proposals could enter a task baseline

The workflow service previously overlaid every completed proposal that appeared before the selected task in display order. That was broader than the saved dependency graph: a completed independent task could silently change another task's trusted original when both referenced the same path.

Execution now computes the selected task's exact transitive prerequisite set. Only completed prerequisite proposals may overlay content fetched at the pinned revision. This retains the intended virtual baseline for direct and transitive dependent tasks, including a file created by an earlier dependency, without modifying GitHub. Unrelated proposals remain task-specific and do not become implicit input.

Regression coverage proves both sides:

- a dependent task receives its prerequisite's exact validated proposed content;
- a dependent task can modify a file created by its prerequisite;
- a completed independent task does not replace another task's pinned source baseline;
- refreshed API data preserves the task-specific original content and unified patch.

### 2. Retryable failures looked terminal

The backend already saved a structured `retryable` diagnostic and the Coding Agent action could retry it, but task badges still said only `Failed`. Retryable failures now display `Retryable failure` in task queues and task detail while retaining the persisted failed state, red semantic tone and failed coordinator count. Non-retryable failures remain `Failed`; blocked/clarification states remain separate and cannot execute.

## Existing behavior re-verified

The audit confirmed the existing implementation already enforces and persists:

- exact approved plan/run/task identity and immutable task snapshot digest;
- atomic task claims, duplicate execution protection and dependency eligibility;
- pinned 40-character source revision and independently fetched trusted originals;
- verified existing paths and explicitly authorized creates only;
- protected path, traversal, task identity, duplicate path and total-context validation;
- substantive implementation checks that reject comment-only, whitespace-only, irrelevant and inconsistent proposals;
- Kotlin, XML, TypeScript and Python proposal contracts, including multi-file results;
- server-derived original/proposed content and unified patches;
- create, modify and delete actions, `/dev/null` headers, additions, removals, context and line numbers;
- persisted validation diagnostics, model name, source revision, validated files, warnings, human-review status and `tests: not_run`;
- failed, blocked, cancelled and retryable diagnostics across API read-back;
- code proposals remain review artifacts and never imply compilation, test success or publication approval.

The diff viewer continues to parse the literal saved unified patch, color additions green and removals red, retain old/new line numbers across hunks, navigate by task/file identity, and reject structurally inconsistent saved patches from totals/copy actions. No Diff Viewer redesign was needed.

## Changed files

- `backend/app/services/workflow_service.py`
  - derive virtual proposal baselines from the transitive dependency graph instead of task order;
- `backend/app/tests/api/test_workflows_api.py`
  - add API/database regression coverage for an unrelated completed proposal sharing the same path;
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`
  - expose retryable failure truth in saved task labels;
- `frontend/src/features/workflow/components/WorkflowWorkspace.tsx`
  - show retryable failure in Task Breakdown and Coordinator task rows;
- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs`
  - verify retryability changes the label without changing the failed execution category;
- `frontend/src/features/workflow/utils/workflowRendering.test.mjs`
  - verify failed Coding Agent detail exposes both retryability and the retry action;
- this report.

No dependency, migration, route, response contract or persisted enum changed.

## Deterministic execution evidence

The workflow API suite exercised a newly approved saved plan through start, repository understanding, task breakdown, coordinator state, coding execution, persistence and refresh using a deterministic provider and fake pinned repository source. It verified:

- validated multi-file Kotlin modify/delete proposals with real removed and added lines;
- create/modify/delete read-back;
- direct dependency baselines and files created by prerequisites;
- the new unrelated-task isolation regression;
- invalid/tampered patches and task snapshots;
- provider failure diagnostics and retry behavior;
- duplicate requests, wrong task/owner, unverified scope and cancelled runs.

This is bounded end-to-end service/API/database evidence. It is not a live-provider or live-GitHub run.

## Verification results

| Check | Result |
| --- | --- |
| Workflow state, rendering and unified-diff tests | **58 passed** |
| AI contract/validator suite (`backend/app/tests/ai`, database conftest excluded) | **215 passed, 4 skipped** |
| Workflow API suite on the guarded test database | **46 passed** |
| Frontend production build | **Passed** |
| Frontend ESLint | **Passed** |
| QA fixture TypeScript check | **Passed** |
| `git diff --check` | **Passed**; Git only reported configured LF→CRLF working-tree notices |

The four skipped AI cases are optional controlled Docker execution tests. Seven existing Pydantic `ForwardRef` deprecation warnings remain. Vite retains the existing advisory for the JavaScript chunk over 500 kB. The first sandboxed AI run stalled while acquiring Windows temporary-file access and was interrupted; the approved outside-sandbox rerun completed successfully in 7.34 seconds.

## Visual evidence

The changed badge is covered by production-component renderer tests. Coding and diff layout were intentionally left unchanged after comparison with `coding_agent_execution.png`, `code_changes.png` and `code_diff_viewer.png`.

Existing deterministic screenshots of those same production components remain applicable:

- [Coding Agent desktop](screenshots/task-05-coding-fixture-desktop.jpg)
- [Code Changes desktop](screenshots/task-05-changes-fixture-desktop.jpg)
- [Unified Diff desktop](screenshots/task-05-diff-fixture-desktop.jpg)
- [Unified Diff tablet](screenshots/task-05-diff-fixture-tablet.jpg)
- [Unified Diff mobile](screenshots/task-05-diff-fixture-mobile.jpg)

A fresh Windows browser capture was attempted against the deterministic, no-network fixture. Computer Use stopped before interaction because it could not establish the active Chrome URL with enough confidence. No screenshot or browser interaction is represented as completed for Fix 05.

## Remaining limitations

- Live Gemini generation quality remains unverified for this fix because the user did not authorize provider usage.
- No live GitHub repository was read or changed.
- Kotlin/Android, TypeScript or Python generated output was not compiled or executed; `tests: not_run` remains truthful.
- Independent tasks that target the same file retain independent pinned baselines. They require an explicit dependency when later work must build on an earlier proposal, and human review must resolve overlapping independent proposals before publication.
- Structural and acceptance validation provide strong lower bounds but cannot prove behavioral correctness. Human review and approved isolated tests remain required.

No commits or pushes were created.

# Section 06 Task 2 — Start workflow and task handling

Verified 15 October 2026 on `codex/day-10-ui-redesign`. Task 1 behavior and publication protections are preserved. No merge, push, deployment, dependency change or live Gemini generation was performed.

## Start screen comparison

Reference inspected: `C:/Users/Asus/Documents/DevPilotAI_resouces/06_Workflow_Coding/target_screens/Ai_workflow_overview.png` (the actual filename, without the brief's `01_` prefix). Also inspected `current_design/starting_ai_workflow.png` and `DESIGN_NOTES.md`.

Before: an oversized centered card with little plan context. After: a purple-bordered, two-column plan summary and primary action; a connected stage preview beside the approved task snapshot; concise execution rules beneath. The existing shell is reused. The issue title, repository, branch, plan summary, priority, dependency IDs and task count come from saved application data. Estimated durations, confidence, fabricated activity and pre-start repository file counts from the mockup are deliberately omitted where no supported data exists.

The stage preview distinguishes automatic preparation from explicit task actions, testing/review and publication approval. It does not represent completed stages. Terminal runs expose **Prepare new workflow**, which opens the preview without starting anything. The actual start action uses the existing POST `/workflows` endpoint and navigates to its returned saved run ID, including a saved failure. Opening/reloading the preview performs reads only.

Browser verification used the real saved CalculateAgeInMinutes issue #3 and its three-task approved plan. Start was not clicked against development data because that could consume Gemini credits. Start behavior was exercised through deterministic API integration tests instead.

![Updated start screen](screenshots/task-02-start-desktop.png)

[Mobile screenshot](screenshots/task-02-start-mobile.png): 390px viewport, document width and content width both 390px. The summary, stages, tasks and execution rules stack without horizontal overflow. Keyboard-focus styling is supplied for launch actions; native buttons retain semantic keyboard activation. No animation was added.

## Duplicate starts and errors

A transaction-scoped engineering-plan row lock serializes concurrent starts before checking for an open run. An optional UUID `request_id` on the existing start request is persisted as `context.start_request_id`. Repeating that request returns its original saved run, including failures, without another provider call. No table/column changes are needed because workflow context is already JSONB.

The frontend prevents same-render double-clicks, retains the request ID through an interrupted request in session storage, and clears it after a response is received. Reload alone never starts a workflow. If browser storage is disabled, in-memory deduplication remains available, but an interrupted failed request cannot retain its ID across a reload. Existing open-run reuse still applies. Explicitly starting again after a recorded terminal result is a new user action.

Plan errors are no longer silently converted into “no plan”; only a genuine 404 means no saved plan. Start and context errors show supported API error messages and retry controls.

## Non-code lifecycle and contracts

The planner has no existing typed execution-method/acceptance-criteria fields. Previously Task Breakdown assigned every approved task to `coding_agent`; Coordinator dispatched all ready tasks; the Coding Agent correctly rejected inspection under Task 1's guard. That produced `NON_CODE_TASK_UNSUPPORTED` for the real “Review existing Kotlin codebase and layout structure” task.

Execution method is now conservatively derived from the exact approved title, without editing the approved plan:

| Intent | Execution |
| --- | --- |
| Repository/codebase/source/layout structure inspection | `repository_inspection` |
| Requirements/specification/wireframe gathering, or ambiguous research | `clarification` |
| Implementation, testing-file or documentation-file change | Existing Coding Agent, with all existing guards |

Coordinator schedules supported methods only. Clarification tasks are persisted pending with a non-retryable blocking diagnostic. They do not call the Coding Agent or unlock dependents. Missing specifications require an explicit revised plan and approval; there is no endpoint that fabricates specifications or silently rewrites approved scope. Planner guidance now keeps inspection and clarification separate from implementation.

Inspection execution reuses only scoped files present in saved `verified_file_contents`, saved Repository Understanding observations, and a valid pinned SHA. No GitHub mutation, branch operation, new Gemini request, code change or executable test occurs. Missing evidence blocks the task. This is reuse of existing observations, not a fresh comprehensive code audit.

The optional, validated `findings_artifact` is persisted inside the existing task JSONB and returned by the Workflow API. It records task ID, plan ID, pinned SHA, bounded findings, provenance, limitations, review state and review timestamp. Observations are labeled **saved AI inference**; fetching content at a pinned revision does not verify the behavioral claim. Findings remain `review_required`; dependencies stay blocked.

New POST `/workflows/{run_id}/tasks/{task_id}/review-findings` requires the authenticated owner, current approved plan, eligible run, matching task, satisfied dependencies and matching artifact plan/task/SHA. Only explicit human acknowledgement completes the inspection and unlocks dependents. Duplicate review, wrong owner, cancelled run and mismatched revision are rejected. Existing `NON_CODE_TASK_UNSUPPORTED` inspection tasks can use this executor without changing approved intent or scope. Historical completed proposals are not rewritten.

No migration is needed: optional response fields and task/context JSONB extend the existing storage contract. No competing persistence layer was added.

## Coding quality and verification meaning

The existing bounded prompt already supplied scoped fetched content, pinned SHA, relationships, repository language/frameworks and approved task details. This correction adds explicit objective/acceptance-behavior instructions, prerequisite IDs and Kotlin lifecycle/binding/resource/convention guidance. The service now actually includes bounded issue body context in graph state; it was previously omitted despite prompt support. Reported issue text remains untrusted context and cannot expand approved scope.

Task 1 rejection guards remain: comment/docstring-only, formatting-only, documentation substitutes for functional implementation, missing/unrelated requirement citations, untrusted baselines, inconsistent patches and unsupported test claims. Kotlin/Java package/import changes alone now also fail the substantive-change guard.

New coding results persist separate `verification` fields: proposal generated; patch validated; implementation acceptance **review_required**; tests **not_run**; human review **pending**. The task's existing `completed` value means proposal preparation completed, not that the application requirement is proved correct. Completion text now says task preparation is complete and retains the implementation-review qualification. An inspection-only completion does not claim a code proposal exists or offer publication of nonexistent changes.

These checks are lower bounds, not semantic proof. An AI rationale cannot independently establish implementation correctness. Proposed functionality requires human review and, where applicable, controlled tests. No Kotlin compiler/Android execution or live Gemini Kotlin implementation was verified in this task.

## Unified diff verification

New patches continue to be derived from fetched original content at the pinned SHA (plus validated preceding task proposals), not model-supplied originals. The renderer uses the saved patch, separate old/new line numbers, additions, removals and context. File selection now associates the displayed file with its owning task even when the current task has no proposal.

Read-only browser inspection of the actual historical AIExpenseTracker issue #4 run `56b0561d-3fb2-4597-8b58-2eeeee784afa` displayed five persisted Kotlin files. Some historical “modify” patches are additions-only (for example +93/−0), so this viewer cannot invent removed code or establish their historical trusted baselines. The previous unconditional “validated when saved” claim is removed for records without validation metadata. No historical patch or development workflow was repaired in place.

Deterministic verification includes:

- Git `apply --check` and actual application in disposable fixtures for create, modify, delete, missing-final-newline, multiple hunks and meaningful Kotlin validation/conversion replacement with removed code. Fixture contents are never executed.
- A PostgreSQL/API read-back test for a two-file Kotlin proposal: negative-day validation, days-to-minutes conversion, removed unused line and deleted obsolete helper. It asserts fetched originals, removal/addition patch lines, `/dev/null` deletion and persisted verification states. This is explicitly deterministic, not live Gemini output.
- Frontend parser tests for original/new line numbers, context, additions/removals, multi-file counts, missing patch and Kotlin replacements/deletions. Existing green/red diff styles are reused; no diff-screen visual redesign was undertaken.

## Final verification

| Check | Actual result |
| --- | --- |
| Isolated AI suite, `app/tests/ai --confcutdir=app/tests/ai -q` | **201 passed, 4 skipped** |
| Workflow + publication API integration suites | **50 passed** |
| Frontend workflow utility tests | **18 passed** |
| `npm.cmd run build` | Passed; existing >500 KB chunk advisory |
| `npm.cmd run lint` | Passed |
| `git diff --check` | Passed; Git LF/CRLF notices only |

The API suite uses the guarded dedicated `*_test` database and isolated test Redis. The four skips are optional Docker isolation cases, not Kotlin execution successes. Existing Python/Pydantic deprecation warnings remain. No live Gemini request was made to populate visual examples. Ownership, approval, task dependencies, scope, pinned revision, publication gating and deterministic fixtures remain covered. There are no new dependencies.

## Files changed

AI: `ai/agents/task_breakdown/execution.py`, `findings.py`, `main.py`; `ai/agents/coordinator/main.py`; `ai/agents/coding_agent/acceptance.py`; `ai/graph/devpilot_graph.py`; `ai/prompts/coding_agent.py`, `engineering_plan.py`.

Backend: `backend/app/api/v1/workflows.py`; `backend/app/repositories/workflow_repository.py`; `backend/app/schemas/workflow.py`; `backend/app/services/workflow_service.py`.

Frontend: `frontend/src/features/workflow/components/WorkflowStart.tsx`, `WorkflowWorkspace.tsx`, `WorkflowCodeReview.tsx`; `pages/WorkflowPage.tsx`; `hooks/useWorkflows.ts`; `api/workflowApi.ts`; `styles/workflow-start.css`; `utils/workflowWorkspaceState.ts`.

Tests: `backend/app/tests/ai/workflow/test_task_execution_methods.py`, `test_coding_acceptance.py`, `test_git_patch_roundtrip.py`; `backend/app/tests/api/test_workflows_api.py`; `frontend/src/features/workflow/utils/unifiedDiff.test.mjs`, `workflowWorkspaceState.test.mjs`.

Documentation/artifacts: this report and `screenshots/task-02-start-desktop.png`, `screenshots/task-02-start-mobile.png`.

## Stop point

Task 2 is ready for visual review. Coordinator, Coding Agent execution and other Section 06 screens have not been visually redesigned; only required functional controls, state explanations and historical-diff wording changed. Await approval of the new Start AI Workflow screen before further visual work. No commit, push, merge or deployment was performed.

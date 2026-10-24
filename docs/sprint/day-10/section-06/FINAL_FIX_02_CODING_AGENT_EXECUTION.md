# DevPilot — Section 6, Final Fix 02: Coding Agent Execution

Date: 17 October 2026  
Branch: `codex/day-10-ui-redesign`  
Publication status: no commit, push, merge, pull request or GitHub publication was performed.

## Scope

This correction covers Coding Agent execution behavior and the truthful presentation of its persisted results. It preserves the approved-plan and publication approval gates, the pinned repository revision, per-task execution, existing workflow history and the API Router → Service → Repository → SQLAlchemy architecture.

## Root causes

1. The approved task scope allowed up to 12 files, but Task Breakdown silently truncated task file candidates to five. A valid multi-file implementation could therefore omit approved files without reporting the loss.
2. Workflow start replaced a task's declared file scope with whichever candidates happened to exist in the repository-understanding excerpts. Missing evidence was silently removed, which could make the saved executable task differ from the approved task.
3. A later dependency could not modify a file created by an earlier completed task. The executor tried to fetch that path from the pinned source revision, where the file correctly did not exist, instead of using the earlier validated proposal as the in-run baseline.
4. The run did not store a fingerprint of the immutable executable task snapshot. A database-side change to task identity, dependencies or authorized scope could not be distinguished from the exact task snapshot approved at workflow start.
5. Persisted verification data only contained broad string flags. It did not record the pinned revision, model, validated paths, validation warnings or task-snapshot fingerprint needed to audit a saved proposal after refresh.
6. Supported syntax checks parsed Python and JSON but did not parse XML, leaving malformed Android/layout XML to later review.
7. When repository evidence could not verify a planned existing file, coordinator state could still point at that task as current. That produced contradictory ready/current and blocked task states.

## Actual fixes

### Exact task and file-scope binding

- Task Breakdown now preserves as many as 12 approved files, matching the Coding Agent bound. A task that authorizes more than 12 files fails explicitly and must be split into smaller dependency-ordered tasks; files are never silently discarded.
- Workflow start preserves the complete declared task scope. Existing files without persisted repository evidence receive `TASK_SCOPE_UNVERIFIED`, remain pending and blocked, and are not dispatched. Explicitly approved create paths remain eligible.
- The coordinator recomputes the next eligible task after persisted-evidence validation. If none is eligible, `current_task_id` is cleared and a persisted blocked coordinator event explains the repair required.
- Every new run stores a SHA-256 fingerprint of immutable executable inputs: task identity, description, type, priority, dependencies, complexity, ordered file scope, verification flag, authorized creates, expected outcome and order.
- Each execution request compares the stored fingerprint with the saved task snapshot under the existing row lock. A mismatch returns `WORKFLOW_TASK_SNAPSHOT_INVALID`, saves a safe blocked diagnostic and does not call the model.
- Existing runs created before this fingerprint was introduced remain readable and use the existing legacy compatibility behavior.

### Dependency-correct execution

- Dependency completion is still checked before claiming a task.
- Completed earlier proposals are applied in task order as the in-memory baseline for later tasks.
- A file created by a completed prerequisite can be modified by a dependent task without fetching a nonexistent version from the pinned source revision.
- A prior delete removes the file from the baseline. A prior create becomes an existing trusted baseline for the dependent task, so it cannot be recreated accidentally.
- These overlays affect only the current execution context. The immutable approved task snapshot and pinned source revision remain unchanged.

### Proposal quality and validation

- Existing functional acceptance rules continue to reject empty, whitespace-only, comment-only, import-only, irrelevant and unsupported-test-claim proposals for Kotlin, XML, Python and TypeScript source tasks.
- XML proposal content is now parsed before a proposal is accepted. Malformed XML is rejected with `PATCH_VALIDATION_FAILED`.
- The server remains the authority for original content and unified patches. Added and removed lines are derived from trusted baselines rather than accepted from model output.
- Non-code/requirements tasks continue through the findings/clarification path and are not converted into fake source changes.

### Persisted results and execution UX

- Successful tasks persist the proposal, trusted original/proposed content, unified patches, branch metadata and structured verification evidence.
- Verification now records the pinned source revision, task snapshot fingerprint, model name, validated files and validation warnings, in addition to proposal/patch/review/test state.
- The Coding Agent result view exposes validated file count, model, pinned revision and validation warnings after refresh.
- Existing mutation locking, dependency checks and disabled execution controls continue to prevent duplicate task executions.

## Fix 02 files changed

- `ai/agents/coding_agent/validator.py`
- `ai/agents/task_breakdown/main.py`
- `ai/memory/context_manager.py`
- `backend/app/schemas/workflow.py`
- `backend/app/services/coding_diagnostics.py`
- `backend/app/services/workflow_service.py`
- `backend/app/tests/ai/workflow/test_agents.py`
- `backend/app/tests/ai/workflow/test_patch_validator.py`
- `backend/app/tests/api/test_workflows_api.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/WorkflowCoding.tsx`
- `docs/sprint/day-10/section-06/FINAL_FIX_02_CODING_AGENT_EXECUTION.md`

The checkout also contains earlier uncommitted Section 05/06, Task 5A and Final Fix 01 work. Those changes were preserved and were not reverted or represented as new Fix 02 work.

## Regression coverage

New and updated tests prove:

- twelve approved file candidates are preserved and larger scopes fail explicitly;
- malformed XML is rejected;
- an implementation task cannot start from unverified existing-file scope;
- coordinator current-task state is cleared when all implementation tasks are blocked;
- a dependent task can modify a file created by its completed prerequisite;
- the second task receives the exact first-task proposed content as its trusted original;
- the dependent unified patch contains real removed and added lines;
- tampering with saved task dependencies/scope is rejected before any provider call;
- Kotlin multi-file modify/delete proposals persist trusted originals, proposed content, patches and structured verification evidence;
- provider failures remain persisted, safe and retryable where appropriate;
- task dependency, ownership, task identity and duplicate-execution protections remain enforced.

## Verification results

### Backend

- `backend/app/tests/api/test_workflows_api.py -q`: **44 passed**.
- `backend/app/tests/ai/workflow --confcutdir=backend/app/tests/ai -q`: **129 passed, 4 skipped**.
- The four skipped cases are pre-existing conditional tests. Seven Pydantic `ForwardRef` deprecation warnings remain and are unrelated to this correction.
- The first sandboxed full AI run passed 123 tests but could not create six temporary patch fixtures because Windows denied access to pytest's user temp directory. Re-running the same suite with test-temp access produced the clean result above.

### Frontend

- Workflow utility tests: **52 passed**.
- `npm.cmd run lint`: **passed**.
- `npm.cmd run build`: **passed**. Vite reports the existing bundle-size advisory for chunks over 500 kB; it is not a build failure and no dependency was added.

### Bounded live Gemini evidence

The configured provider was tested once with a local, single-file TypeScript fixture and no GitHub calls:

- model: `gemini-3.6-flash`;
- approved task: preserve `double(value: number): number` and replace the placeholder return with multiplication by two;
- returned outcome: `proposal`;
- returned scope: one `modify` action for `src/math.ts`;
- server-derived unified patch contained removal of `return 0;` and addition of `return value * 2;`;
- patch validation: passed with zero errors.

The generated fixture proposal was not written into DevPilot source, persisted as application data, committed or published.

## Remaining limitations

- This correction validates Kotlin and TypeScript proposals structurally and semantically within the bounded acceptance rules, but it does not claim Kotlin/Android compilation. No Android build was executed in an approved isolated runner.
- Saved proposals remain unexecuted code until the separate controlled test stage runs. The UI continues to label tests as `not_run` and human review as pending.
- Legacy workflow runs created before task fingerprints remain readable but cannot gain historical fingerprint evidence retroactively.
- Provider output is probabilistic. Every live proposal still passes the same task identity, authorized path, trusted baseline, acceptance and patch-validation gates before it can be saved.


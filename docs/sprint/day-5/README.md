# DevPilot Day 5 — AI Workflow and Coding Agent Integration

Verified on 2026-10-10 on branch `codex/day-5-ai-workflow`, based on the approved Day 4 commit `d4107d739cc2df37fb3d92527f11127e16a3d0cf`. The changes remain uncommitted and have not been merged, pushed, published, or used to start Day 6. The unmerged `feature/coding` branch remains untouched at `9cfbf6f88d8d87f6971926d9cb94653e11e6c6c7`.

An independent completion review was run on the same working tree on 2026-10-10. It re-read the approved requirements and traced the active graph, coordinator, context, service, repository, branch, validator, API, query hooks, workflow page, and Code Change Viewer before rerunning focused, regression, frontend, and isolated browser checks. No blocking defect was found and no production implementation was changed during that review.

## 1. Baseline and reused Week 5 work

The Day 5 branch preserves the verified Day 1–4 history. Candidate Coding Agent schemas, validation, prompt, branch manager, task UI, and code-change viewer were reviewed from `feature/coding` and selectively integrated. They were changed where the candidate trusted model-provided originals, treated unauthorized creates as warnings, silently reported branch fallback, or lacked an atomic backend execution gate. No wholesale branch merge was performed.

The interrupted verification was traced to `test_concurrent_execution_accepts_exactly_one_result`. Its waits for the first provider call and both HTTP responses were unbounded, so an interrupted request or database lock could stall the suite indefinitely. The test now limits those waits to 5 and 10 seconds. The isolated test passes with exactly one successful execution and one `409` conflict, and the complete suite finishes normally.

## 2. Features implemented

- Workflow startup pins repository inspection to the verified default-branch SHA and persists that revision.
- Repository-understanding results retain only files actually read at the pinned revision. Coding context includes the approved plan, issue and analysis, current task, verified metadata and structure, trusted file contents, revision, and coding constraints.
- `POST /api/v1/workflows/{run_id}/tasks/{task_id}/execute` enforces authenticated ownership, current approved-plan validity, run/task identity, coding-agent assignment, dependency completion, verified file scope, and eligible task status.
- A bounded row lock atomically claims a task. Duplicate and concurrent execution return a conflict instead of generating twice.
- Later tasks overlay earlier validated proposals onto their trusted source baseline. A dedicated API regression proves that the prior proposal reaches the second coding prompt.
- The Coding Agent uses the existing `LLMClient` structured-generation path and its 45-second timeout. It rejects malformed output, wrong task identity, model-invented originals, and inconsistent model-provided patches.
- Diffs are generated server-side from trusted originals and validated proposed content. Generated code is persisted for review and is never executed.
- Patch validation fails closed for traversal, absolute/backslash paths, ambiguous segments, Windows device names, nested protected paths, configuration files without explicit scope, unauthorized creates, duplicate paths, invalid actions/content, original/diff mismatch, no-op changes, unsupported dependency changes, Python/JSON syntax errors, and the 40,000-character bound.
- Remote coding branches use the `devpilot/` namespace and the pinned source SHA. The service verifies current repository default branch, write permission, source revision, remote branch head, and branch protection. It never reports a local placeholder as successful remote creation.
- The workflow UI exposes task eligibility, generating/failed/retry states, truthful remote branch metadata, proposal-only status, changed files, line counts, explanations, risks, and readable unified diffs. Refresh uses the persisted workflow response.

## 3. Files created and modified

### AI and GitHub

- `ai/agents/coding_agent/__init__.py` (new)
- `ai/agents/coding_agent/main.py` (new)
- `ai/agents/coding_agent/schemas.py` (new)
- `ai/agents/coding_agent/validator.py` (new)
- `ai/prompts/coding_agent.py` (new)
- `ai/graph/state.py`
- `ai/llm/mock_client.py`
- `ai/memory/context_manager.py`
- `github/branches/__init__.py`
- `github/branches/fetcher.py`

### Backend and tests

- `backend/app/api/v1/workflows.py`
- `backend/app/repositories/workflow_repository.py`
- `backend/app/schemas/workflow.py`
- `backend/app/services/github_repository_reader.py`
- `backend/app/services/workflow_service.py`
- `backend/app/tests/ai/workflow/helpers.py`
- `backend/app/tests/ai/workflow/test_coding_agent_contracts.py` (new)
- `backend/app/tests/ai/workflow/test_coding_context_and_prompts.py` (new)
- `backend/app/tests/ai/workflow/test_git_branch_isolation.py` (new)
- `backend/app/tests/ai/workflow/test_patch_validator.py` (new)
- `backend/app/tests/api/test_workflows_api.py`

### Frontend and sprint documentation

- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/CodeChangeViewer.tsx` (new)
- `frontend/src/features/workflow/components/WorkflowTasks.tsx`
- `frontend/src/features/workflow/hooks/useWorkflows.ts`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/styles/codeChange.css` (new)
- `frontend/src/features/workflow/utils/runStatus.ts`
- `docs/sprint/day-1/FEATURE_MATRIX.md`
- `docs/sprint/day-5/README.md` (new)

No dependency or database-schema change was required. Code changes and branch evidence use the existing workflow JSONB fields, so Day 5 adds no Alembic migration.

## 4. Architecture and API behavior

The implementation keeps `React → FastAPI router → WorkflowService → WorkflowRepository → SQLAlchemy/PostgreSQL` and `LangGraph → DevPilotState → agents → LLMClient → configured provider`.

The new execution endpoint returns the existing `WorkflowRunResponse`, extended so each task may contain a verified `branch` record and a validated `code_change`. Successful execution records running/completed events, persists the proposal, unlocks newly eligible dependents, and completes the workflow only after every task completes. A generation, provider, GitHub, or validation failure marks only the task failed, records a safe retryable error, and returns the workflow to `ready_for_execution`.

No generated content is committed, pushed, applied, tested as executable code, used to open a pull request, or deployed. Remote branch creation produces an isolated empty branch for later reviewed publication work.

## 5. Security and reliability verification

Deterministic unit and API tests cover:

- trusted original source content and pinned SHA reaching the Coding Agent prompt;
- malformed structured output, task identity, model-original and model-patch contradictions;
- path traversal, absolute/backslash and Windows device paths, nested `.git`, `.env*`, `.ssh`, `.aws`, and `.github` paths;
- unauthorized creation, duplicate changes, action/content mismatch, invalid syntax, no-op changes, configuration authorization, and bounded proposal size;
- default/development/production branch rejection, protection checks, missing permission, stale source SHA, existing remote branch handling, remote creation verification, and client cleanup paths;
- approved versus rejected/stale plans, repository ownership, unknown/wrong-agent/dependency-blocked/duplicate tasks, persisted provider failure and retry state;
- concurrent task execution, bounded transition waits, and prior validated changes as the next task baseline.

Tests use deterministic `LLMClient`, GitHub client, repository-source, branch, and content-fetcher substitutes. Live provider and live GitHub mutation tests were not authorized and were not run.

## 6. Test, build, and lint results

Independent completion-review focused suite:

```text
57 passed, 7 warnings in 6.36s
```

This selection covered the LangGraph and coordinator, context manager, Coding Agent contracts, source/prompt handling, branch isolation, patch validation, workflow API, concurrency, prior-task baseline chaining, and stale-plan/approval safety.

Focused Coding Agent, context, validator, and branch tests:

```text
23 passed, 7 warnings in 0.66s
```

Focused workflow API tests before the final baseline-chain assertion:

```text
13 passed, 7 warnings in 5.55s
```

The isolated concurrency test after adding hard wait limits:

```text
1 passed, 7 warnings in 1.39s
```

Complete backend suite against PostgreSQL database `devpilot_day4_20261009_test` and Redis database 13, with live GitHub disabled:

```text
375 passed, 9 skipped, 17 warnings in 23.07s
```

The final task-order and concurrency regressions after the baseline-chain fixture correction:

```text
2 passed, 7 warnings in 1.12s
```

Frontend:

```text
npm.cmd run lint
passed

npm.cmd run build
passed — 2,034 modules transformed; built in 18.50s
```

The first sandboxed Vite attempt failed with Windows `EPERM` while resolving `src/main.tsx`; the same build passed outside that filesystem restriction. This was an execution-environment restriction, not a TypeScript or bundle failure.

`git diff --check` passes. No test was weakened or skipped to obtain a passing result. The nine skipped cases are the suite's opt-in live GitHub tests. Existing Pydantic/Starlette and `AsyncMock` warnings remain.

## 7. Browser and integration verification

The independent review used a temporary loopback-only wrapper around the existing browser fixture. The wrapper was removed after the check. It used the dedicated PostgreSQL test database, Redis database 13, deterministic AI responses, an in-memory repository source, and deterministic GitHub branch/content substitutes. No live GitHub request, provider request, commit, push, pull request, deployment, or production-data mutation occurred.

The browser verified:

- authenticated navigation from an approved Engineering Plan to the issue's AI Workflow;
- workflow start, repository understanding, verified relevant files, task breakdown, Coordinator dispatch, timeline events, task eligibility, and `Run Coding Agent`;
- a deterministic provider failure rendered as a safe persisted task error with a retry action;
- retry success changed the task and run to completed and exposed `View Code Changes`;
- the Code Change Viewer rendered truthful `created remote · proposal only · not committed` branch text, summary, risk note, changed file, add/delete counts, explanation, and the server-derived unified diff;
- browser refresh reloaded the completed task, branch metadata, history, and persisted diff; expanding the viewer after refresh showed the same proposal;
- `View Plan` returned to the correct approved plan;
- no browser console errors were recorded. Existing React Router v7 future-flag warnings were present.

The same isolated API/service/repository/PostgreSQL path verifies ownership denial, dependency denial, unknown/wrong-agent/duplicate/concurrent execution, provider failure persistence, trusted diff persistence, and prior validated changes forming the next task baseline.

## 8. Independent requirement classification

| Requirement area | Result | Evidence and limits |
|---|---|---|
| LangGraph orchestration and Coordinator | **Implemented and verified** | Approval gate, context load, repository analysis, task breakdown, deterministic Coordinator dispatch, events, duplicate start, cancellation and failures pass graph/API/regression tests and the browser journey. Durable background recovery remains deferred. |
| Coding Agent and verified repository context | **Implemented and verified with deterministic substitutes** | Pinned SHA, verified paths, trusted full originals, bounded prompt context, task identity, structured generation and provider failure are tested; the browser showed verified repository evidence reaching an executable task. A live configured provider and live repository were not exercised. |
| Task dependencies, authorization, concurrency and persistence | **Implemented and verified** | API ownership/current-plan/task/agent/dependency checks, bounded atomic row claim, duplicate/concurrent conflicts, persisted failure/retry, refresh, and prior-change baseline chaining pass. |
| Branch isolation and patch safety | **Implemented and verified with deterministic substitutes** | Default/development/production/protected targets, permissions, SHA consistency, remote verification, hostile paths, protected files, unauthorized creates, actions, duplicate paths, trusted originals, derived diffs and supported syntax are tested. Live GitHub permission/protection behavior remains unverified. |
| Workflow screen and Code Change Viewer | **Implemented and verified** | Build/lint pass. Browser checks covered ready, failed, retry, completed, timeline/history, branch status, proposal notice, summary, risk, file explanation, counts, unified diff and refresh. True 390 px mobile behavior remains unverified. |
| Approved plan to persisted code diff | **Implemented and verified with deterministic substitutes** | The browser completed Approved Plan → Workflow → Repository Understanding → Task Breakdown → Coding Agent failure/retry → validated persisted proposal → reviewable diff, then confirmed persistence after refresh and navigation back to the plan. |

No reviewed Day 5 requirement is missing or failing in the deterministic environment. Live GitHub and live AI behavior is implemented but unverified and is not inferred from mock results.

## 9. Known limitations and remaining work

- Coding generation still runs within the request transaction. Provider work is bounded to 45 seconds and competing workflow locks to 5 seconds, but durable background recovery is deferred to Day 6.
- Branch creation precedes provider generation. A failed provider request can therefore leave a verified empty remote branch; the failed task retains truthful branch metadata for retry/review.
- Day 5 authorizes changes only to repository-verified existing files. File creation and configuration/dependency changes are supported by the validator only with explicit scope, but the current execution service intentionally passes no such authorization.
- TypeScript/JavaScript syntax is not parsed server-side; supported syntax validation currently covers Python and JSON. All other formats still pass structural/path/diff validation.
- Live GitHub permissions, protection behavior, rate limiting, and configured AI provider behavior remain unverified; deterministic substitutes cover their contracts and failure mapping.
- Workflow history selection and crash recovery remain Day 6 work. The UI shows the latest issue run.
- A true 390 px mobile viewport remains unverified. The earlier browser tool retained an effective 829 px width; the independent Day 5 review verified the normal in-app browser layout.
- Existing dependency warnings and unrelated test warnings remain.

## 10. Day 6 readiness

Day 5 is ready for review. The core journey reaches a persisted, reviewable diff with current-plan authorization, pinned repository evidence, atomic dependency-aware task execution, fail-closed patch validation, truthful remote branch status, and verified browser rendering/refresh behavior. Backend regression, frontend build, lint, browser smoke, and diff checks pass. Live provider/GitHub integrations and the true mobile viewport remain explicitly unverified.

Day 6 should focus on workflow recovery and transaction boundaries, cancel/execute races, selectable run history, and browser verification of the persisted Code Change Viewer. It must not add commit, PR, merge, or deployment behavior without the separate publication approval required by the safety rules.

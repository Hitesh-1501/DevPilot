# Section 06 Final Fix 06 — Workflow Acceptance

Date: 2026-10-19  
Branch inspected: `codex/day-10-ui-redesign`  
Assessment: **PARTIAL**

The deterministic frontend and database-backed API acceptance scope passes. The assessment remains PARTIAL because a fresh browser screenshot export was unavailable on this host and the standalone Python 3.13 AI test process hangs as soon as it reaches asyncio timer-based tests. No live Gemini request, GitHub write, publication, deployment, generated-code execution, commit or push was performed.

## Acceptance checklist

### A. Successful workflow

- [x] Exact approved-plan binding, plan history and duplicate start behavior remain covered by Final Fix 01 and the workflow API suite.
- [x] Repository understanding, dependency ordering, coordinator counts and task eligibility continue to use persisted run/task state.
- [x] Coding output remains a proposal with trusted originals, unified patches and review state. It is not presented as applied code.
- [x] Test analysis without isolated execution remains `not_run`; it is not presented as a passing test run.
- [x] A completed workflow containing reviewed repository-inspection findings plus a validated code proposal can now enter downstream analysis. Only the validated code proposal is passed to impact, testing, review and documentation agents.
- [x] Downstream publication remains a separate human-approved operation.

### B. Failure and recovery

- [x] Provider failure, invalid scope, dependency waits, task failure, cancellation, retryability and persisted downstream failure are exercised by deterministic frontend and API tests.
- [x] Refresh/navigation read saved state and do not start an agent.
- [x] Cancellation and downstream execution now use immediate client-side mutation locks in addition to backend locking/idempotency, closing the same-tick repeated-click window.
- [x] Failed, blocked, cancelled, pending and unavailable states retain distinct labels and actions.

### C. Navigation and persistence

- [x] `runId`, `task` and `file` continue to be carried in the query string for exact historical selection.
- [x] Diff selection no longer falls back to a file belonging to another task when the requested task has no proposal.
- [x] Missing task/file proposal routes now show a recoverable error and return to the selected run's code-change view.
- [x] File-only historical diff URLs resolve the owning saved task; invalid paths do not silently select another file.

### D. Responsive UI and polish

- [x] Existing Section 06 CSS retains the three-column desktop layout, two-column tablet layout and single-column mobile layout.
- [x] Timeline and activity panels collapse at mobile width; activity and diff panes have independent bounded scrolling.
- [x] Long task labels, repository paths and filenames use constrained columns and wrapping/scrolling rather than widening the page.
- [x] The unified diff keeps old/new line numbers and green additions/red removals at narrow widths.
- [ ] Fresh 1440 px, 1024 px and 390 px exports could not be produced during this pass. See **Visual evidence**.

### E. Regression safety

- [x] Plan approval, pinned revision, authorized file scope and dependency checks are unchanged.
- [x] Reviewed non-code findings are accepted as a completed non-code artifact; they do not authorize a file edit and are not converted into a fake code proposal.
- [x] A workflow still needs at least one validated code proposal before downstream code-change analysis can run.
- [x] GitHub publication remains separately approved.

## Defects corrected

1. **Cross-task diff fallback** — `WorkflowPage` previously paired the selected task with the first proposal file from another task. `selectDiffProposal` now preserves exact task/file ownership and returns an empty selection for invalid saved routes.
2. **Repeated mutation window** — cancellation and downstream actions previously depended only on React Query's pending render. Immediate refs now block a second request before that render occurs.
3. **Reviewed inspection blocked downstream success** — the post-change gate required every completed task to contain code. The backend and UI now accept either a validated code proposal or a reviewed repository-findings artifact for each completed task, while requiring at least one real proposal. Malformed historical findings are rejected with the normal eligibility error rather than causing an attribute failure.
4. **Gemini model drift** — FastAPI already had the requested `gemini-2.0-flash` default in the pre-existing working tree, but the standalone client and backend environment files still used `gemini-3.6-flash`. The standalone default, local backend environment and example are now aligned to `gemini-2.0-flash`.

## Changed files

- `ai/llm/gemini_client.py` — align the standalone default model.
- `backend/.env` — local ignored environment now selects `gemini-2.0-flash`; no secret values were printed.
- `backend/.env.example` — document the same model default.
- `backend/app/core/config.py` — the user's pre-existing `gemini-2.0-flash` setting was preserved; trailing whitespace was normalized.
- `backend/app/services/workflow_service.py` — accept reviewed non-code artifacts while requiring at least one validated proposal.
- `backend/app/tests/ai/llm/test_gemini_client.py` — update deterministic default-model assertions.
- `backend/app/tests/api/test_workflows_api.py` — add mixed inspection/code downstream regression coverage.
- `frontend/src/features/workflow/pages/WorkflowPage.tsx` — exact diff selection, route recovery and immediate mutation locks.
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts` — proposal-selection and downstream-eligibility helpers.
- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs` — exact navigation and mixed-artifact handoff tests.
- `frontend/qa/workflow-task4.tsx` — use the production proposal-selection rule in the deterministic browser fixture.
- `docs/sprint/day-10/section-06/FINAL_FIX_06_WORKFLOW_ACCEPTANCE.md` — this report.

No dependency or schema migration was added.

## Verification results

| Check | Result |
|---|---|
| Workflow frontend state/render/diff tests | **64 passed** |
| Frontend production build | **PASS** — 2,053 modules; existing bundle-size warning only |
| Frontend ESLint | **PASS** |
| Deterministic QA fixture TypeScript check | **PASS** |
| Workflow API integration suite | **47 passed** against the dedicated test database |
| Publication safeguard API suite | **11 passed** |
| LLM client factory tests | **2 passed** |
| Gemini default/schema sync tests | **4 passed**, 6 deselected async cases |
| Patch validation, patch round-trip, workflow state and agent mapping | **43 passed** using a workspace-local pytest temp directory |
| Effective settings assertion | **PASS** — FastAPI settings and standalone client both resolve `gemini-2.0-flash` |
| `git diff --check` | **PASS** after normalizing the pre-existing config whitespace |

The first patch round-trip invocation could not create pytest's sandbox temp directory. It was repeated with a new, verified workspace-local `--basetemp`; all 43 selected tests passed and the temporary directory was removed.

## Visual evidence

The current responsive CSS and component behavior were reviewed against the existing Section 06 browser evidence:

- [1440 px real workflow capture](screenshots/task-5a-after-1440-real.jpg)
- [1024 px real workflow capture](screenshots/task-5a-after-1024-real.jpg)
- [390 px real workflow capture](screenshots/task-5a-after-390-collapsed-real.jpg)
- [390 px deterministic long-diff capture](screenshots/task-05-diff-fixture-mobile.jpg)

A deterministic Vite fixture was started successfully for this pass. Installed Edge and Chrome redirected their command-line invocation into an existing desktop session and produced no headless files. The in-app browser is network-isolated from the host's `127.0.0.1`, so it could not inspect that local server. No screenshot was fabricated or mislabeled as current evidence. The fixture still passed its TypeScript check, and the same production components are covered by the 64 rendering/state tests.

## Unresolved limitations

1. The full read-only AI pytest command reaches its first asyncio timer-based test and then hangs on the available Python 3.13 runner. Even a minimal `asyncio.sleep` timeout check hangs in that process, while the database-backed async API suites complete normally. Relevant synchronous AI checks and all workflow API tests pass, but the full AI suite is not counted as passed in this report.
2. Fresh responsive screenshots could not be exported for the reasons above. Existing real and deterministic captures were re-inspected.
3. Live Gemini generation, live GitHub state and isolated Android/Kotlin compilation remain unverified by design. This pass was explicitly bounded to deterministic fixtures and did not spend provider credits or write to GitHub.

## Assessment

**PARTIAL** — the implemented Section 06 success, failure, cancellation, retry, persistence, exact navigation and approval safeguards pass deterministic frontend and database-backed API acceptance. Final PASS requires rerunning the full AI suite in a working asyncio-capable test environment and capturing fresh 1440/1024/390 browser evidence from a browser that can reach the local fixture.

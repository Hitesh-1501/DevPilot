# Section 07 — Testing Agent Expansion

Date: 21 October 2026  
Scope: explicit, isolated testing of saved code proposals and the Testing Agent result UI

## Assessment

**PARTIAL**

The Testing Agent now verifies and materializes saved proposals against their exact
pinned source revision before any container starts. The approved Docker runner was
built and its Python, pytest, JavaScript, TypeScript, failure, timeout, network,
non-root and read-only controls were exercised successfully. Workflow API
persistence and retry regressions pass.

The result is partial because Android/Kotlin execution remains deliberately
unsupported, project package scripts and dependency installation remain disabled,
and the supplied reference folder does not contain
`target_screens/testing_agent_screen.png`. A real browser comparison could not be
captured because no DevPilot service was running on `localhost:5173` during this
pass. These limitations are shown as unavailable or not run; they are not reported
as successful tests.

No Gemini request, GitHub write, publication, commit, push or deployment was made.

## Architecture findings and root causes

- The workflow already persisted validated `CodeChangeResult` objects, trusted
  originals, the approved task snapshot and a pinned commit SHA. It did not persist
  a digest binding each proposal to the later test request.
- The old Testing Agent staged only proposed file contents. That could validate a
  fragment while omitting the trusted pinned baselines and dependency-ordered
  create/modify/delete application.
- The old runner supported Python `compileall` and explicitly selected pytest files.
  It had strong container controls, but no JavaScript/TypeScript allowlist and no
  structured pytest counts.
- The Testing UI mixed an execution summary with recommendations and did not expose
  proposal verification, pinned revision, workspace digest, verified paths or
  measured counts.
- Retry code introduced during this expansion referenced `saved_failure` instead of
  `saved_result`. The guarded API suite caught the error; the retry now reuses the
  correct persisted result.

## Implemented behavior

### Proposed-code workspace

Each completed coding proposal now receives a canonical SHA-256 digest. An explicit
test request:

1. locks and reloads the exact workflow run;
2. verifies the immutable approved task snapshot and 40-character pinned revision;
3. orders tasks using their persisted dependency graph and rejects missing,
   duplicate or cyclic task identities and unordered overlapping file changes;
4. re-fetches approved source files read-only from the pinned GitHub revision;
5. proves create targets do not already exist;
6. revalidates proposal digests, authorized paths, trusted originals and patches;
7. applies create, modify and delete operations in dependency order; and
8. records the final workspace digest, pinned revision and changed-file list.

Preparation is bounded to 20 approved UTF-8 text files at 40 KiB per fetched file.
Any digest, scope, baseline, patch, revision or snapshot inconsistency fails closed
before Docker execution. The user working tree and GitHub repository are unchanged.

### Isolated runner

The runner continues to use a disposable non-root container with no network,
read-only root and workspace mount, dropped capabilities, `no-new-privileges`, and
bounded CPU, memory, PIDs, temporary storage, time, file count, bytes and output.
Only server-selected argv arrays matching the exact allowlist run. Host execution,
shell interpolation, generated commands, package installation and arbitrary npm
scripts are rejected.

Pytest summary counts are persisted only when pytest reliably prints them. Exit
code, status, elapsed milliseconds and bounded output are saved for every attempted
command. Syntax/type checks can succeed while the overall regression state remains
`not_run`; DevPilot does not promote those checks to a passing regression suite.

### Workflow and persistence

- Testing remains an explicit `execute_tests` action and never starts when a stage
  is opened.
- Successful saved command evidence prevents duplicate execution.
- A previously unavailable or failed test result can be retried explicitly.
- Saved Impact and Review evidence is reused where valid. Documentation is refreshed
  when new test evidence changes its inputs.
- Current task verification stores test status, proposal verification, workspace
  digest and source revision. Refresh returns the same persisted evidence.
- Failed tests remain publication blockers. `not_run` remains subject to the
  existing explicit acknowledgement gate.

## Supported execution matrix

| Proposal type | Current support | Truthful result rules |
| --- | --- | --- |
| Python | `compileall` for the bounded materialized workspace | Syntax failure is failed; syntax-only success remains `not_run` for regression |
| pytest | Explicit staged `test_*.py` and `*_test.py`, maximum 12 paths | Passed/failed/skipped counts are saved only when emitted by pytest |
| JavaScript | `node --check` for changed `.js`, `.mjs` and `.cjs` files | Syntax-only success remains `not_run` for regression |
| TypeScript | `tsc --noEmit` with the exact approved staged `tsconfig.json` and runner-provided TypeScript 5.6.3 | Missing config/dependencies yields `not_run` or a real failed command; no installation occurs |
| npm/project scripts | Unsupported | No `npm install`, `npm test` or repository-defined arbitrary scripts are executed |
| Kotlin/Android/XML | Unsupported without a separately approved Android runner | Always `not_run`; no compilation, Gradle or emulator claim |
| Other languages | Unsupported | `not_run` with the saved reason and recommendations |

## UI changes

The Testing Agent result now uses a clear evidence hierarchy inside the existing
three-column workspace:

- persisted state hero with runner availability, proposal verification, command
  count and total duration;
- pinned revision, workspace digest and verified proposed files;
- measured passed/failed/skipped counts only when a tool reported them;
- real regression and coverage state without fabricated values;
- independently readable command cards with status, exit code, duration and
  keyboard-focusable bounded logs;
- a separate recommended-checks panel and explicit limitations; and
- a state-specific next permitted action.

The layout collapses to one column at tablet width and stacks summary facts,
bindings and command metadata at mobile width. Long paths, digests and log output
wrap or scroll within their evidence cards.

## Changed files

- `ai/agents/post_change_schemas.py`
- `ai/agents/testing_agent/__init__.py`
- `ai/agents/testing_agent/main.py`
- `ai/agents/testing_agent/workspace.py`
- `ai/execution/docker_runner.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/core/config.py`
- `backend/app/services/workflow_service.py`
- `backend/.env.example`
- `docker/test-runner/Dockerfile`
- `backend/app/tests/ai/workflow/test_docker_runner.py`
- `backend/app/tests/ai/workflow/test_post_change_agents.py`
- `backend/app/tests/ai/workflow/test_runner_contract.py`
- `backend/app/tests/ai/workflow/test_testing_workspace.py`
- `backend/app/tests/api/test_workflows_api.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/PostChangePanel.tsx`
- `frontend/src/features/workflow/styles/workflow-workspace.css`

The ignored local `backend/.env` runner image value was aligned to
`devpilot-test-runner:section7`; `TEST_RUNNER_ENABLED` remains false by default.

## Verification results

| Check | Result |
| --- | --- |
| Proposed-workspace, allowlist and Testing Agent focused tests | **PASS — 17 passed, 1 deselected** |
| Real Docker runner tests | **PASS — 6 passed** |
| Complete workflow API test module on the dedicated PostgreSQL test database | **PASS — 52 passed** |
| Frontend TypeScript production build | **PASS — 2,054 modules transformed** |
| Frontend ESLint | **PASS** |
| Python compile check for changed backend/AI modules | **PASS** |

The Docker tests covered pytest success/failure counts, bounded timeout cleanup,
network denial, non-root execution, secret-free environment, read-only root,
protected artifact rejection, JavaScript syntax and TypeScript type checking.

The broader read-only AI directory collected 249 tests but stalled consistently at
the pre-existing Day 4 test
`test_provider_timeout_is_bounded` after 24 passes. Running that test alone also
stalled until interrupted. It is outside this Testing Agent expansion and was not
changed to manufacture a green broad-suite result. All task-specific AI tests pass.

## Visual evidence

- Current reference inspected:
  `C:/Users/Asus/Documents/DevPilotAI_resouces/07_Post_Coding_Publication/current_design/testing_agent_screen.png`
- Requested target reference:
  `C:/Users/Asus/Documents/DevPilotAI_resouces/07_Post_Coding_Publication/target_screens/testing_agent_screen.png`
  — **missing from the supplied folder**.
- Browser capture — **not available**. The in-app browser reported
  `ERR_CONNECTION_REFUSED` for `http://localhost:5173`; no authenticated production
  component was running to capture safely.

Visual acceptance against the missing target and live 1440/390 renders therefore
remains pending. Build success is not presented as visual verification.

## Remaining limitations

- The materialized test workspace is intentionally bounded to approved files. A
  test that needs additional source/config files must include those files in the
  approved task scope; DevPilot will not infer or download unapproved paths.
- The runner image contains Python 3.13, pytest 8.3.4, Node.js and TypeScript 5.6.3.
  It does not contain repository-specific dependencies and never installs them at
  runtime.
- JavaScript project test commands remain disabled because package scripts are
  repository-controlled executable content. Adding any command requires a separate
  reviewed allowlist and immutable runner dependencies.
- Android unit/instrumented execution requires separate approved infrastructure.
- The repository-wide AI timeout-test hang should be investigated separately from
  this scoped expansion.

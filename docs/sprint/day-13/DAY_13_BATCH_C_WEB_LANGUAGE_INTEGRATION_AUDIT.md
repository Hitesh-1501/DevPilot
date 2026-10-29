# Day 13 / Batch C — Web Language Integration Audit

## Verdict

**PARTIAL ACCEPTANCE — ENVIRONMENT BLOCKED.** The Python carryover contracts, JavaScript and TypeScript profiles, deterministic mixed-language planner, schema-version-3 evidence, and frontend presentation are implemented. Deterministic backend tests and frontend checks pass. Real Docker execution, persisted API/database integration, and authenticated browser acceptance remain blocked and are not reported as passed.

## Git baseline and safety

- Branch: `codex/day-13-testing-agent-finalization`
- Starting commit: `e6fe857 secure Python testing runner and execution evidence`
- Batch A/B implementation and documents were preserved.
- No branch switch, reset, stash, clean, commit, push, merge, deployment, live AI call, GitHub write, host execution of generated code, or development-database access occurred.

## Batch B carryover

The Batch B source contracts remain in place: verified proposal workspace, immutable image IDs, exact server-generated argv, no implicit pulls, network-disabled/non-root/read-only containers, resource limits, timeout, attempt-scoped cancellation, cleanup evidence, historical JSON compatibility, and publication approval binding to complete testing evidence.

One bounded environment preflight was performed. Docker client 29.7.2 is installed, but the Docker Desktop Linux engine rejected access to `dockerDesktopLinuxEngine`. No approved local image could be inspected. PostgreSQL `127.0.0.1:5433` and Redis `127.0.0.1:6379` were unreachable. Consequently:

- Python real compilation/pytest/isolation remains blocked.
- API/database persistence, ownership, and duplicate-request integration remain pending.
- Durable user cancellation remains explicitly deferred because the application still has no persisted asynchronous attempt lifecycle.
- The low-level cancellation primitive is retained and deterministically tested; no Cancel API/button was added.

## Runtime profiles

All profiles are server-owned and require administrator-configured local `sha256:<64 hex>` image IDs. Client/model/repository input cannot select images, argv, resource limits, scripts, or package-manager behavior.

### Python

- `python-pytest` version 1.
- CPython 3.13 / pytest 8.3.4 toolchain contract.
- `compileall` plus at most 12 staged `test_*.py`/`*_test.py` files.
- Batch B behavior remains backward compatible.

### JavaScript

- `javascript-node` version 1; approved Node 22.14.0 contract.
- Supports `.js`, `.mjs`, and `.cjs` only.
- Runs exact `node --check <path>` commands for at most 12 staged files.
- Module mode follows `.mjs`/`.cjs`; `.js` uses the nearest staged valid `package.json` `type` value or CommonJS default.
- Optionally runs Node's built-in test runner with TAP output on at most eight explicitly named staged test/spec files.
- Does not run npm, npx, yarn, pnpm, package scripts, lifecycle hooks, Jest, Vitest, Mocha, or dependency installation.

### TypeScript

- `typescript-tsc` version 1; TypeScript 5.6.3 contract.
- Supports `.ts` and `.tsx` only.
- Runs one exact `tsc --noEmit --pretty false --incremental false --project tsconfig.json` phase.
- Requires a staged root `tsconfig.json` with an explicit non-empty `files` list enumerating every staged TS/TSX source, bounded to 12.
- Rejects `extends`, project `references`, include/exclude globs, paths, baseUrl, typeRoots/types, plugins, output/root directories, and incremental output paths.
- Type-check success is never represented as executed tests. TypeScript automated tests remain unsupported.

`docker/test-runner/web.Dockerfile` is a provisioning recipe, not a verified image. It requires an administrator-supplied digest-pinned Node base, verifies Node 22.14.0 and TypeScript 5.6.3 during build, then runs as UID/GID 65532. It was not built or pulled here.

## Detection and mixed-language planning

Detection uses only verified staged proposal paths. Python, JavaScript, and TypeScript are ordered deterministically. Kotlin, Java, Go, Rust, C, and C++ staged evidence remains visible as unsupported instead of disappearing.

Each supported language receives its own profile, image, plan, phase results, command budget, and unavailable/error state. The combined execution is limited to 16 commands and 90 seconds. Every plan includes the pinned source revision and deterministic workspace digest; the runner reconstructs the expected plan and rejects changed profiles, versions, argv, images, source identity, workspace digest, phases, and files.

Aggregate policy:

- any phase failure produces aggregate `failed`;
- Python/JavaScript pass only after selected automated tests pass;
- compile/syntax/type-check success without tests remains aggregate `not_run` when it is the complete evidence;
- TypeScript type-check never implies tests passed;
- unsupported or unavailable languages prevent an all-tested success;
- one passing profile never hides another profile's failure, timeout, cancellation, dependency issue, or unavailability.

## Evidence and persistence contract

Testing evidence schema version 3 adds optional per-language results containing detected/config files, profile/version/image ID, compile/type-check and test statuses, exact phase evidence, runner availability, limitations, and reason codes. Existing top-level `not_run/passed/failed` and Batch B phase fields remain populated for old consumers. Schema-version-1 and version-2 JSON remain valid because the new fields are additive and default to empty.

Reason codes distinguish completed, compile/type-check error, test failure, runtime error, runner unavailable, unsupported language, dependency unavailable, timeout, cancellation, no tests, and invalid configuration. Coverage remains absent unless an actual tool measures it.

The existing publication lifecycle hashes the entire testing object, so language/profile/image/phase changes invalidate stale publication approval. Failed testing still blocks publication; not-run evidence still requires the existing human acknowledgement.

## Frontend

The existing Testing Agent screen now adds one compact Language Verification section. It displays each detected language, profile/version, independent compile/type-check and automated-test status, reason, verified file/config counts, and limitations. Existing command logs, truncation, cleanup, runner-unavailable, historical, responsive, keyboard, and focus behavior are preserved. No Cancel action was added.

## Security review

- No shell execution or repository-supplied command/script.
- No runtime dependency installation or implicit image pull.
- No Docker socket, secrets, network, writable repository, or host fallback.
- Source/proposal/task/ownership/workspace/protected-path gates remain upstream of execution.
- The runner revalidates exact server plans and source/workspace binding.
- Separate human review, publication approval, and explicit publication confirmation remain unchanged.

## Verification results

- Focused backend profile/runner/workspace/agent/publication suite: **56 passed, 8 skipped, 0 failed**.
  - Four skips are gated Python Docker cases.
  - Three skips are gated JavaScript/TypeScript Docker cases.
  - One existing async Review/Documentation test skipped because the available system pytest does not load `pytest-asyncio`.
- Modified Python module compilation: **PASS**.
- Full frontend Node suite: **168 passed, 0 failed**.
- Focused Testing Agent rendering: included above and passed.
- Production TypeScript/Vite build: **PASS** with the existing large-chunk advisory.
- ESLint: **PASS**.

The focused deterministic suite covers Python carryover, JavaScript planning/TAP parsing, TypeScript configuration bounds, mixed ordering/partial/failure/unavailable states, workspace authorization, cancellation/cleanup, historical evidence, and publication binding.

Real Docker tests are gated and skipped because the engine is inaccessible. API/database integration is blocked because an isolated PostgreSQL/Redis environment is unavailable. Authenticated browser verification is blocked because no fixture-backed authenticated application can be started without those services.

## Files changed

- Execution and agent contracts: `ai/execution/runtime_profiles.py`, `ai/execution/docker_runner.py`, `ai/execution/__init__.py`, `ai/agents/testing_agent/main.py`, and `ai/agents/post_change_schemas.py`.
- Backend integration and configuration: `backend/app/services/workflow_service.py`, `backend/app/core/config.py`, and `backend/.env.example`.
- Backend deterministic and gated integration tests: `backend/app/tests/ai/workflow/test_docker_runner.py`, `test_post_change_agents.py`, `test_runner_contract.py`, `test_runtime_profile_runner.py`, `test_web_runtime_profiles.py`, and `test_web_docker_runner.py`.
- Runner provisioning recipe: `docker/test-runner/web.Dockerfile`.
- Frontend contract and presentation: `frontend/src/features/workflow/api/workflowApi.ts`, `components/PostChangePanel.tsx`, `styles/workflow-workspace.css`, and `utils/workflowRendering.test.mjs`.
- Day 13 records: this audit, `DAY_13_BATCH_BC_REMAINING_VERIFICATION.md`, `DAY_13_LANGUAGE_SUPPORT_MATRIX.md`, and `DAY_13_BATCH_PLAN.md`.

No database migration or new application dependency was added.

## Remaining blockers

See `DAY_13_BATCH_BC_REMAINING_VERIFICATION.md`. Full PASS requires verified local images, real Docker execution for every claimed phase, isolated API/database persistence tests, and authenticated browser acceptance. Batch D was not started.

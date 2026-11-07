# Final Stabilization Batch D3 - Security, Performance and Regression Audit

## Verdict

**PASS for deterministic security, persisted integration, configuration and
measured frontend performance scope. PARTIAL overall.** Live GitHub/Gemini,
authenticated multi-viewport browser acceptance, private Knowledge Base policy,
heavy Docker runners and a Python vulnerability database scan remain outside
this safe batch.

## Safety and baseline

- Branch: `codex/final-stabilization-release`
- Starting commit: `2bf1d5c`
- Existing D1/D2 changes were preserved; no reset, cleanup, commit, push, merge,
  deployment, live provider request or real GitHub write occurred.
- Backend integration used the guarded `_test` PostgreSQL database and Redis DB
  15 from the existing test harness.
- Private knowledge ingestion/reuse remains fail-closed.

## Confirmed findings and corrections

### D3-SEC-001 - unsafe production settings were accepted (high)

`Settings` treated production like development for security-sensitive values.
It accepted debug mode, wildcard credentialed CORS, placeholder/equal signing
secrets, a missing OAuth encryption key, legacy plaintext-token fallback and
test/legacy direct GitHub tokens. These are deployment misconfigurations that
should fail before the API starts.

Correction:

- production now requires debug off and explicit CORS origins;
- application/JWT secrets must be distinct and at least 32 characters;
- the active OAuth encryption key ID must be present in configured key entries;
- legacy plaintext fallback and test/legacy direct tokens are rejected;
- development and test behavior is unchanged.

### D3-SEC-002 - runtime required a test-only credential (medium)

`GITHUB_TEST_ACCESS_TOKEN` had no default although it is referenced only by test
fixtures. This made a test credential part of runtime deployment configuration.
It is now optional/empty by default. The environment example documents AES-GCM
key rotation, active key ID, OAuth scopes, the migration-only plaintext flag and
the test-only token without supplying real material.

### D3-PERF-001 - all pages shipped in the initial route bundle (medium)

The root router eagerly imported every public, onboarding and protected page.
The production build emitted one 807.64 kB initial JavaScript file and Vite's
greater-than-500 kB warning.

All page modules now use `React.lazy` with one accessible `Suspense` fallback.
After the change, the initial JavaScript chunk is 353.80 kB and route-specific
chunks are emitted. This is a **453.84 kB / 56.2%** initial-JS reduction; gzip is
221.98 kB to 112.81 kB (**49.2%**). The chunk warning is gone. Overall feature
code is deferred rather than deleted.

## Security audit results

- Auth/session, OAuth state and handoff, encrypted credential rotation, account
  isolation, repository ownership and revoked access are covered by the full
  persisted suite and passed.
- Approved plan/source/task bindings, path normalization, protected-file checks,
  patch validation, attempt leases and cancellation passed.
- Publication still requires separate review/approval, a current digest and the
  explicit `PUBLISH` interaction. Uncertain writes remain reconciliation-only.
- Knowledge search is account/repository scoped, public-only, bounded to ten API
  results/eight normalized terms and labels reused context untrusted. Private
  ingestion/reuse is still disabled.
- Provider/GitHub exception handlers return allowlisted messages; request logging
  records method, path, status and duration rather than bodies or credentials.
- CORS is credentialed only for configured origins; production wildcard origins
  now fail configuration validation.
- No tracked `.env`, virtual environment, build output, cache or bytecode path was
  found by the tracked-file check.

## Performance review

- Repository suggestions start at two characters, debounce for 180 ms, abort
  superseded requests, use an 8-second timeout and return bounded results.
- Reports/notifications paginate at 1-100 rows; report search is capped at 120
  characters. Knowledge query/limit are capped at 200 characters/10 records.
- Workflow detail/list polling runs only while persisted state is executing and
  stops for terminal/non-running state.
- Workflow/report repositories use bounded queries and eager `selectinload` for
  required relationships. Relevant ownership and foreign-key columns are indexed.
- No new cache, queue, schema, index or speculative database optimization was
  introduced. Query timing/EXPLAIN and browser network-waterfall profiling were
  not measured in this environment.

## Dependency and deployment review

- `npm audit --offline`: 0 known vulnerabilities across 339 installed dependency
  entries. This is limited to the locally available npm advisory cache.
- `pip-audit` is not installed, so a Python advisory database scan is **BLOCKED**.
- Global `pip check` reports four conflicts from unrelated globally installed
  packages (`google-adk`, `google-cloud-aiplatform`, `mcp`) versus the project
  pins. The checked-in backend virtual environment has no functional pip module,
  so an isolated lock/venv dependency-consistency audit remains required.
- `.env.example` now covers current OAuth encryption and scope settings. It is a
  development example; production must override environment, origins, URLs,
  secrets, database and Redis.
- `/api/v1/health` is liveness only; it does not prove PostgreSQL/Redis readiness.
  Adding orchestration-specific readiness behavior was not justified as a small
  regression fix in this batch and remains a deployment limitation.
- OpenAPI and one Alembic head were verified; no migration was added or applied to
  development data.

## Verification

| Check | Result |
|---|---|
| Full safe backend/API/AI suite | PASS - 766 passed, 24 skipped, 19 deselected, 16 warnings |
| Focused production configuration | PASS - 9 passed |
| Full frontend Node suite | PASS - 198 passed |
| Frontend production build | PASS - 2,096 modules; initial JS 353.80 kB |
| ESLint | PASS |
| Python compilation | PASS |
| Alembic heads | PASS - one head `e8f9a0b1c2d3` |
| Offline npm audit | PASS within local advisory cache - 0 vulnerabilities |
| Python vulnerability audit | BLOCKED - `pip-audit` unavailable |
| `git diff --check` | PASS (line-ending notice only) |
| Live GitHub/Gemini | NOT RUN - prohibited |
| Authenticated browser/viewports | NOT RUN - no browser acceptance performed |

The first focused configuration run had two failures because the shared test
harness injects `GITHUB_TEST_ACCESS_TOKEN`; the production-settings helper was
corrected to explicitly isolate that environment value. The final focused and
full suites are green. Existing Pydantic deprecation and AsyncMock unawaited
warnings remain recorded; they were not introduced here.

## Files changed by D3

- `backend/app/core/config.py`
- `backend/.env.example`
- `backend/app/tests/core/test_config.py`
- `frontend/src/app/App.tsx`
- `frontend/src/app/routeLoading.test.mjs`
- `frontend/src/styles/product-ui.css`
- the four D3 reports and `FINAL_STABILIZATION_PLAN.md`

## Can Batch E safely begin?

Yes, for deterministic release-documentation work, provided Batch E retains the
PARTIAL acceptance label and carries the live/browser/dependency limitations
forward. It must not treat mocked GitHub/provider evidence, liveness health or
the offline npm cache as production acceptance.

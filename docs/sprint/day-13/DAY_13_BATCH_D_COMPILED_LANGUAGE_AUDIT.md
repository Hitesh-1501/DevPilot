# Day 13 / Batch D — Compiled and Systems Language Audit

## Verdict

**PARTIAL ACCEPTANCE — ENVIRONMENT BLOCKED.** Java, Kotlin/JVM, Go, Rust, C, and C++ now have bounded server-owned runtime profiles, deterministic language detection and plans, fail-closed project/dependency handling, schema-version-4 evidence, backend integration, frontend presentation, and deterministic regression coverage. The required Docker, persisted API/database, and authenticated-browser evidence could not run in this executor and is not reported as passed.

## Git baseline and safety

- Required branch: `codex/day-13-testing-agent-finalization` — confirmed before editing and again before final verification.
- Starting commit: `27f94a0 add JavaScript and TypeScript testing profiles`.
- Batch A–C commits and existing work were preserved.
- No branch switch, reset, stash, clean, revert, commit, push, merge, PR, deployment, live AI call, GitHub write, generated-code host execution, or development/production database access occurred.

## Environment and Batch B/C carryover

One bounded preflight was performed. Docker client 29.7.2 is installed, but Docker Desktop's Linux engine denied access. Local image IDs and toolchain versions could not be inspected. PostgreSQL at `127.0.0.1:5433` and Redis at `127.0.0.1:6379` were unreachable. The checked-in backend virtual environment cannot invoke pytest (`No module named pytest.__main__`); deterministic tests used the system Python 3.13 / pytest 8.3.4 with the repository/backend paths set explicitly. The system environment lacks a usable asyncio pytest plugin, so one existing async test is skipped in the focused run.

Consequences:

- Python compile/pytest and JavaScript/TypeScript container execution remain blocked.
- Docker isolation, no-pull, timeout, cancellation, and cleanup need real daemon evidence.
- Persisted result reload, authorization, duplicate request, approval invalidation, and publication-policy integration remain blocked on a dedicated PostgreSQL `_test` database and isolated Redis.
- Authenticated browser, responsive, keyboard, screen-reader, refresh/history, and navigation-no-execution acceptance remain blocked on a fixture-backed stack.
- Durable user cancellation remains deliberately outside this batch; no unsupported Cancel API or button was introduced.

Every prior item is retained in `DAY_13_BATCH_BC_REMAINING_VERIFICATION.md`, now extended with the Batch D profiles.

## Shared implementation

The existing runtime registry now recognizes nine languages in deterministic order: Python, JavaScript, TypeScript, Java, Kotlin/JVM, Go, Rust, C, and C++. Recognition comes only from verified staged paths. Header-only native changes and Kotlin scripts remain visible as unsupported rather than being silently omitted.

Every new profile has a stable ID/version, exact toolchain contract, administrator-supplied immutable `sha256` image ID, exact server-owned argv, per-profile file/command/resource limits, offline/preinstalled-only dependency policy, and explicit unsupported cases. Missing or mutable image identities fail before Docker. A model, client, or repository cannot select an image, command, flag, timeout, environment, or resource budget.

The existing validated proposal workspace remains the only input. Protected path checks now apply at every path depth, including `.git`, `.env*`, `.ssh`, `.aws`, and `.github`. The source mount remains read-only. Compiler output uses a bounded `/scratch` tmpfs: `noexec` for compiler-only profiles and executable only for Go's approved test binary path. The runner remains `--network none`, `--pull never`, non-root, capability-dropped, no-new-privileges, read-only-root, PID/memory/CPU/output/time bounded, and cleanup-recorded.

The mixed-language planner now builds every eligible plan before starting any runner. If the complete proposal exceeds the existing 16-command total, every planned profile is recorded `budget_exceeded` and no container starts. The 90-second aggregate deadline is unchanged. This prevents early profiles from consuming the budget while later profiles disappear.

## Language increments

### Java

`java-javac` v1 supports at most 12 plain `.java` files and exact JDK-only `javac` compilation into `/scratch`. Annotation processing, implicit compilation, source-path discovery, Maven, Gradle, downloads, and mixed Java/Kotlin are disabled. Automated tests are not supported, so a successful compile remains tests `not_run`.

### Kotlin/JVM

`kotlin-jvm-kotlinc` v1 supports at most 12 plain `.kt` files and exact `kotlinc` output into `/scratch`. `.kts`, Android manifests/plugins, Gradle/Maven, mixed Java, downloads, and scripts fail closed. Android is not presented as supported. Automated tests are not supported.

### Go

`go-toolchain` v1 supports one bounded package with at most 12 `.go` files and an optional single simple `go.mod`. `go.work`, multiple modules/packages, dependency directives, CGO, network module resolution, and repository commands are rejected. It uses exact offline compile and `go test -json` phases. Measured per-test pass/fail/skip counts are parsed only from valid Go JSON events; malformed output produces unknown counts rather than fabricated totals.

### Rust

`rust-rustc` v1 intentionally supports exactly one standalone `.rs` source in compiler-only mode. Cargo, crates, external modules, include macros, path attributes, build scripts, and procedural-macro paths are rejected. This avoids Cargo's implicit dependency/build behavior until a separate threat review approves it.

### C

`c-gcc` v1 supports up to four `.c` translation units and 12 explicit `.h` files with fixed C17 warning flags. Only a reviewed standard-header allowlist and verified local headers are accepted. Make, CMake, external libraries, arbitrary flags, macro includes, missing/escaping includes, scripts, linking, and binary execution are unsupported.

### C++

`cpp-gxx` v1 is separate from C and supports up to four `.cc`/`.cpp`/`.cxx` translation units plus bounded native headers with fixed C++20 warning flags. Make, CMake, GoogleTest/Catch2, external libraries, arbitrary flags, linking, and binary execution are unsupported.

The per-language command and acceptance details are recorded in `DAY_13_COMPILED_LANGUAGE_ACCEPTANCE_MATRIX.md`.

## Result contract and UI

Testing evidence is additively advanced to schema version 4. Per-language evidence can now store all nine language identifiers, the `go_test` phase, toolchain identity, `unsupported_project` and `budget_exceeded` reasons, exact selected files/argv, compile/test statuses, image/profile identity, outputs, counts, timeout/cancellation, and cleanup evidence. Existing schema-version-1, version-2, and version-3 records remain readable because the added fields are optional/defaulted.

Aggregate semantics remain conservative:

- any failed phase or unconfirmed cleanup fails the language and aggregate result;
- missing dependencies are distinguished from compile/test failures where tool output is specific;
- Java, Kotlin, TypeScript, Rust, C, and C++ compile/type-check success does not become a test pass;
- Go passes only when its selected real test phase passes;
- unsupported, unavailable, over-budget, or not-run profiles prevent a false all-tests-passed result.

The existing Testing Agent Language Verification cards accept all nine types and show profile/version plus toolchain, compile/type-check status, automated-test status, reason, verified files/configs, and limitations. No decorative cards are created for undetected languages and no execution is triggered by navigation.

## Security findings

Deterministic tests cover immutable digest rejection, exact command reconstruction, forged command rejection, source/workspace binding, nested protected paths, read-only workspace plus bounded scratch construction, profile command/file budgets, unsupported dependency/project classification, no early execution on aggregate budget overflow, cleanup failure, and truthful compiler-only aggregation. Existing execution opt-in, ownership/run binding, duplicate-request guard, approval digest, failed-test publication block, not-run acknowledgement, human review, and explicit publication confirmation were not weakened.

Real proof of Linux capability dropping, no network, no pull, read-only mounts, tmpfs execution policy, resource enforcement, timeout kill, cancellation race handling, and orphan-free cleanup remains blocked on Docker.

## Verification actually executed

| Check | Result |
| --- | --- |
| Compiled profile/runner plus existing runtime/workspace/post-change focused suite | **99 passed, 20 skipped, 0 failed**; four pytest-plugin warnings |
| Source identity binding suite | **8 passed, 0 failed**; two pytest configuration warnings |
| Combined deterministic backend result | **107 passed, 20 skipped, 0 failed** |
| Final compiled-profile hardening rerun | **46 passed, 0 failed**; overlaps the combined count and is not double-counted |
| Python compilation of modified backend/AI modules | **Passed** |
| Frontend Node suite | **168 passed, 0 failed** |
| Frontend ESLint | **Passed** |
| Frontend production TypeScript/Vite build | **Passed**; existing large-chunk advisory only |
| Real compiled-language Docker fixtures | **12 skipped / blocked** by explicit gate, inaccessible daemon, and absent approved image IDs |
| Existing Python/web Docker fixtures | **7 skipped / blocked** for the same reason |
| Existing async Review/Documentation test | **1 skipped** because system pytest lacks the configured asyncio plugin |
| Full AI suite with normal plugin loading | **Not completed**; existing async tests stalled in this executor and were interrupted rather than repeatedly retried |
| PostgreSQL/Redis API integration | **Blocked**; safe isolated services unavailable |
| Authenticated browser acceptance | **Blocked**; fixture-backed service stack unavailable |

The skipped count is not a pass. No Docker output, image identity, runtime toolchain identity, database persistence, or browser result was fabricated.

## Provisioning recipes

Four recipes were added for administrator review: `jvm.Dockerfile`, `go.Dockerfile`, `rust.Dockerfile`, and `native.Dockerfile`. Each requires a caller-supplied digest-pinned approved base and checks the exact toolchain version during build. They install nothing and were not built here. Their use of `useradd` assumes an approved Debian-compatible base and must be validated as part of image approval.

## Files changed

- Runtime/profile core: `ai/execution/runtime_profiles.py`, `ai/execution/docker_runner.py`, `ai/execution/__init__.py`.
- Agent/evidence: `ai/agents/testing_agent/main.py`, `ai/agents/post_change_schemas.py`.
- Backend wiring/configuration: `backend/app/services/workflow_service.py`, `backend/app/core/config.py`, `backend/.env.example`.
- Backend tests: `test_compiled_runtime_profiles.py`, `test_compiled_docker_runner.py`, `test_post_change_agents.py`, `test_runner_contract.py`, `test_runtime_profile_runner.py`, and `test_web_runtime_profiles.py`.
- Runner recipes: `docker/test-runner/jvm.Dockerfile`, `go.Dockerfile`, `rust.Dockerfile`, and `native.Dockerfile`.
- Frontend contract/presentation/tests: `workflowApi.ts`, `PostChangePanel.tsx`, and `workflowRendering.test.mjs`.
- Documentation: this audit, the compiled acceptance matrix, and updates to the language matrix, remaining-verification register, and batch plan.

No migration or new dependency was added.

## Remaining risks and next safe action

The primary risk is unverified runtime behavior: tool availability, exact compiler behavior, Go file-list behavior/count parsing, image compatibility, and Docker isolation cannot be accepted from source tests alone. The safe follow-up is Batch E only after user authorization and only in an environment with administrator-approved immutable images, Docker Linux-engine access, a dedicated PostgreSQL `_test` database, isolated Redis, and fixture-backed browser access. Batch E was not started.

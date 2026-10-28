# Day 13 — Batch B/C Remaining Verification

Use a normal development environment with Docker Desktop Linux containers, dedicated `*_test` PostgreSQL database, isolated Redis database, and fixture accounts. Never use development/production data, live AI, or GitHub publication.

| Requirement | Implementation state | Test actually executed | Missing evidence | Blocker | Safe next action | Priority | Acceptance condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Python immutable image | Fail-closed digest config implemented | Digest/tag rejection unit tests | Local image identity | Docker engine denied; no approved image | Build documented Python image, inspect `.Id`, configure exact ID | P1 | Exact local ID verified and mismatch/missing cases fail closed |
| Python compile/pytest | Implemented | Mocked phases/aggregation | Real exit/output evidence | Docker engine denied | Run `DAY_13_PYTHON_RUNNER_VERIFICATION_CHECKLIST.md` | P1 | Compile success/failure and pytest success/failure pass in container |
| Docker isolation/no pull | Implemented | Command-boundary assertions | Daemon/runtime proof | Docker engine denied | Run gated Docker isolation fixtures and inspect daemon events | P1 | No network/pull/secrets/root/writable mount; limits effective |
| Timeout/cancellation/cleanup | Low-level attempt-scoped primitive implemented | Deterministic timeout, race, cleanup-failure tests | Real daemon termination/orphan evidence | Docker engine denied | Run timeout/cancel fixtures; filter only `devpilot.testing=true` labels | P1 | Exact container killed/removed; no unrelated container touched |
| Durable user cancellation | Deliberately not implemented | Architecture inspection | Persistent attempt lifecycle/API/worker ownership | No durable job infrastructure | Design separately before adding API/UI | P2 | Persisted authorized attempts prevent late revival/cross-run cancellation |
| JavaScript image/toolchain | Profile and provisioning recipe implemented | Digest/profile/plan tests | Verified Node 22.14.0 image | Docker engine denied | Build `web.Dockerfile` from approved digest-pinned base and inspect `.Id` | P1 | Exact image ID and tool versions recorded |
| JavaScript syntax | Implemented for bounded JS/MJS/CJS | Planner/module-mode tests | Real Node syntax success/failure | Docker engine denied | Run gated web Docker tests plus syntax-error fixture | P1 | Correct CJS/ESM outcomes and exact argv recorded |
| JavaScript built-in tests | Implemented for explicit staged test/spec files | Selection, aggregation, TAP-parser tests | Real pass/fail counts | Docker engine denied | Run gated Node built-in tests only | P1 | TAP counts and exit codes agree; no framework/package scripts run |
| TypeScript image/toolchain | Profile and recipe implemented | Digest/profile tests | Verified TypeScript 5.6.3 image | Docker engine denied | Use approved web image ID after toolchain inspection | P1 | Exact local ID and versions recorded |
| TypeScript config/type-check | Strict explicit-files contract implemented | Missing/invalid/escape/unsafe/TSX tests | Real tsc pass/fail/dependency evidence | Docker engine denied | Run gated type-check plus invalid/missing-type fixtures | P1 | No external reads/writes/downloads; errors classified truthfully |
| TypeScript tests | Explicitly unsupported | Aggregate/not-run tests | None claimed | No approved TS test runtime | Keep not-run until separately reviewed | P2 | UI/docs continue to distinguish type-check from tests |
| Mixed-language aggregation | Implemented with per-profile and total budgets | Ordering, failure, unavailable, unsupported, partial tests | Real multi-image execution | Docker engine denied | Execute bounded mixed fixture after all image IDs are configured | P1 | One failure/unavailable profile cannot aggregate to pass |
| Historical evidence | Additive v3 schema implemented | v1/v2 model/render tests | Persisted database reload | PostgreSQL unavailable | Insert v1/v2/v3 JSON fixtures in disposable `_test` DB | P1 | All versions reload and render without mutation |
| Approval binding | Complete testing object already hashed | Deterministic binding test | Persisted stale-approval transition | PostgreSQL unavailable | Run focused publication API tests in disposable DB | P1 | Any language/image/phase change invalidates prepared approval |
| Ownership/duplicate request | Existing locks and API checks preserved | Source inspection and existing deterministic contracts | Concurrent persisted API proof | PostgreSQL/Redis unavailable | Run fixture-user concurrency/cross-account API cases | P1 | One execution persists; other account receives denial |
| Frontend evidence | v3 types and language cards implemented | Rendering tests, Node suite/build/lint | Authenticated browser/network/viewport evidence | Backend services unavailable | Start fixture stack; inspect 1440/1024/768/390 and network | P2 | All states readable; navigation triggers no execution |
| Unsupported dependencies | Classified without installation | Python/JS/TS deterministic output/config tests | Real container missing-dependency cases | Docker engine denied | Run fixtures importing absent packages | P1 | Precise dependency-unavailable evidence; zero install/network attempts |
| Java compiler profile | Bounded JDK-only `javac` profile implemented | Exact-plan, digest, project rejection, forged-plan and aggregation tests | Real Java compile success/failure, image ID and tool version | Docker engine denied; no approved image | Approve/build `jvm.Dockerfile`, configure exact local ID, run gated fixtures | P1 | Exact Java toolchain/image and successful/failed compiler outputs recorded |
| Kotlin/JVM compiler profile | Plain JVM `kotlinc` profile implemented; Android/scripts fail closed | Exact-plan, Android/Gradle/mixed-source rejection and aggregation tests | Real Kotlin compile success/failure, image ID and tool version | Docker engine denied; no approved image | Approve/build `jvm.Dockerfile`, configure exact local ID, run gated fixtures | P1 | Plain JVM outcomes verified and Android remains unsupported |
| Go offline compile/tests | One-package offline compile and JSON-test profile implemented | Plan, module bounds, JSON count parser and aggregation tests | Real compile/test/no-test/failure/count output | Docker engine denied; no approved image | Approve/build `go.Dockerfile`, configure exact local ID, run gated fixtures | P1 | Exit states/counts agree and no module/network resolution occurs |
| Rust compiler profile | Standalone `rustc` compiler-only profile implemented | Exact-plan, Cargo/external-read rejection and aggregation tests | Real compile success/failure, image ID and tool version | Docker engine denied; no approved image | Approve/build `rust.Dockerfile`, configure exact local ID, run gated fixtures | P1 | Compiler outputs recorded; Cargo remains unsupported |
| C compiler profile | Bounded GCC C17 object compilation implemented | Exact-plan, include/build-tool/budget/forgery tests | Real compile success/failure and scratch/isolation proof | Docker engine denied; no approved image | Approve/build `native.Dockerfile`, configure exact local ID, run gated fixtures | P1 | Fixed flags and include boundary verified in real container |
| C++ compiler profile | Separate bounded G++ C++20 object compilation implemented | Exact-plan, include/build-tool/budget/forgery tests | Real compile success/failure and scratch/isolation proof | Docker engine denied; no approved image | Approve/build `native.Dockerfile`, configure exact local ID, run gated fixtures | P1 | Fixed flags and include boundary verified in real container |
| Schema v4 compatibility | Additive toolchain/compiled-language evidence implemented | Model and frontend historical compatibility tests | Persisted v1/v2/v3/v4 reload | PostgreSQL unavailable | Insert versioned fixtures in a disposable `_test` database | P1 | Every version reloads without mutation or fabricated fields |
| Compiled mixed-language budget | Two-pass, 16-command fail-before-run planner implemented | Over-budget no-run and independent-result tests | Real multi-image ordering/deadline/partial result evidence | Docker engine denied | Run bounded nine-language/mixed fixtures with approved images | P1 | No profile is omitted and no early profile starts when total is over budget |
| Compiled scratch/output isolation | Separate bounded `/scratch`; `noexec` except Go test profile | Docker argv, nested protected path and cleanup tests | Real mount permissions, resource enforcement and cleanup | Docker engine denied | Inspect real mounts and run write/execute/timeout probes in gated fixtures | P1 | Source stays read-only; only approved output execution is possible |

## Batch D carryover result (2026-10-27)

The existing Batch B/C requirements were reviewed once and retained above. Deterministic Batch D and carryover tests passed, but the environment did not remove any external acceptance blocker: Docker Linux-engine access was denied, PostgreSQL and Redis were unreachable, and no fixture-backed authenticated browser stack could be started. No host compiler fallback, mutable image, development database, or repeated daemon retry was used.

The Batch D focused backend runs produced **107 passed, 20 skipped, 0 failed** in total. The skipped cases comprise 12 new compiled Docker fixtures, seven existing Python/web Docker fixtures, and one existing async test unavailable under the system pytest plugin set. Frontend verification produced **168 passed, 0 failed**, plus successful lint and production build. These results establish deterministic contract coverage only, not real runtime or persisted integration acceptance.

## Approved local commands

Follow the existing Python checklist for Python. For web profiles, build only after approving the digest-pinned Node base:

```powershell
docker build --pull=false --build-arg NODE_BASE_IMAGE=node:22.14.0-slim@sha256:<administrator-verified-base-digest> -f docker/test-runner/web.Dockerfile -t devpilot-web-runner:day13 .
$webImageId = docker image inspect --format '{{.Id}}' devpilot-web-runner:day13
if ($webImageId -notmatch '^sha256:[0-9a-f]{64}$') { throw 'Web runner image ID is not immutable.' }
$env:TEST_RUNNER_JAVASCRIPT_IMAGE_DIGEST = $webImageId
$env:TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST = $webImageId
$env:RUN_WEB_DOCKER_RUNNER_TESTS = '1'
```

Then run only the deterministic gated fixtures. Do not substitute the mutable tag in application configuration and do not use broad container cleanup commands.

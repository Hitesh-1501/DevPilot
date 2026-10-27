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

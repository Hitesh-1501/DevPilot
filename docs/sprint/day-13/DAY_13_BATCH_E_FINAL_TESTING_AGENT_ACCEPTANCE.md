# Day 13 Batch E — Final Testing Agent Acceptance

Date: 2026-10-28  
Branch: `codex/day-13-testing-agent-finalization`  
Baseline: `b4c9de9 add automated test execution for nine languages`  
Verdict: **PARTIAL ACCEPTANCE — Java/Kotlin and authenticated browser verification pending**

Current disposition (2026-10-29): **DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED** because the development laptop has 8 GB RAM. This does not replace or upgrade the historical Batch E verdict; all skipped and blocked checks remain pending.

## Final recovery reconciliation

The recovery audit preserved this verdict. It reran **132 focused backend/runtime tests**, **168 frontend tests**, production build, ESLint, Python compilation, and `git diff --check`. No approved JVM runner was present. See `DAY_13_FINAL_RECOVERY_AND_GAP_CLOSURE_AUDIT.md` and `DAY_13_MASTER_REQUIREMENT_ACCEPTANCE_MATRIX.md`.

## Safety and environment

- Docker Desktop Linux engine 29.7.2 was available.
- No live AI provider, GitHub write, publication, host execution of generated code, development database, or development Redis instance was used.
- Registry access was explicitly authorized before provisioning runner images.
- PostgreSQL and Redis acceptance used only `devpilot-d13e-postgres-test` and `devpilot-d13e-redis-test` on isolated localhost ports. PostgreSQL used a disposable tmpfs database named `devpilot_d13e_test`; Redis used DB 15. Both containers were removed after verification.
- The database reached Alembic head `d1e2f3a4b5c6`.
- Authenticated browser acceptance was not run because no safe fixture-backed authenticated browser session was available. No screenshots are claimed.

## Reproduced defects and fixes

### D13E-001 — Scratch data vanished between phase containers

The local-driver tmpfs volume was destroyed when the first phase container released the last mount. A later phase therefore could not read compiler output from `/scratch`.

The runner now starts one bounded, source-free lifetime container for the exact attempt. It mounts only that attempt's scratch volume read-only and keeps the tmpfs alive while phase containers execute. It has no network, source mount, writable root, capabilities, or secrets; it is removed before the exact volume. A real Docker regression writes in one container and reads in the next.

### D13E-002 — Go JSON parser accepted non-object JSON

Valid JSON values such as `null`, arrays, strings, and numbers reached dictionary access. The parser now ignores every non-object JSON line and records counts only from recognized Go test event objects.

### D13E-003 — Go profile could not compile inside its original envelope

Real Go 1.24.1 execution exposed three constraints: module mode required unavailable module context, the 16 MiB scratch filled while compiling standard packages, and half a CPU was too slow for the phase deadline. The bounded offline profile now uses `GO111MODULE=off`, `GOMAXPROCS=2`, `GOFLAGS=-p=1`, one CPU, a 128 MiB tmpfs, and a 60-second phase deadline. Network, module download, CGO, repository commands, and arbitrary flags remain disabled.

### D13E-004 — API fixtures no longer satisfied the production source-identity gate

The workflow/publication API fixture created approved plans without the now-required branch and revision. The production gate correctly rejected them. The fixture now persists `main` and the deterministic 40-character revision on both analysis and plan; regenerated V2 copies that immutable identity. No production authorization check was weakened.

## Real Docker evidence

Provisioned through reviewed recipes from registry-digest-pinned official bases:

| Runner | Immutable local image ID | Result |
| --- | --- | --- |
| Python 3.13 / pytest 8.3.4 | `sha256:8df774bb7cf4069f30a8c246f99a4c3600b99fdbfcf7bfa316789150eb11bca4` | PASS |
| Node 22.14.0 / TypeScript 5.6.3 | `sha256:81d3d0e223d777f93fe95b2b488c56b44099e7f4d305ab86fe5f00f8615cbe30` | PASS |
| Go 1.24.1 | `sha256:a63d01544a23f3d3755ee0686efe7f387ff17817e30abf37f6d897c05cdce0a4` | PASS after D13E-003 |
| Rust 1.85.0 | `sha256:4a565198fe85481ccf0d1e691250abb28367794a4b1d792631d35d401f1594ae` | PASS |
| GCC/G++ 14.2.0 | `sha256:098e684186f788d3649253341faae60eb8a7c70654aaa3438a57e91da0a27ef4` | PASS |
| OpenJDK 21.0.6 + Kotlin 2.1.10 | Not provisioned: no reviewed combined base was supplied | BLOCKED |

Final combined real-Docker command: **26 passed, 8 skipped in 380.29 seconds**. The eight skips are the four Java and four Kotlin fixtures. No labelled runner container or scratch volume remained afterward.

## Persisted integration evidence

- Initial workflow/publication API run: 4 passed, 62 failed because the stale fixture lacked source identity.
- After D13E-004: **66 passed** against the disposable PostgreSQL/Redis services.
- Verified workflow start/history, source binding, ownership, retry/failure evidence, post-change results, publication prerequisites, idempotency and remote-write safeguards using deterministic mocks.

## Other verification

| Check | Result |
| --- | --- |
| Focused deterministic Testing Agent/runtime suites | **132 passed** (16 + 60 + 23 + 10 + 6 + 9 + 8) |
| Frontend Node tests | **168 passed** |
| Frontend production build | PASS; existing large-chunk warning only |
| Frontend ESLint | PASS |
| `python -m compileall -q ai backend/app` | PASS |
| `git diff --check` | PASS; line-ending conversion warnings only |
| Broad sandboxed AI collection | NOT RUN to completion: Windows asyncio socket-pair creation stalled in the managed network sandbox; affected deterministic async file passed 9/9 with the required local socket permission |
| Authenticated browser/responsive acceptance | BLOCKED — no safe fixture-backed authenticated browser session |

## Files changed

- `ai/execution/docker_runner.py`
- `ai/execution/runtime_profiles.py`
- `backend/app/tests/ai/workflow/test_compiled_docker_runner.py`
- `backend/app/tests/ai/workflow/test_compiled_runtime_profiles.py`
- `backend/app/tests/ai/workflow/test_docker_runner.py`
- `backend/app/tests/ai/workflow/test_runtime_profile_runner.py`
- `backend/app/tests/api/test_workflows_api.py`
- Day 13 acceptance reports and matrices listed in this directory

## Acceptance decision

Python, JavaScript, TypeScript, Go, Rust, C, and C++ have real digest-bound Docker evidence. Persisted API/database acceptance, frontend tests, build, lint, and compilation pass. Java and Kotlin remain implemented but runtime verification pending because no reviewed combined JVM runner base exists. Browser evidence is also pending. Day 13 therefore cannot be called fully accepted.


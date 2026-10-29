# Day 13 Master Requirement Acceptance Matrix

Date: 2026-10-28  
Branch: `codex/day-13-testing-agent-finalization`  
Baseline: `b4c9de9 add automated test execution for nine languages`

Current disposition (2026-10-29): **DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED** due to the 8 GB development-laptop resource constraint. Requirement-level evidence and statuses below are preserved; no pending row is promoted to PASS.

This matrix reconciles the active checkout, Batches A–E reports, current tests, and rerun evidence. Historical prose is not treated as proof when it conflicts with the checkout. `RESOLVED` requires executed evidence; `IMPLEMENTED — VERIFICATION PENDING` means the code and deterministic contract exist but required runtime/browser evidence is absent; `BLOCKED` identifies an external prerequisite.

## Cross-batch requirements

| ID | Batch | Priority | Requirement | Implementation / test location | Executed evidence | Gap / corrective action | Status | Acceptance criterion |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D13-A01 | A | P0 | Testing input comes only from trusted, validated proposals at the pinned revision | `ai/agents/testing_agent/workspace.py`; workspace and source-identity tests | Focused workspace/source suite passed in the 132-test rerun | Browser presentation not independently exercised | RESOLVED | Forged task, path, baseline, digest, dependency, or revision is rejected |
| D13-A02 | A | P0 | No arbitrary host or repository command execution | runtime registry; `docker_runner.py`; runner-contract tests | Exact-plan/argv tests passed; real Docker uses server plans | None for seven verified profiles | RESOLVED | Repository/model cannot choose image, argv, script, flags, or host fallback |
| D13-A03 | A | P0 | Docker isolation and bounded resources | `docker_runner.py`; real Docker fixtures | Recovery rerun: 26 passed, 8 expected Java/Kotlin skips in 193.01s | JVM runtime absent | PARTIAL | Network off, read-only source/root, non-root, limits, bounded output and cleanup verified per profile |
| D13-A04 | A | P1 | Explicit opt-in; navigation never executes tests | workflow service/API; frontend workflow tests | 168 frontend tests and API suite evidence | Authenticated browser pending | IMPLEMENTED — VERIFICATION PENDING | Only explicit mutation with `execute_tests` starts the runner |
| D13-A05 | A | P0 | Testing and publication approvals remain separate | workflow/publication service and digest tests | Deterministic and 66-test persisted API evidence | Authenticated browser pending | RESOLVED | Failed tests block; not-run requires acknowledgement; publish still separately approved/confirmed |
| D13-B01 | B | P0 | Immutable administrator-owned Python image | `runtime_profiles.py`; config; runner | Python real Docker passed with image `8df774…1bca4` | None | RESOLVED | Local inspected image ID exactly matches configured sha256 and `--pull never` |
| D13-B02 | B | P1 | Python compilation and bounded pytest | Python profile and runner tests | Real pass/fail Docker fixtures; deterministic profile tests | Dependencies remain intentionally preinstalled-only | RESOLVED | Compile and selected tests are separate, truthful phases |
| D13-B03 | B | P1 | Evidence v2 remains backward compatible | post-change schemas/frontend/API tests | Deterministic historical-schema tests passed | None | RESOLVED | Old JSON remains readable and new phase/image/cleanup evidence persists |
| D13-B04 | B | P1 | Timeout, cancellation primitive, and cleanup | runner plus timeout/cancellation tests | Deterministic races and real timeout/cleanup fixtures passed for provisioned profiles | No durable cross-worker Cancel API by design | RESOLVED | Exact attempt is killed/removed; no false terminal replacement |
| D13-C01 | C | P1 | JavaScript syntax and explicit Node tests | web profile; web Docker tests | Node 22.14.0 image `81d3d0…be30`; real fixtures passed | No npm/framework scripts by design | RESOLVED | Exact bounded `node --check` and named built-in tests only |
| D13-C02 | C | P1 | TypeScript bounded project type-check | TS profile/config validation | TypeScript 5.6.3 real Docker fixtures passed | Automated TS test framework unsupported | RESOLVED | Safe root tsconfig/files only; type-check never reported as tests passed |
| D13-C03 | C | P0 | Mixed-language detection and truthful aggregation | Testing Agent/runtime profiles | Deterministic mixed pass/fail/unavailable/budget tests passed | Full nine-language real mixed run blocked by JVM image | IMPLEMENTED — VERIFICATION PENDING | Every detected language is reported; no passing profile hides failure/unavailability |
| D13-C04 | C | P1 | Evidence v3 and frontend language cards | schemas, API types, `PostChangePanel.tsx` | 168 frontend tests/build/lint passed | Real authenticated rendering pending | IMPLEMENTED — VERIFICATION PENDING | Historical evidence remains readable and current per-language status is accurate |
| D13-D01 | D | P1 | Java compile and bounded main-entry tests | Java profile and compiled tests | Deterministic plan/forgery/aggregation tests pass | No approved JDK 21.0.6 + Kotlin 2.1.10 image | BLOCKED | Real pass/compile-fail/test-fail/timeout/cleanup fixtures pass on approved image |
| D13-D02 | D | P1 | Kotlin/JVM compile and bounded main-entry tests | Kotlin profile and compiled tests | Deterministic tests pass | Same approved combined JVM image absent | BLOCKED | Exact Kotlin 2.1.10/JDK 21.0.6 real fixtures pass |
| D13-D03 | D | P1 | Go offline compile and real tests | Go profile/parser/runner tests | Go 1.24.1 image `a63d01…e0a4`; real fixtures pass | None | RESOLVED | Offline package compiles/tests and valid JSON events alone produce counts |
| D13-D04 | D | P1 | Rust standalone compile and bounded main tests | Rust profile/compiled Docker tests | Rust 1.85.0 image `4a5651…4ae`; real fixtures pass | Cargo intentionally unsupported | RESOLVED | Exact standalone source compiles and selected entry tests run |
| D13-D05 | D | P1 | C compile and bounded main tests | C profile/compiled Docker tests | GCC 14.2.0 image `098e68…7ef4`; real fixtures pass | External build systems/libraries unsupported | RESOLVED | Fixed C17 flags, verified includes, bounded entry tests |
| D13-D06 | D | P1 | C++ compile and bounded main tests | C++ profile/compiled Docker tests | Same immutable GCC/G++ image; real fixtures pass | External frameworks unsupported | RESOLVED | Fixed C++20 flags and truthful test evidence |
| D13-D07 | D | P0 | Nested protected-path and aggregate-budget fail-closed behavior | workspace/profile tests | Deterministic security/budget tests in 132-test set pass | None | RESOLVED | No container starts for invalid/protected/over-budget complete proposal |
| D13-D08 | D | P1 | Evidence v4 for all nine languages | schemas/API/frontend tests | Deterministic and frontend tests pass | Browser persistence display pending | IMPLEMENTED — VERIFICATION PENDING | v1–v4 readable; reason/status/toolchain/phase evidence retained |
| D13-E01 | E | P0 | Scratch survives multi-container phases without writable host source | `docker_runner.py`; `test_docker_runner.py` | Real cross-phase write/read regression passed | None | RESOLVED | Source-free bounded keeper preserves only exact scratch and is removed first |
| D13-E02 | E | P1 | Go JSON parser ignores non-object JSON | `_go_test_counts`; parser regression | Deterministic regression passed | None | RESOLVED | Null/array/string/number lines cannot crash or fabricate counts |
| D13-E03 | E | P1 | Go succeeds inside a safe usable envelope | Go profile resource/env changes | Real Go pass/fail Docker fixtures passed | None | RESOLVED | Module/network/CGO remain off; bounded CPU/tmpfs/deadline suffice |
| D13-E04 | E | P0 | Persisted API fixture satisfies immutable source identity | `test_workflows_api.py` | 66 persisted API tests passed against disposable PostgreSQL/Redis | Recovery rerun not repeated; prior isolated evidence retained | RESOLVED | V1/V2 plans and run bind exact branch/revision without weakening production gate |
| D13-E05 | E | P0 | Persisted results, ownership, idempotency, publication safeguards | workflow API integration | 66 passed at Alembic head `d1e2f3a4b5c6` on disposable services | Browser still pending | RESOLVED | Refresh/history and authorization use saved rows; remote writes remain mocked |
| D13-E06 | E | P1 | Authenticated Testing Agent browser acceptance | frontend workflow UI | Node tests/build/lint pass | No safe fixture-backed authenticated session | BLOCKED | Verify persisted results, retry, refresh/history, keyboard and 1440/1024/768/390 layouts |
| D13-E07 | E | P0 | No residual containers/volumes or development-data mutation | labels/cleanup checks and disposable service names | Recovery post-run queries returned no labelled container or volume | Local runner images intentionally retained | RESOLVED | No `devpilot.testing=true` or `devpilot.day13e=true` runtime resource remains |

## Totals

- Requirements checked: **27**
- `RESOLVED`: **19**
- `IMPLEMENTED — VERIFICATION PENDING`: **5**
- `BLOCKED`: **3**
- `OPEN`: **0**

The three blocked rows are Java real Docker, Kotlin real Docker, and authenticated browser acceptance. The five verification-pending rows also remain pending, including mixed-language runtime aggregation and authenticated UI/evidence validation. Consequently Day 13 is **DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED**, not complete nine-language acceptance.

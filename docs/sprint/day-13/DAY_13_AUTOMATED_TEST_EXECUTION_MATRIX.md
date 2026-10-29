# Day 13 — Nine-Language Automated Test Execution Matrix

> **Current state (2026-10-28 recovery audit):** deterministic contracts pass for all nine languages; real digest-bound Docker evidence exists for seven. Java/Kotlin real execution remains blocked by the absent reviewed JVM image.

> **Deferral (2026-10-29): DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED.** Java/Kotlin and full mixed nine-language runtime verification remain pending; no additional images or resource-heavy tests should run until explicitly resumed.

## Status

All nine languages have a bounded automated-test path in source and deterministic tests. Batch E real-Docker verification passed for Python, JavaScript, TypeScript, Go, Rust, C and C++. Java/Kotlin remain pending because no reviewed combined JDK 21.0.6/Kotlin 2.1.10 base was available.

| Language | Validation / compile | Test discovery | Exact test invocation | Protocol / framework | Counts | Dependencies and exclusions | Deterministic evidence | Real Docker evidence | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Python | `compileall` over staged workspace | `test_*.py` / `*_test.py`, max 12 | `python -m pytest -q -p no:cacheprovider <tests>` | Preinstalled pytest 8.3.4 | Reliable pytest summary counts when present | No pip/install/network; approved image imports only | Pass/failure/no-test/parser/timeout/cross-phase scratch/cleanup pass | PASS | **Verified** |
| JavaScript | One `node --check` per `.js`/`.mjs`/`.cjs`, max 12 | Explicit test/spec filename convention, max 8 | `node --test --test-reporter=tap <tests>` | Node 22 built-in test runner | Reliable TAP summary counts | No npm/npx/package scripts/Jest/Vitest/Mocha | CJS/ESM, TAP, aggregation, forgery and gated fixtures pass | PASS | **Verified** |
| TypeScript | Strict explicit `tsconfig.json` type-check, then fixed CommonJS ES2022 emit to scratch | `.test.ts`, `.spec.ts`, `_test.ts`, `test_*.ts`, max 4 | `node /scratch/typescript/<test>.js` | Bounded staged entry-point program | Unknown by design; exit status only | Verified relative staged imports only; no TSX tests, Node/package imports, loaders, scripts or installs | Exact emit/run, unsafe rejection, no-test and aggregate fixtures pass | PASS | **Verified** |
| Java | JDK-only `javac` into scratch, max 12 sources | `*Test.java`/`test_*.java`, max 4, matching class plus `public static void main` | `java -cp /scratch <qualified-class>` | Bounded Java main-entry protocol, not JUnit | Unknown by design; exit status only | No JUnit/Maven/Gradle/downloads; JDK classes only | Exact class/package/entry plan, no-entry rejection, aggregate and gated fixtures pass | Blocked | **Implemented — real execution pending** |
| Kotlin/JVM | Plain JVM `kotlinc` into one scratch jar, max 12 sources | `*Test.kt`/`test_*.kt`, max 4, top-level `fun main` | `kotlin -classpath /scratch/devpilot-kotlin.jar <FileKt>` | Bounded Kotlin main-entry protocol | Unknown by design; exit status only | No Android, `.kts`, Gradle, Maven, downloaded libraries | Exact package/file-facade plan, no-entry/Android rejection, aggregate and gated fixtures pass | Blocked | **Implemented — real execution pending** |
| Go | Offline `go test -c` for one package, max 12 files | `_test.go` containing `func Test…(*testing.T)` | `go test -json -count=1 -timeout=20s <files>` | Go standard testing package | Reliable per-test JSON pass/fail/skip counts | Module/workspace/proxy/sumdb off; no dependencies/CGO; 1 CPU/128 MiB scratch/60-second phase | Detection, parser hardening, resource bounds and real pass/fail fixtures pass | PASS | **Verified** |
| Rust | Standalone `rustc`; `--test` when tests exist | One `.rs` source containing `#[test]` | `/scratch/devpilot-rust-test --test-threads=1` | Rust built-in test harness | Reliable final harness pass/fail/ignored summary | No Cargo/crates/modules/include macros/build scripts/proc macros | Exact compile/run, parser, external-read rejection and real fixtures pass | PASS | **Verified** |
| C | Fixed GCC C17 warnings; object compile without tests or link one bounded test binary | Exactly one named test `.c` with `main()` | `/scratch/devpilot-c-test` | Process exit protocol | Unknown by design; exit status only | Standard allowlist + staged headers; no Make/CMake/external libs/flags/scripts | Exact link/run, rejection and real pass/fail fixtures pass | PASS | **Verified** |
| C++ | Fixed G++ C++20 warnings; object compile without tests or link one bounded test binary | Exactly one named test `.cc`/`.cpp`/`.cxx` with `main()` | `/scratch/devpilot-cpp-test` | Process exit protocol | Unknown by design; exit status only | Standard allowlist + staged headers; no Make/CMake/GoogleTest/Catch2/external libs | Exact link/run, rejection and real pass/fail fixtures pass | PASS | **Verified** |

## Shared evidence semantics

- A phase is a test only when its test command actually ran in the isolated runner.
- Compiler/type-check success without an eligible test remains `not_run` / `no_tests`.
- Java, Kotlin, TypeScript, C, and C++ entry protocols report suite process success/failure but never invent individual test counts.
- Python, Node TAP, Go JSON, and Rust harness counts are persisted only when their recognized summaries are present.
- One failed, unavailable, unsupported, over-budget, timed-out, cancelled, or untested profile prevents an all-tests-passed aggregate.
- Existing evidence schema v4 remains additive and stores phase, selected files, exact argv, exit/duration/output, truncation, measured-or-unknown counts, image/profile/toolchain, source/workspace binding, and cleanup evidence.

## Mixed-language budget

A minimal one-test-per-language plan contains 19 phases. The prior 16-command aggregate ceiling could never execute all nine languages, so the completion pass raises only that ceiling to 24 while preserving the 90-second aggregate deadline and all per-profile limits. A plan above 24 is classified `budget_exceeded` before any container starts. A deterministic regression covers both the 19-phase nine-language plan and the fail-before-run over-budget case.

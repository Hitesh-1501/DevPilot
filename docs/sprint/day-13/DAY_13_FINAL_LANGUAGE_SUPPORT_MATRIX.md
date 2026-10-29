# Day 13 — Final Language Support Matrix

Evidence date: 2026-10-28

Current disposition (2026-10-29): **DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED**. Existing per-language evidence is unchanged. Java/Kotlin verification will resume only after approved immutable images and adequate resources are available.

Recovery status: deterministic contracts pass for all nine languages; Python, JavaScript, TypeScript, Go, Rust, C and C++ retain real digest-bound evidence. Java/Kotlin remain runtime-verification pending because no reviewed exact-version combined JVM image exists locally. See `DAY_13_MASTER_REQUIREMENT_ACCEPTANCE_MATRIX.md`.

| Language | Bounded capability | Deterministic | Real Docker | Final verdict |
| --- | --- | --- | --- | --- |
| Python | `compileall`; selected pytest 8.3.4 tests | PASS | PASS | **PASS** |
| JavaScript | per-file syntax; selected Node 22 built-in tests | PASS | PASS | **PASS** |
| TypeScript | strict explicit type-check; bounded emit/entry tests | PASS | PASS | **PASS** |
| Java | JDK-only compile; bounded `main` entry tests | PASS | Not run: no reviewed JDK 21.0.6 + Kotlin base | **IMPLEMENTED — VERIFICATION PENDING** |
| Kotlin/JVM | plain JVM compile; bounded top-level `main` tests | PASS | Not run: no reviewed combined JVM base | **IMPLEMENTED — VERIFICATION PENDING** |
| Go | one offline package; standard test JSON protocol | PASS | PASS after bounded resource correction | **PASS** |
| Rust | one standalone source; built-in test harness | PASS | PASS | **PASS** |
| C | bounded C17 sources; one process-exit test entry | PASS | PASS | **PASS** |
| C++ | bounded C++20 sources; one process-exit test entry | PASS | PASS | **PASS** |

## Shared limits

All PASS claims are limited to validated proposal files bound to a pinned source revision. Images and argv are server-owned; execution uses no network, package installation, shell, Docker socket, repository write mount, or secrets. Containers are non-root with a read-only root, dropped capabilities, bounded CPU/memory/pids/tmpfs/output/time, and exact cleanup. No entry-protocol language invents individual test counts.

This is not a full-repository build matrix. Android, Gradle, Maven, npm scripts, Cargo, CMake, Make, external packages, generated files, and arbitrary repository commands remain unsupported.


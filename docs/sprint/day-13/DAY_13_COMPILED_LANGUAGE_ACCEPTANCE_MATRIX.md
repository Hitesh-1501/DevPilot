# Day 13 — Compiled Language Acceptance Matrix

> **Current state (2026-10-28 recovery audit):** Go, Rust, C and C++ retain real Docker acceptance. Java and Kotlin remain implemented and deterministically tested but runtime-blocked pending an approved exact-version JVM image.

> **Deferral (2026-10-29): DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED.** Java/Kotlin status remains verification-pending; no PASS is inferred from deterministic coverage.

## Acceptance labels

- **Implemented — verification pending:** the bounded profile, deterministic planner, fail-closed validation, persistence contract, and tests exist, but the real image/toolchain was not executed in Docker.
- **Blocked:** the current executor cannot supply the required external evidence.
- **Pass:** the profile passed its approved immutable-image Docker success/failure fixtures.

Batch E obtained Docker access and executed Go, Rust, C and C++ through immutable local images built from registry-digest-pinned bases. Java/Kotlin remain pending because no reviewed combined JDK 21.0.6/Kotlin 2.1.10 base was supplied.

| Language | Detection and supported subset | Profile / toolchain contract | Exact server-owned phase | Tests | Dependency policy and exclusions | Deterministic evidence | Docker evidence | Final status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Java | Up to 12 staged `.java` files; plain JDK-only sources | `java-javac` v1 / OpenJDK `javac 21.0.6`; administrator-configured `sha256` image ID | Compile with fixed `javac`; run up to four named test classes containing `public static void main` using fixed `java -cp /scratch <class>` | Bounded main-entry protocol; exit status only, not JUnit | JDK classes only; rejects Maven, Gradle, downloads, scripts, frameworks and client flags | Exact argv, class/package/entry validation, no-test, failure aggregation, forgery, cleanup and gated pass/fail fixtures passed | Blocked: daemon access denied and no approved local image ID | **Implemented — real execution pending** |
| Kotlin/JVM | Up to 12 staged `.kt` files; plain JVM only | `kotlin-jvm-kotlinc` v1 / Kotlin `2.1.10`, JDK `21.0.6`; administrator-configured `sha256` image ID | Compile to one fixed jar; run up to four named top-level `fun main` tests using fixed `kotlin -classpath ... <FileKt>` | Bounded main-entry protocol; exit status only | Rejects `.kts`, Android, Gradle, Maven, downloads, scripts and external frameworks | Exact facade/entry argv, Android/build-tool rejection, no-test, aggregation, forgery, cleanup and gated pass/fail fixtures passed | Blocked: daemon access denied and no approved local image ID | **Implemented — real execution pending** |
| Go | At most 12 `.go` files in one package; optional single bounded `go.mod` | `go-toolchain` v1 / Go `1.24.1`; immutable image `sha256:a63d…e0a4` | Compile: `go test -c -o /scratch/devpilot-go.test <files>`; test: fixed JSON command | Bounded single-package offline subset | Module/workspace/proxy/sumdb off, no dependencies/CGO, fixed concurrency and resource envelope | Deterministic parser/resource/rejection contracts pass | Real compile/test success and failure PASS | **PASS** |
| Rust | Exactly one standalone staged `.rs` source | `rust-rustc` v1 / `rustc 1.85.0`; immutable image `sha256:4a565…94ae` | Metadata compile or exact built-in harness | Rust built-in harness with parsed summary | Standard library only; Cargo/crates/includes rejected | Deterministic contracts pass | Real compile/test success and failure PASS | **PASS** |
| C | Up to four staged `.c` units and 12 headers | `c-gcc` v1 / GCC `14.2.0`; immutable image `sha256:098e6…7ef4` | Fixed C17 compile/link/run | Process-exit protocol; counts unknown | Allowlisted headers; Make/CMake/external flags rejected | Deterministic contracts pass | Real compile/test success and failure PASS | **PASS** |
| C++ | Up to four staged C++ units and 12 headers | `cpp-gxx` v1 / G++ `14.2.0`; immutable image `sha256:098e6…7ef4` | Fixed C++20 compile/link/run | Process-exit protocol; counts unknown | Allowlisted headers; Make/CMake/frameworks rejected | Deterministic contracts pass | Real compile/test success and failure PASS | **PASS** |

## Shared boundary

All six profiles consume only the existing validated proposal workspace bound to the pinned source revision and workspace digest. Source is mounted read-only. Compiler outputs use one exact attempt-scoped, bounded Docker scratch volume shared only across that profile's phases, so compiled output can reach the following test phase. It is `noexec` unless the approved profile needs to execute a generated Go, Rust, C, or C++ test binary. The exact volume is labelled and removed in the runner's `finally` path. Docker remains network-disabled, pull-disabled, non-root, capability-dropped, and resource-limited. Exact plans are rebuilt server-side before launch.

Compilation is not automated testing. Every profile remains top-level `not_run` when no eligible test is selected. Go and Rust persist measured counts only from their recognized test protocols. Java, Kotlin/JVM, C and C++ can report suite process success/failure only after the approved entry point executes, and intentionally keep individual counts unknown.

## Required acceptance follow-up

Java/Kotlin still require the reviewed combined JVM base and their gated fixtures. Go, Rust, C and C++ completed this follow-up in Batch E. See `DAY_13_FINAL_PENDING_VERIFICATION.md`.

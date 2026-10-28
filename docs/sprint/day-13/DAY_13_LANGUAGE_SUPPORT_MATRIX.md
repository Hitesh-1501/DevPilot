# Day 13 — Testing Agent Language Support Matrix

## Status definitions

- **Verified:** the capability was executed successfully in the current accepted environment.
- **Implemented — verification pending:** code and deterministic contracts exist, but the real container path was not executed in this batch.
- **Recognition only:** the agent can describe the language but cannot execute it.
- **Not implemented:** no approved detection/profile/command path exists.

Batch D deterministically verifies all nine profile contracts, but no language is marked fully Docker-verified because Docker Desktop Linux engine access is still denied. Historical reports remain supporting evidence only.

## Matrix

| Language | Current detection evidence | Compile/type-check | Test execution | Dependency policy | Project scope | Current status | Required implementation work |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Python | Changed `.py`; test names `test_*.py` / `*_test.py` | Server-generated `compileall` over bounded workspace | Server-generated pytest on at most 12 staged test files | No install; approved image tools/imports only | Bounded multi-file proposal workspace; not a full repository suite | Implemented and deterministically verified; real Docker BLOCKED | Provision and verify immutable local image ID; run the real Docker checklist |
| JavaScript | Verified changed `.js`, `.mjs`, `.cjs`; module mode follows extension or nearest staged `package.json` | Exact `node --check <file>` for at most 12 staged files | Node built-in test runner with TAP reporter on at most 8 explicitly named staged test/spec files | No npm/npx/scripts/install; built-ins and approved image tools only | Bounded proposal workspace, not framework suites | Implemented and deterministically verified; real Docker BLOCKED | Provision verified Node 22.14.0 image ID and run gated Docker fixtures |
| TypeScript | Verified changed `.ts`/`.tsx` plus strict staged root `tsconfig.json` with explicit complete `files` list | Exact type-check; bounded test subset emits fixed CommonJS ES2022 into scratch | Exact Node execution for at most 4 named `.ts` entry tests; counts unknown | Verified relative staged imports only; no loaders/packages/downloads/TSX tests | At most 12 explicitly enumerated sources; test emission rejects unsafe config | Implemented and deterministically verified; real Docker BLOCKED | Provision verified TypeScript/Node image ID and run gated pass/fail fixtures |
| Java | Verified staged `.java`; Maven/Gradle evidence unsupported | Exact JDK-only `javac` into isolated shared scratch | Up to 4 named test classes with matching class and `public static void main`; counts unknown | JDK classes only; no JUnit/Maven/Gradle/downloads | At most 12 plain Java files; cross-language dependencies fail truthfully | Implemented and deterministically verified; real Docker BLOCKED | Provision verified OpenJDK 21.0.6 image ID and execute gated pass/fail fixtures |
| Kotlin/JVM | Verified staged `.kt`; `.kts`, Android and Gradle/Maven rejected | Exact `kotlinc ... -d /scratch/devpilot-kotlin.jar` | Up to 4 named files with top-level `fun main`; counts unknown | Preinstalled Kotlin/JDK standard libraries only | At most 12 plain Kotlin/JVM files; Android explicitly unsupported | Implemented and deterministically verified; real Docker BLOCKED | Provision verified Kotlin 2.1.10/JDK 21.0.6 image ID and execute gated pass/fail fixtures |
| Go | Verified staged `.go`; optional bounded `go.mod`; one package directory | Exact offline `go test -c` into executable scratch | Exact `go test -json` for explicit staged files when `_test.go` exists | `GOPROXY=off`, `GOSUMDB=off`, no module dependencies, workspaces or CGO | At most 12 files in one package | Implemented and deterministically verified; real Docker BLOCKED | Provision verified Go 1.24.1 image ID and execute gated fixtures |
| Rust | One verified staged `.rs`; Cargo and external modules/includes rejected | Metadata compile without tests; exact `rustc --test` when `#[test]` exists | Exact generated harness binary, one thread; reliable final counts | Standard library only; no Cargo/crates/build scripts/proc macros | One standalone source | Implemented and deterministically verified; real Docker BLOCKED | Provision verified rustc 1.85.0 image ID and execute gated pass/fail fixtures |
| C | Verified staged `.c` plus bounded `.h` evidence | Object compile without tests; exact fixed-flag link for one test entry | Exact generated test binary; exit status only, counts unknown | Fixed standard-header allowlist and verified local headers only | At most 4 translation units/12 headers; one `main`; no Make/CMake | Implemented and deterministically verified; real Docker BLOCKED | Provision verified GCC 14.2.0 image ID and execute gated pass/fail fixtures |
| C++ | Verified staged `.cc`/`.cpp`/`.cxx` plus bounded native headers | Object compile without tests; exact fixed-flag link for one test entry | Exact generated test binary; exit status only, counts unknown | Fixed standard-header allowlist and verified local headers only | At most 4 translation units/12 headers; one `main`; no frameworks/build scripts | Implemented and deterministically verified; real Docker BLOCKED | Provision verified G++ 14.2.0 image ID and execute gated pass/fail fixtures |

## Capability boundaries

### Single-file checks

- Python compilation can cover the bounded staged tree; selected pytest files can run.
- JavaScript syntax is checked per file and eligible built-in `node:test` files can execute without package scripts.
- TypeScript always type-checks; named `.ts` test entry points can be emitted into scratch and executed by Node under the narrow no-package protocol.
- Java and Kotlin/JVM use bounded main-entry protocols; Rust uses its built-in test harness; C and C++ execute one explicitly linked test binary. Entry protocols report exit status but do not invent case counts.

### Multi-file projects

The proposal workspace can safely materialize multiple validated files and dependent proposal baselines. That does not mean the runner supports complete project builds. Missing manifests, dependencies, generated files, and unapproved repository files can make an otherwise valid project unbuildable in the bounded workspace.

### Full repository suites

General full-repository test execution is not supported. DevPilot intentionally prepares only approved, bounded files from the pinned revision. Any future repository-suite mode needs a separately approved immutable snapshot policy, explicit file and dependency bounds, and the same ownership/source/digest gates.

### Mixed-language proposals

Batch D detects all nine languages only from verified staged paths and plans them in deterministic order. Each uses an independent server-owned profile/image and command budget. The completion pass raises the aggregate ceiling from 16 to 24 because the bounded one-test-per-language plan requires 19 phases; the 90-second deadline remains unchanged. Plans above 24 are rejected before any container starts. Unsupported project complexity remains visible. A failure, unavailable profile, unsupported project/language, or compile-only/type-check-only outcome prevents an aggregate all-tests-passed result.

## Result semantics

Batch D schema-version-4 evidence additively adds toolchain identity and compiled-language phases while schema versions 1–3 remain readable:

- successful pytest execution may produce `passed`;
- successful Python compilation without eligible pytest files remains `not_run` at the test-summary level;
- JavaScript is `passed` only when its selected built-in tests and syntax prerequisites pass;
- TypeScript type-check success remains `not_run` unless a named emitted test entry actually runs;
- Java/Kotlin/C/C++ custom entry protocols persist unknown counts while using the real process exit status;
- Go JSON and Rust harness counts are recorded only when recognized evidence is present;
- no configured runner remains `not_run`/unavailable;
- a failed or timed-out command produces a failed testing result.

Per-language reason codes distinguish completed, compile/type-check error, test failure, runner unavailable, unsupported language, dependency unavailable, timeout, cancellation, invalid configuration, and no-tests outcomes. Schema-version-1 and Batch-B schema-version-2 JSON remain readable because all new fields are additive.

## Proposed implementation order

1. **Python hardening** — implemented in Batch B; real Docker acceptance remains blocked.
2. **JavaScript** — implemented in Batch C; real Docker acceptance pending.
3. **TypeScript** — type-check plus bounded emitted entry-test pathway implemented; real Docker acceptance pending.
4. **Java** — compiler plus bounded main-entry tests implemented; JUnit unsupported.
5. **Kotlin/JVM** — plain JVM compiler plus bounded main-entry tests implemented; Android remains explicitly unsupported.
6. **Go** — one-package offline compile/test profile implemented; Docker verification pending.
7. **Rust** — standalone `rustc --test` pathway implemented; Cargo intentionally unsupported.
8. **C** — fixed C17 link/run entry-test pathway implemented with no arbitrary build scripts.
9. **C++** — separate C++20 link/run entry-test pathway implemented; no CMake/Make/framework execution.

This ordering prioritizes strengthening existing behavior before increasing attack surface.

## Non-negotiable safety requirements for every language

- Server-owned, allowlisted image digest; no arbitrary images and no implicit pulls.
- Server-generated exact argv; no shell, repository script, package-manager, or model command execution.
- No network, secrets, Docker socket, writable repository mount, or GitHub credentials.
- Non-root user, read-only root/workspace, dropped capabilities, no-new-privileges, bounded tmpfs.
- Bounded files, bytes, processes, CPU, memory, disk, output, command count, and wall time.
- Pinned source revision and validated proposal workspace only.
- Persist profile/version/digest, phase, exact approved argv, measured output metadata, and cleanup outcome.
- Explicit opt-in; navigation must never start execution.
- No fabricated tests, coverage, counts, dependency availability, or successful result.
- Publication remains separately human-reviewed and approved.

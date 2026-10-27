# Day 13 — Testing Agent Language Support Matrix

## Status definitions

- **Verified:** the capability was executed successfully in the current accepted environment.
- **Implemented — verification pending:** code and deterministic contracts exist, but the real container path was not executed in this batch.
- **Recognition only:** the agent can describe the language but cannot execute it.
- **Not implemented:** no approved detection/profile/command path exists.

Batch C deterministically verifies the Python, JavaScript, TypeScript, and mixed-language contracts, but no language is marked fully Docker-verified because Docker Desktop Linux engine access is still denied. Historical reports remain supporting evidence only.

## Matrix

| Language | Current detection evidence | Compile/type-check | Test execution | Dependency policy | Project scope | Current status | Required implementation work |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Python | Changed `.py`; test names `test_*.py` / `*_test.py` | Server-generated `compileall` over bounded workspace | Server-generated pytest on at most 12 staged test files | No install; approved image tools/imports only | Bounded multi-file proposal workspace; not a full repository suite | Implemented and deterministically verified; real Docker BLOCKED | Provision and verify immutable local image ID; run the real Docker checklist |
| JavaScript | Verified changed `.js`, `.mjs`, `.cjs`; module mode follows extension or nearest staged `package.json` | Exact `node --check <file>` for at most 12 staged files | Node built-in test runner with TAP reporter on at most 8 explicitly named staged test/spec files | No npm/npx/scripts/install; built-ins and approved image tools only | Bounded proposal workspace, not framework suites | Implemented and deterministically verified; real Docker BLOCKED | Provision verified Node 22.14.0 image ID and run gated Docker fixtures |
| TypeScript | Verified changed `.ts`/`.tsx` plus strict staged root `tsconfig.json` with explicit complete `files` list | Exact `tsc --noEmit --pretty false --incremental false --project tsconfig.json` | Not supported; successful type-check remains tests `not_run` | No downloads; unsafe config references/options rejected; approved image tools only | At most 12 explicitly enumerated staged TS/TSX sources | Implemented and deterministically verified; real Docker BLOCKED | Provision verified TypeScript 5.6.3 image ID and run gated Docker fixtures |
| Java | None | None | None | Undefined | None | Not implemented | Detect bounded Maven/Gradle/plain-javac evidence; start with no-download `javac` profile and deterministic fixtures; add tests only under an approved offline dependency policy |
| Kotlin/JVM | `.kt`, `.kts`, `.xml` recognized only for recommendations | None | None | Undefined | None | Recognition only | Separate Kotlin/JVM profile; distinguish plain JVM from Android; no Gradle/network downloads; Android execution remains unsupported until a dedicated image/toolchain is approved |
| Go | None | None | None | Undefined | None | Not implemented | Detect `go.mod`/`.go`; pinned Go profile; force offline/no-network behavior; bound packages; compile and `go test` only when dependencies are already available and verified |
| Rust | None | None | None | Undefined | None | Not implemented | Detect `Cargo.toml`/`.rs`; pinned Rust profile; offline/frozen Cargo policy; bound workspace members and output |
| C | None | None | None | Undefined | None | Not implemented | Detect C sources plus explicit supported manifest/build plan; pinned compiler profile; never run arbitrary Makefiles initially; compile selected translation units and approved test binaries under strict limits |
| C++ | None | None | None | Undefined | None | Not implemented | Separate detection and result contract from C; pinned compiler/standard; no arbitrary CMake/Make execution initially; deterministic fixtures |

## Capability boundaries

### Single-file checks

- Python compilation can cover the bounded staged tree; selected pytest files can run.
- JavaScript syntax is checked per file and eligible built-in `node:test` files can execute without package scripts.
- TypeScript uses one bounded type-check phase; it does not execute tests.
- All other languages have no execution path.

### Multi-file projects

The proposal workspace can safely materialize multiple validated files and dependent proposal baselines. That does not mean the runner supports complete project builds. Missing manifests, dependencies, generated files, and unapproved repository files can make an otherwise valid project unbuildable in the bounded workspace.

### Full repository suites

General full-repository test execution is not supported. DevPilot intentionally prepares only approved, bounded files from the pinned revision. Any future repository-suite mode needs a separately approved immutable snapshot policy, explicit file and dependency bounds, and the same ownership/source/digest gates.

### Mixed-language proposals

Batch C detects Python, JavaScript, and TypeScript only from verified staged paths and plans them in that order. Each uses an independent server-owned profile/image and command budget, while the workflow has a 16-command and 90-second aggregate budget. Unsupported languages remain visible. A failure, unavailable profile, unsupported language, or compile-only/type-check-only outcome prevents an aggregate all-tests-passed result.

## Result semantics

Batch C schema-version-3 evidence keeps legacy top-level values while adding independent language results and reason codes:

- successful pytest execution may produce `passed`;
- successful Python compilation without eligible pytest files remains `not_run` at the test-summary level;
- JavaScript is `passed` only when its selected built-in tests and syntax prerequisites pass;
- TypeScript type-check success remains `not_run` for automated tests;
- no configured runner remains `not_run`/unavailable;
- a failed or timed-out command produces a failed testing result.

Per-language reason codes distinguish completed, compile/type-check error, test failure, runner unavailable, unsupported language, dependency unavailable, timeout, cancellation, invalid configuration, and no-tests outcomes. Schema-version-1 and Batch-B schema-version-2 JSON remain readable because all new fields are additive.

## Proposed implementation order

1. **Python hardening** — implemented in Batch B; real Docker acceptance remains blocked.
2. **JavaScript** — implemented in Batch C; real Docker acceptance pending.
3. **TypeScript** — implemented as type-check-only in Batch C; real Docker acceptance pending.
4. **Java** — introduce a no-download compiler-first profile.
5. **Kotlin/JVM** — keep Android explicitly separate and unsupported until its much larger toolchain is approved.
6. **Go** — pinned offline module-aware profile.
7. **Rust** — pinned frozen/offline Cargo profile.
8. **C** — compiler-first profile with no arbitrary build scripts.
9. **C++** — separate standards/toolchain profile, potentially sharing the C/C++ image only after independent detection and result contracts exist.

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

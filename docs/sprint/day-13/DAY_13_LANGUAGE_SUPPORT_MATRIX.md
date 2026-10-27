# Day 13 — Testing Agent Language Support Matrix

## Status definitions

- **Verified:** the capability was executed successfully in the current accepted environment.
- **Implemented — verification pending:** code and deterministic contracts exist, but the real container path was not executed in this batch.
- **Recognition only:** the agent can describe the language but cannot execute it.
- **Not implemented:** no approved detection/profile/command path exists.

Batch B deterministically verifies the Python profile contract, but no language is marked fully Docker-verified because Docker Desktop engine access was denied. Historical reports remain supporting evidence only.

## Matrix

| Language | Current detection evidence | Compile/type-check | Test execution | Dependency policy | Project scope | Current status | Required implementation work |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Python | Changed `.py`; test names `test_*.py` / `*_test.py` | Server-generated `compileall` over bounded workspace | Server-generated pytest on at most 12 staged test files | No install; approved image tools/imports only | Bounded multi-file proposal workspace; not a full repository suite | Implemented and deterministically verified; real Docker BLOCKED | Provision and verify immutable local image ID; run the real Docker checklist |
| JavaScript | Changed `.js`, `.mjs`, `.cjs` are recognized for recommendations | None in the Batch B profile | None | No npm install or repository scripts | None | Recognition only; deferred to Batch C | Immutable Node profile, deterministic syntax selection, safe test contract if approved |
| TypeScript | Changed `.ts`/`.tsx` are recognized for recommendations | None in the Batch B profile | None | No npm install; no staged dependency resolution | None | Recognition only; deferred to Batch C | Immutable TS profile, bounded config evidence, missing-dependency classification |
| Java | None | None | None | Undefined | None | Not implemented | Detect bounded Maven/Gradle/plain-javac evidence; start with no-download `javac` profile and deterministic fixtures; add tests only under an approved offline dependency policy |
| Kotlin/JVM | `.kt`, `.kts`, `.xml` recognized only for recommendations | None | None | Undefined | None | Recognition only | Separate Kotlin/JVM profile; distinguish plain JVM from Android; no Gradle/network downloads; Android execution remains unsupported until a dedicated image/toolchain is approved |
| Go | None | None | None | Undefined | None | Not implemented | Detect `go.mod`/`.go`; pinned Go profile; force offline/no-network behavior; bound packages; compile and `go test` only when dependencies are already available and verified |
| Rust | None | None | None | Undefined | None | Not implemented | Detect `Cargo.toml`/`.rs`; pinned Rust profile; offline/frozen Cargo policy; bound workspace members and output |
| C | None | None | None | Undefined | None | Not implemented | Detect C sources plus explicit supported manifest/build plan; pinned compiler profile; never run arbitrary Makefiles initially; compile selected translation units and approved test binaries under strict limits |
| C++ | None | None | None | Undefined | None | Not implemented | Separate detection and result contract from C; pinned compiler/standard; no arbitrary CMake/Make execution initially; deterministic fixtures |

## Capability boundaries

### Single-file checks

- Python compilation can cover the bounded staged tree; selected pytest files can run.
- JavaScript and TypeScript are recognized only so the result can recommend an external approved environment; Batch B defines no execution command for them.
- All other languages have no execution path.

### Multi-file projects

The proposal workspace can safely materialize multiple validated files and dependent proposal baselines. That does not mean the runner supports complete project builds. Missing manifests, dependencies, generated files, and unapproved repository files can make an otherwise valid project unbuildable in the bounded workspace.

### Full repository suites

General full-repository test execution is not supported. DevPilot intentionally prepares only approved, bounded files from the pinned revision. Any future repository-suite mode needs a separately approved immutable snapshot policy, explicit file and dependency bounds, and the same ownership/source/digest gates.

### Mixed-language proposals

The Batch B agent executes only the server-owned Python profile. In a mixed-language proposal, verified Python files may produce Python phase evidence while non-Python files remain explicitly unexecuted. There is no polyglot container, no repository-selected runtime, and no persisted cross-language execution plan.

Future mixed-language execution should:

1. detect languages from verified evidence;
2. select explicit server-owned profiles;
3. show unsupported and ambiguous languages before execution;
4. enforce per-profile and total workflow budgets;
5. persist each profile's independent phases and outcomes;
6. aggregate without turning partial success into overall test success.

## Result semantics

Batch B semantics correctly avoid claiming that compilation equals passed tests:

- successful pytest execution may produce `passed`;
- successful Python compilation without eligible pytest files remains `not_run` at the test-summary level;
- no configured runner remains `not_run`/unavailable;
- a failed or timed-out command produces a failed testing result.

The current schema cannot precisely distinguish all requested reasons. The target contract should express, without breaking historical records:

- unsupported language/profile;
- runner unavailable;
- proposal/workspace verification failure;
- compile/type-check failure;
- test assertion failure;
- runtime/process failure;
- timeout;
- cancellation;
- completed checks with tests not run;
- completed measured tests.

## Proposed implementation order

1. **Python hardening** — implemented in Batch B; real Docker acceptance remains blocked.
2. **JavaScript** — formalize syntax support, then add only a safely bounded test contract.
3. **TypeScript** — formalize `tsconfig` evidence and dependency-unavailable behavior.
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

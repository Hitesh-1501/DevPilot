# Day 13 / Batch A — Testing Agent Audit

## Scope and verdict

Batch A was limited to discovery, architecture verification, and planning. No runner, API, database, or frontend behavior was changed.

**Overall verdict: PARTIAL / IMPLEMENTED — VERIFICATION PENDING.** DevPilot already has a bounded Docker runner and trustworthy proposal-workspace construction for a narrow Python/JavaScript/TypeScript subset. The current executor could not access the Docker Desktop engine, so container execution was not independently reverified in this batch. Java, Kotlin, Go, Rust, C, and C++ execution are not implemented.

## Repository safety baseline

- Branch: `codex/day-13-testing-agent-finalization`
- Starting commit: `4f7a26c Merge pull request #77 from Hitesh-1501/codex/day-12-functional-audit`
- The working tree was clean before this documentation was added.
- No branch switch, commit, push, merge, PR, deployment, live AI call, GitHub write, or generated-code execution was performed.
- Day 12 product work is present on the starting commit. A later Day 12 documentation-only commit was not treated as product source.

## Sources inspected

The audit used the active implementation as the source of truth, including:

- `AGENTS.md`
- Day 1 `README.md`, `FEATURE_MATRIX.md`, and `SPRINT_PLAN.md`
- architecture, API, AI, safety, theme, UI behavior, and visual requirements
- relevant Day 7–9.1 and Day 12 audit reports
- `ai/execution/docker_runner.py`
- `docker/test-runner/Dockerfile`
- `ai/agents/testing_agent/main.py`
- `ai/agents/testing_agent/workspace.py`
- `ai/agents/post_change_schemas.py`
- backend workflow/post-change/publication services and APIs
- frontend workflow API types and post-change presentation
- runner, workspace, post-change, workflow API, and frontend rendering tests

Historical reports were treated as supporting evidence, not as proof of the current checkout or current environment.

## Current execution architecture

### Proposal workspace

The Testing Agent does not test arbitrary model output directly. The backend constructs a bounded workspace from saved, validated proposals and trusted repository content at the workflow's pinned 40-character source revision.

The workspace implementation currently:

- validates task identity, approved file scope, proposal digest, dependency order, and source revision;
- normalizes paths and rejects absolute paths, traversal, protected paths, duplicates, missing baselines, inconsistent patches, and unsupported binary/oversized content;
- supports create, modify, and delete proposals;
- applies dependent proposals in order without modifying the source repository;
- records a deterministic workspace digest and the verified file list;
- limits the prepared workspace to 20 paths and 2 MiB of staged artifacts.

This is a strong safety boundary and must remain the only source of files supplied to future language profiles.

### Runner

The existing Docker runner accepts only an exact command allowlist. It stages bounded UTF-8 files in a temporary directory and starts a container with:

- no network;
- read-only root filesystem and read-only `/workspace` bind mount;
- non-root UID 65532;
- all Linux capabilities dropped;
- `no-new-privileges`;
- CPU, memory, PID, timeout, output, file-count, and artifact-size limits;
- a small `noexec,nosuid` temporary filesystem;
- a deliberately reduced environment without application credentials;
- timeout kill and best-effort final container removal.

Allowed commands are currently limited to Python compilation/pytest, Node syntax checking, and one exact TypeScript compiler invocation. Arbitrary shell commands, package-manager commands, repository scripts, and dependency installation are rejected.

### Backend workflow integration

Post-change execution is explicit. `POST /workflows/{run_id}/post-change` accepts `execute_tests`, and tests run only when the user opts in and `TEST_RUNNER_ENABLED` is enabled. The service checks ownership and workflow prerequisites, prepares the pinned proposal workspace, and calls the runner from a worker thread.

Saved testing evidence includes top-level status, runner availability, proposal verification, source revision, workspace digest, verified files, per-command exit/duration/output, measured pytest counts when available, recommendations, and limitations. It is stored in the workflow's persisted post-change context and reflected in workflow events and task verification data.

Publication remains separately protected:

- failed testing blocks readiness;
- `not_run` testing requires an explicit human acknowledgement;
- the publication approval digest binds testing evidence, proposals, documentation, human review, and source identity;
- testing never publishes or writes to GitHub.

### Frontend integration

The existing Testing Agent screen truthfully separates measured evidence from recommendations. It does not present compilation/type-checking as a passed test suite, and it shows coverage as not measured when no coverage result exists. It exposes source/workspace identity, verified files, command output, limitations, and next actions.

The current contract is intentionally narrow. It lacks language/profile identity, phase-specific compilation and test summaries, structured per-test-case evidence, explicit output-truncation metadata, and the requested richer failure taxonomy.

## Current command support

| Language | Detection | Current bounded command | What it proves | Current verdict |
| --- | --- | --- | --- | --- |
| Python | Changed `.py` files; staged `test_*.py` / `*_test.py` | `python -m compileall -q .`; bounded pytest command | Syntax/import compilation; selected staged pytest tests when present | Implemented, current Docker verification blocked |
| JavaScript | Changed `.js`, `.mjs`, `.cjs` | `node --check <file>` | Syntax only | Implemented, current Docker verification blocked |
| TypeScript | Changed `.ts`/`.tsx` plus staged `tsconfig.json` | Exact `tsc --noEmit ... --project tsconfig.json` | Project type-check against only available staged/preinstalled dependencies | Implemented, current Docker verification blocked |
| Kotlin/XML | Recognized for recommendations only | None | Nothing executed | Not implemented |
| Java | None | None | Nothing executed | Not implemented |
| Go | None | None | Nothing executed | Not implemented |
| Rust | None | None | Nothing executed | Not implemented |
| C | None | None | Nothing executed | Not implemented |
| C++ | None | None | Nothing executed | Not implemented |

The complete support and gap analysis is in `DAY_13_LANGUAGE_SUPPORT_MATRIX.md`.

## Confirmed gaps and risks

### Image provenance

The Dockerfile base image is digest-pinned, but the configured runner image is a mutable local tag. The runner checks only that the configured image string is non-empty and contains no whitespace. It does not enforce a profile allowlist, an immutable image digest, or `--pull never`. The image also installs Node/npm from the base distribution without version pinning.

Future execution must resolve a server-owned runtime profile to an allowlisted immutable digest. The client, task, repository, and model must never supply an image name.

### Language detection

Detection is currently extension-driven and embedded in the agent. It does not produce persisted detection evidence, ambiguity, selected runtime profile, or a mixed-language execution plan. A single polyglot image and a four-command cap can cause earlier Python checks to consume the available command slots before later JavaScript/TypeScript checks.

### Dependencies and project boundaries

The runner intentionally installs no repository dependencies. This is safe but means many real project tests cannot run. TypeScript can only resolve types present in the bounded workspace or image. JavaScript has syntax checking but no framework test support. Python supports only preinstalled pytest and standard-library/imports available in the image.

Dependency installation must remain out of scope until a separately reviewed offline, lockfile-bound, digest-verifiable policy exists. Do not enable `npm install`, `pip install`, Maven/Gradle downloads, Cargo downloads, or arbitrary repository scripts.

### Result taxonomy

Persisted top-level testing statuses are `not_run`, `passed`, and `failed`; command statuses are `passed`, `failed`, and `timed_out`. The model does not explicitly encode `compile_error`, `runtime_error`, `unsupported_language`, `runner_unavailable`, or `cancelled`.

Changing these enums directly would risk breaking historical JSONB results and frontend/API consumers. Batch C must design backward-compatible phase/reason fields or a versioned evidence contract before changing persisted values.

### Cancellation and cleanup

Timeout cleanup exists, but there is no user/API cancellation contract, subprocess cancellation coordination, persisted cancellation result, or orphan-container reconciliation. Final removal is best effort. Future work must add bounded cancellation without weakening duplicate-mutation protection.

### Resource and isolation detail

The existing controls are substantial, but the architecture should explicitly record runtime profile/digest, resource limits, truncation, and cleanup outcomes. Consider `--ipc none`, a no-pull policy, and stronger orphan detection. Do not mount the Docker socket, repository credentials, application secrets, or writable host paths.

## Proposed target architecture

### Server-owned runtime profiles

Introduce an immutable registry owned by backend code/configuration. Each profile should define:

- stable profile ID and version;
- one language/toolchain and supported file/manifest evidence;
- allowlisted image digest, never a client-provided image;
- exact allowed phases and argv builders;
- bounded file, byte, command, CPU, memory, PID, disk, output, and timeout limits;
- whether compile, test, or both are supported;
- a no-dependency-install policy for the first implementation;
- deterministic fixture and contract tests.

The runner should receive a profile ID and validated execution plan, not arbitrary commands or images.

### Detection and planning

Language detection should inspect only bounded verified workspace evidence. It should return explicit matched files/manifests, confidence/reason, supported/unsupported status, and ambiguity. Mixed-language repositories should produce a deterministic list of selected profiles. An ambiguous or unsupported project should fail closed with a precise next permitted action.

### Phase-separated evidence

Persist compilation/type-check and test execution as separate phases. A successful compile with no tests must remain `not_run` for test execution. Each phase should include profile/version/image digest, exact server-generated argv, start/end/duration, exit classification, bounded output with truncation metadata, timeout/cancellation state, and measured counts only when reliably parsed.

Historical evidence must remain readable. New fields should be optional/versioned until all consumers are migrated.

## Verification executed

### Deterministic backend checks

Executed with plugin autoload disabled and the AI-only conftest boundary:

```text
17 passed, 6 skipped, 1 deselected, 3 warnings in 0.77s
```

Coverage included command allowlist contracts, proposal workspace construction, and post-change/testing behavior. The six skipped tests are real Docker integration tests gated by `RUN_DOCKER_RUNNER_TESTS=1`.

### Focused frontend checks

Executed workflow/report presentation tests:

```text
32 passed, 0 failed
```

An existing esbuild CSS side-effect warning was emitted; it was not introduced or changed by Batch A.

### Docker capability probe

- Docker client was present: `29.7.2`.
- Docker Desktop Linux engine access failed with permission denied on its named pipe.
- Image inspection and real container tests were therefore blocked.
- No generated or repository code was executed on the host as a fallback.

### Not run in this batch

- Live AI/provider calls
- GitHub writes or publication
- Docker integration suite
- PostgreSQL/Redis integration
- Authenticated browser testing
- Full frontend build/lint (no product code changed)

## Batch A acceptance

| Requirement | Result |
| --- | --- |
| Audit existing runner, Testing Agent, persistence, UI, and safety gates | PASS |
| Identify real implemented language capabilities | PASS |
| Verify deterministic contracts without unsafe execution | PASS |
| Independently execute Docker runner tests | BLOCKED — engine permission denied |
| Produce language support matrix and implementation batches | PASS |
| Implement or expand execution behavior | NOT RUN — prohibited in Batch A |

Batch A is complete as a discovery and planning batch. It does not establish that the current Docker runner executes successfully in this environment, and it does not authorize beginning Batch B without user review.

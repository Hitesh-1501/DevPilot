# Day 13 / Batch B — Runtime Profile Audit

## Verdict

**PARTIAL — IMPLEMENTED, REAL DOCKER VERIFICATION BLOCKED.**

The server-owned Python runtime profile, deterministic compilation/pytest plan, immutable image-ID enforcement, phase evidence, bounded low-level cancellation, cleanup evidence, publication binding, and frontend presentation are implemented. Deterministic tests, the full frontend Node suite, build, and lint pass. Real Docker acceptance could not run because this executor cannot access the Docker Desktop Linux engine and no administrator-verified runner image ID was available.

## Git baseline

- Branch: `codex/day-13-testing-agent-finalization`
- Baseline: `4f7a26c Merge pull request #77 from Hitesh-1501/codex/day-12-functional-audit`
- Batch A documents were preserved.
- No commit, push, merge, deployment, live AI call, GitHub write, or host execution of generated code occurred.

## Existing implementation inspected

The change was based on the existing proposal workspace, Docker runner, Testing Agent, post-change workflow, publication lifecycle, API schemas, frontend evidence view, and their tests. The existing API Router → Service → Repository architecture and LangGraph/agent boundaries were retained. No new task queue, ORM, migration, or execution pipeline was introduced.

## Runtime-profile registry

`ai/execution/runtime_profiles.py` now owns the Batch B profile and plan:

- profile ID `python-pytest`, version `1`;
- language `python` and `.py` evidence;
- phases `compilation` and `pytest`;
- `/workspace` working directory;
- preinstalled-tools-only dependency policy;
- fixed CPU, memory, PID, timeout, tmpfs, file, byte, command, and output budgets;
- exact server-generated argv;
- at most 12 eligible staged pytest files;
- a required administrator-provided `sha256:<64 hex>` local image ID.

Missing values, mutable tags, malformed IDs, and non-hex values fail closed. The client, model, repository, and task payload cannot supply the image or argv. The runner recomputes the expected plan from the verified artifacts and rejects any changed command, phase, profile version, or image ID.

The mutable `TEST_RUNNER_IMAGE` setting was replaced by optional `TEST_RUNNER_IMAGE_DIGEST`. A missing digest produces truthful unavailable/not-run evidence; there is no tag fallback.

## Python planning and evidence

Compilation is planned only when staged `.py` files exist:

```text
python -m compileall -q .
```

Pytest is planned only for verified staged files named `test_*.py` or `*_test.py`, sorted and capped at 12:

```text
python -m pytest -q -p no:cacheprovider <selected staged files>
```

No repository-provided arguments, plugins, scripts, package managers, or dependency installation are accepted.

Results now preserve legacy top-level values while adding optional evidence schema version 2 fields:

- runtime profile ID/version and verified image ID;
- source revision, workspace digest, and verified files;
- separate compile and pytest phase records;
- exact argv and selected tests;
- exit code and duration;
- bounded output, original byte count, and truncation flag;
- timeout/cancelled status;
- cleanup attempted/succeeded/error;
- runner-unavailable and cancellation reasons;
- measured pytest counts only when the pytest phase reports them.

Historical JSONB without these fields validates with evidence schema version 1. No database migration was required.

Truthful aggregation is preserved:

- compile success without an eligible pytest phase remains `not_run` for the test suite;
- compile failure blocks pytest and records regression as `not_run`;
- pytest failure or timeout is failed evidence;
- runner/profile/image unavailability records no fabricated command;
- coverage remains unset unless a future supported tool measures it.

## Docker isolation and image validation

Before staging execution, the runner:

1. requires the Docker CLI;
2. inspects the configured image ID locally;
3. requires the returned `.Id` to equal the approved `sha256:` value;
4. starts the container using that ID and `--pull never`.

The execution command retains:

- network disabled;
- read-only root and read-only bounded workspace bind;
- non-root UID/GID 65532;
- all capabilities dropped;
- `no-new-privileges`;
- CPU, memory, PID, timeout, tmpfs, file, byte, and output limits;
- no Docker socket, application credential, or writable repository mount;
- a reduced process environment;
- unique attempt/container names and labels;
- kill on timeout/cancellation and idempotent forced removal.

The Dockerfile is now Python-only for Batch B. Its Python base image is digest-pinned and pytest is version-pinned. The pytest wheel hash is not pinned, so the build itself is not claimed byte-for-byte reproducible; the administrator-verified resulting image ID is the execution trust anchor.

## Cancellation and cleanup

`RunnerCancellation` is a low-level, in-process token scoped to a random attempt ID. The runner polls the exact process, kills only the matching uniquely named container, and then performs bounded idempotent cleanup. Terminal process completion is checked before cancellation, so a near-simultaneous cancellation cannot replace an already observed terminal result. Cleanup failure is recorded without changing the command's measured exit result.

The current post-change request is synchronous and has no durable job/attempt table or cross-request worker handle. Therefore Batch B deliberately does **not** expose a cancellation API or Cancel button. Durable user cancellation and orphan reconciliation remain prerequisites for a future batch; inventing an in-memory API would be unsafe across workers/restarts.

## Workflow and publication safety

- `execute_tests=false` still never constructs or invokes the runner.
- Navigation remains read-only and never starts an agent.
- Workflow row locking/idempotency remains the duplicate-execution boundary.
- Ownership, completed coding prerequisites, approved task scope, proposal digest, dependency order, pinned source revision, protected paths, and deterministic workspace digest remain required.
- Failed testing continues to block publication.
- Not-run testing still requires explicit acknowledgement.
- Human review, publication approval, and explicit publication confirmation remain separate.
- Publication approval now binds a canonical digest of the complete saved testing evidence, not only its top-level status. Changed phase/profile/image evidence invalidates stale approval.

## Frontend behavior

The existing Testing Agent design was preserved. It now additionally shows:

- runtime profile/version and image identity;
- compilation and pytest as separate statuses;
- selected pytest files;
- output truncation and original byte count;
- cleanup confirmation/failure;
- an explicit runner-unavailable reason.

Historical results show “Legacy / not recorded” for absent optional evidence. No other workflow screen was redesigned.

## Verification results

### Deterministic backend checks

Focused profile, runner-boundary, workspace, Testing Agent, source/publication binding, and Docker-gated tests:

```text
39 passed, 5 skipped, 0 failed
```

Four skipped cases are real Docker integration tests and are not counted as passes. One existing async Review/Documentation test was also skipped because the available system pytest installation does not load `pytest-asyncio`; its skip is not represented as a pass. Deterministic coverage includes malformed/mutable digests, forged commands/images, bounded test selection, compilation-only evidence, compile failure, unavailable runner, timeout, cancellation, late completion, cleanup failure, truncation, historical evidence, workspace authorization, pinned source identity, and complete testing-evidence approval binding.

Python compilation of all modified Python modules passed.

The complete AI directory run was attempted with the environment's system pytest because the checked-in backend virtual environment contains an incomplete pytest package. It stopped making progress after initial tests/skips and was interrupted rather than reported as passed. The focused deterministic suite above is the authoritative backend count for this batch.

### Frontend

- Full Node suite: **168 passed, 0 failed**.
- Focused workflow rendering: included in the full count and passed.
- Production build: **PASS**; existing large-chunk warnings remain.
- ESLint: **PASS**.

### API/database integration

Not run. PostgreSQL on `127.0.0.1:5433` and Redis on `127.0.0.1:6379` were not reachable from this executor. Existing API tests were updated for the required configured digest but were not represented as executed.

### Real Docker

**BLOCKED.** Docker client `29.7.2` is installed, but access to `dockerDesktopLinuxEngine` was denied. Image listing/inspection could not run, and no trusted digest was invented. No host-language fallback was used.

## Known risks and omissions

- Real container isolation, Python compile/pytest success/failure, missing dependency, resource limits, and cleanup still require the checklist in the user's normal Docker environment.
- User-facing cancellation is not supported without a durable asynchronous attempt lifecycle.
- Cleanup failure is detectable in phase evidence, but there is no persisted orphan registry/reconciler.
- The image build pins the base digest and pytest version, but not the pytest distribution hash.
- JavaScript and TypeScript runtime profiles are intentionally deferred to Batch C; Batch B does not execute them.
- No coverage tool is configured.

## Files modified

- `ai/execution/runtime_profiles.py`
- `ai/execution/docker_runner.py`
- `ai/execution/__init__.py`
- `ai/agents/testing_agent/main.py`
- `ai/agents/post_change_schemas.py`
- `backend/app/core/config.py`
- `backend/.env.example`
- `backend/app/services/workflow_service.py`
- `backend/app/services/publication_service.py`
- runner, Testing Agent, API contract, and frontend rendering tests
- `docker/test-runner/Dockerfile`
- workflow API types, Testing Agent result rendering, and status styling
- Day 13 audit, checklist, and language matrix

No dependency or database-schema change was made.

## Acceptance

The secure Python profile foundation is implemented and deterministically verified. Batch B cannot receive an unconditional PASS until the immutable image is provisioned and the real Docker checklist succeeds. Batch C was not started.

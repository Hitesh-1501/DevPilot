# Day 9.1 — Remaining Reliability and Integration Verification

## 1. Baseline and scope

- Preserved branch: `codex/day-9-reliability`
- Working branch: `codex/day-9-1-reliability`
- All uncommitted Day 9 publication, database and frontend work was preserved before implementation.
- No reset, merge, push, deployment, default-branch write, live GitHub mutation or Day 10 work occurred.
- No dependency or Alembic migration was added.

## 2. Safe Testing Agent execution

Classification: **Fixed and verified for the bounded Python contract**.

Docker Desktop 4.86.0 and Linux engine 29.7.2 were available. The runner image is built from the pinned `python:3.13-slim` digest and runs as UID/GID 65532. Execution is disabled by default and requires both the deployment setting `TEST_RUNNER_ENABLED=true` and an explicit checkbox/request for the workflow run.

The runner accepts only validated proposed file content and two server-selected command forms: Python compilation and pytest against staged `test_*.py` files. It uses a disposable named container with:

- no network and no Docker socket mount;
- a scrubbed Docker CLI environment with no application, GitHub or AI credentials;
- non-root execution, all Linux capabilities dropped and `no-new-privileges`;
- a read-only root filesystem and read-only artifact mount;
- a 16 MiB writable `/tmp` tmpfs with `noexec`/`nosuid`;
- 0.5 CPU, 256 MiB memory and 64 PID limits;
- 30-second default hard timeout, bounded kill/removal attempts and `--rm`;
- at most 20 files, 2 MiB staged text and 20,000 captured output bytes;
- path normalization plus rejection of traversal, duplicates, `.git`, `.env*`, `.ssh`, `.aws` and `.github`.

Measured command, status, exit code, duration and bounded output are persisted in the existing post-change workflow JSON and rendered by the Workflow screen. Failed commands block publication. A compilation-only result remains `not_run` for regression rather than being presented as a test pass. Unsupported proposals retain the previous truthful `not_run` behavior.

Verified real-container cases: successful isolation assertions, failed pytest, hard timeout and protected-artifact rejection. No `devpilot-test-*` container remained after the run.

Remaining limitation: the allowlist currently covers Python syntax and staged pytest files only. It does not discover or execute arbitrary repository commands, dependency installation, JavaScript suites or full checkout tests. Production deployment should publish and pin the locally built runner image by an immutable registry digest.

## 3. Real GitHub publication

Classification: **Implemented and deterministically verified; awaiting authorized live verification**.

The Day 8/9 path still enforces owner scoping, exact proposal binding, final approval, pinned base SHA, isolated branch validation, contents-write permission, protected-branch checks, exact remote commit/file/content reconciliation and verified PR URL persistence. Day 9.1 preserved these controls and browser-tested their recovery UI.

No designated demo repository was found and the user has not separately authorized a live branch, commit or PR operation against a named repository. Consequently:

- no live GitHub read was inferred to be authorized from persisted records;
- no branch, blob, tree, commit or PR was created;
- deterministic GitHub substitutes are not reported as live verification.

The remaining prerequisite is a repository named by the user together with explicit authorization for one isolated branch, one deterministic non-sensitive commit and one pull request. Merge and default-branch modification remain outside scope.

## 4. Live Gemini integration

Classification: **Fixed and live-verified with non-sensitive input**.

The configured provider initialized successfully as `GeminiClient` with model `gemini-3.6-flash`. A live bounded structured-analysis request initially exposed a real compatibility defect: google-genai 1.20 rejected Pydantic's `additionalProperties` JSON Schema keyword before sending the request.

The provider adapter now recursively removes only that unsupported schema keyword from the schema sent to Gemini. The returned object is still validated by the original strict Pydantic model. The SDK client also has a 45-second request timeout; existing safe provider/rate-limit error wrapping is preserved.

A second live request using a small synthetic calculator issue succeeded with a structured response, valid severity and valid confidence. It sent no repository content, credential or user data. Unit tests verify timeout configuration, compatible schema generation, structured parsing, strict revalidation and safe provider failures.

## 5. Publication reconciliation browser verification

Classification: **Fixed and verified with isolated deterministic services**.

`backend/scripts/day9_1_smoke_server.py` creates fresh unique fixture records in the isolated `devpilot_day4_20261009_test` PostgreSQL database and Redis database 13. Its GitHub client is deterministic and cannot contact GitHub.

Verified in the real frontend at `http://localhost:5174`:

- initial `needs_reconciliation` state and error detail;
- visible `Checking remote state…` loading state;
- reconciliation button disabled while pending, preventing duplicate actions;
- verified recovery to `pr_created` with PR #42 shown only after backend evidence;
- recovered state persisted after browser refresh;
- missing branch remained `needs_reconciliation` with retry available;
- unexpected remote file scope remained `needs_reconciliation` with a truthful error;
- simulated GitHub timeout remained `needs_reconciliation` with retry available;
- retry after timeout recovered successfully;
- Workflow → Engineering Plan navigation and browser-back return to the same workflow URL.

The fixture URL and PR URL are synthetic. This browser evidence proves frontend/backend/database integration against deterministic GitHub behavior, not live GitHub behavior.

## 6. API and frontend changes

- `POST /api/v1/workflows/{run_id}/post-change` accepts an optional `{ "execute_tests": true }`; requests without a body remain compatible.
- Workflow service invokes the Docker runner off the async event loop only when explicitly requested and enabled.
- The Workflow screen exposes the explicit execution checkbox and renders command evidence.
- Existing reconciliation API/UI, approval binding, ownership, concurrency, branch safety and patch validation remain enforced.

## 7. Verification results

### Focused AI and real Docker tests

```text
$env:PYTHONPATH='.;backend'; $env:RUN_DOCKER_RUNNER_TESTS='1';
backend/.venv/Scripts/python.exe -m pytest
  backend/app/tests/ai/llm/test_gemini_client.py
  backend/app/tests/ai/workflow/test_post_change_agents.py
  backend/app/tests/ai/workflow/test_docker_runner.py
  --confcutdir=backend/app/tests/ai -q
```

Result: **16 passed** in 17.91 seconds. The collection warning observed in this first run was removed by aliasing schema class imports.

### Focused workflow/publication integration

```text
backend/.venv/Scripts/python.exe -m pytest
  backend/app/tests/api/test_workflows_api.py
  backend/app/tests/api/test_publication_api.py
  backend/app/tests/github/test_publication.py -q
```

Result: **37 passed** in 20.15 seconds. These use dedicated PostgreSQL/Redis plus deterministic GitHub/AI substitutes.

### Complete backend regression

```text
$env:PYTHONPATH='.;backend';
backend/.venv/Scripts/python.exe -m pytest backend/app/tests -q
```

Result: **405 passed, 13 skipped**, 17 warnings, in 35.66 seconds. Skips are opt-in external/Docker cases in the normal suite. Warnings are existing Pydantic/Starlette deprecations and existing GitHub fetcher `AsyncMock` coroutine warnings.

### Frontend and migrations

- `npm.cmd run build`: **passed**, 2,042 modules transformed in 7.02 seconds. An initial sandbox-only `EPERM` was resolved by rerunning with normal workspace access.
- `npm.cmd run lint`: **passed**.
- `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini heads`: **one head**, `f7a8b9c0d1e2`.
- Browser fixture startup ran Alembic upgrade to `f7a8b9c0d1e2` on the isolated database: **passed**.
- `git diff --check`: **passed**; Git only reported existing Windows LF-to-CRLF notices.

## 8. Files created or modified

Day 9.1 additions and direct changes:

- `ai/execution/__init__.py`
- `ai/execution/docker_runner.py`
- `ai/agents/testing_agent/main.py`
- `ai/llm/gemini_client.py`
- `docker/test-runner/Dockerfile`
- `backend/.env.example`
- `backend/app/core/config.py`
- `backend/app/schemas/workflow.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/services/workflow_service.py`
- `backend/app/tests/ai/llm/test_gemini_client.py`
- `backend/app/tests/ai/workflow/test_docker_runner.py`
- `backend/app/tests/ai/workflow/test_post_change_agents.py`
- `backend/app/tests/api/test_workflows_api.py`
- `backend/pytest.ini`
- `backend/scripts/day9_1_smoke_server.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/hooks/useWorkflows.ts`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/components/PostChangePanel.tsx`
- `frontend/src/features/workflow/styles/workflow.css`
- `docs/sprint/day-1/FEATURE_MATRIX.md`
- `docs/sprint/day-9-1/README.md`

The working tree also contains the preserved, uncommitted Day 9 publication-reconciliation changes listed in `docs/sprint/day-9/README.md`.

## 9. Remaining risks and readiness

- Live GitHub publication is pending the required named demo repository and separate write authorization.
- Docker runner deployment needs an immutable registry image digest and operational monitoring; the verified local image tag is suitable only for this development check.
- The runner intentionally supports a narrow Python allowlist and does not prove arbitrary repository builds.
- Live Gemini smoke proves current provider access for one synthetic request, not availability, quota or output quality for every production prompt.
- The deterministic browser fixture is a manual smoke harness rather than a checked-in Playwright CI suite.

Day 9.1 is ready for review. Day 10 should not begin until this working tree and the explicitly deferred live GitHub verification are reviewed.

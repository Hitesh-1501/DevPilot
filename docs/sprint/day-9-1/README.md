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

Classification: **Implemented, deterministically verified, and live publication-preparation verified; remote publication awaits separate approval**.

The Day 8/9 path still enforces owner scoping, exact proposal binding, final approval, pinned base SHA, isolated branch validation, contents-write permission, protected-branch checks, exact remote commit/file/content reconciliation and verified PR URL persistence. Day 9.1 preserved these controls and browser-tested their recovery UI.

The user designated `Hitesh-1501/CalculateAgeInMinutes` as a disposable demo repository and authorized Issue #1 plus preparation through the final publication gate. The application completed live read-only GitHub checks and the real AI/database workflow. No branch, blob, tree, commit or PR was created. The remaining prerequisite is separate approval of the exact prepared digest before calling the publication execution endpoint. Merge and default-branch modification remain outside scope.

## 4. Live Gemini integration

Classification: **Fixed and live-verified with non-sensitive input**.

The configured provider initialized successfully as `GeminiClient` with model `gemini-3.6-flash`. A live bounded structured-analysis request initially exposed a real compatibility defect: google-genai 1.20 rejected Pydantic's `additionalProperties` JSON Schema keyword before sending the request.

The provider adapter removes unsupported schema keywords and converts single-value `const` constraints to equivalent enums. Gemini 1.20 also rejected the valid, deeply nested engineering-plan schema with HTTP 400. For that specific provider response, the adapter retries once in JSON mode with the exact schema appended to the bounded prompt, then validates the result against the original strict Pydantic model. Rate limits and other provider errors do not trigger this fallback. The SDK client retains its 45-second request timeout.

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

## 10. Live publication verification checkpoint

Classification: **Repository and authentication preflight verified; workflow blocked at issue-scope approval**.

- Demo repository: `Hitesh-1501/CalculateAgeInMinutes` (`master`).
- DevPilot repository ID: `18553c55-9f24-4b86-a06c-1e778d29a070`.
- The validated configuration uses `master`, enables AI analysis and draft pull requests, and leaves automatic issue analysis disabled. Live validation confirmed repository-code, issue, pull-request and branch read access plus draft-PR creation permission.
- GitHub Issue #1 was synchronized through DevPilot and rendered in the authenticated Issue Detail screen with its live title, body, labels and open state.
- The last read-only recheck pinned `master` at `a3ef3ac02ee60e2b7e661ed6ef7698852dc15799`. This SHA must be re-read again immediately before any authorized publication operation.
- No remote branch, blob, tree, commit or pull request was created. `master` was not modified.

The first browser OAuth callback failed before database access because standard Uvicorn startup selected Windows' Proactor event loop, which async Psycopg does not support. Retrying the resulting one-time handoff code then correctly returned 401 because the code was expired or already invalid. State validation and the single-use handoff were not weakened. A completely fresh OAuth attempt using a selector-loop backend succeeded through GitHub callback, handoff exchange, `/auth/me`, dashboard rendering, repository settings and Issue Detail.

`python -m app.dev_server` is now the documented local backend command. It selects `WindowsSelectorEventLoopPolicy` only on Windows before Uvicorn creates the server loop and keeps the platform default elsewhere. Focused launcher and OAuth regression tests passed: **10 passed**, with 7 dependency deprecation warnings. The development database remains at Alembic head `f7a8b9c0d1e2`.

This checkpoint was superseded by the separately approved Issue #1 scope update and the verified workflow below.

## 11. Live Issue #1 workflow and publication preview

Classification: **Completed through read-only publication preparation; remote writes intentionally stopped**.

- GitHub Issue #1 was updated to the exact approved smoke-test title, description and acceptance criteria, read back through GitHub, and resynchronized through DevPilot.
- Live Issue Analysis completed as `1600f496-fc50-4923-b37f-2250fbdeb474` with model `gemini-3.6-flash`.
- Failed plan attempts remain persisted. The latest valid plan is `e85ef3c7-5fce-49f9-8521-2182e6813eb1`; it contains one task and one required file, `devpilot-publication-smoke.md`. It was human-approved through the application API.
- Workflow `40572879-1bab-4d93-b577-f88f3344c6b0` pinned `master` at `a3ef3ac02ee60e2b7e661ed6ef7698852dc15799` and completed Coding Agent execution using repository evidence and the explicit create-file authorization.
- Coding preparation now verifies the future isolated branch without creating it. The persisted branch metadata is truthful: `status=proposed`, `created=false`, branch `devpilot/issue-1-publication`, and no head SHA.
- The validated proposal creates only `devpilot-publication-smoke.md`. Patch validation rejects other new files and publication revalidation now uses the persisted human-approved create scope.
- Impact Analysis and the Review Agent completed. The Testing Agent ran in explicitly enabled isolated mode but truthfully recorded `not_run`: Markdown has no allowlisted executable test command. No test result was fabricated.
- Documentation draft version 1 and an exact human review were saved. Publication preparation re-read `master`, found no blockers and produced approval digest `f776ceb0b18201df8c2af20c3603094160aa0ec1fe990c9b932b9f67f45a36a5` for commit message `Add DevPilot publication smoke marker`.
- A final read-only GitHub check confirmed the same `master` SHA and confirmed that `devpilot/issue-1-publication` does not exist remotely.

Additional verification after the integration fixes:

- focused Gemini/planner/branch/coding/scope tests: **56 passed**;
- workflow/publication API, GitHub publication and development-launcher tests: **39 passed**;
- complete backend regression: **412 passed, 13 skipped**, 17 existing dependency/mock warnings;
- frontend TypeScript/Vite build: **passed**, 2,042 modules transformed;
- frontend ESLint: **passed**;
- development database and migration graph: **`f7a8b9c0d1e2 (head)`**;
- `git diff --check`: **passed** with Windows line-ending notices only.

No real GitHub blob, tree, commit, branch or pull request exists. Publication approval and execution remain pending the user's separate authorization. Because tests are `not_run`, that approval must explicitly acknowledge the lack of an applicable executable test.

The final local UI URL redirected to `/login` in a fresh isolated browser profile, so the persisted Workflow and Publication Preview screens were not rechecked visually in that profile. The same records and states were verified through DevPilot's authenticated application APIs; the earlier authenticated browser session verified Issue #1 and the updated scope. No authentication controls were bypassed for this final check.

## 12. Authorized live publication attempt

Classification: **Blocked safely by the stored GitHub OAuth token's repository-write scope**.

The user explicitly authorized approval digest `f776ceb0b18201df8c2af20c3603094160aa0ec1fe990c9b932b9f67f45a36a5`, including acknowledgement that executable tests were `not_run`. Immediately before execution, DevPilot and GitHub revalidated:

- repository identity, Issue #1's exact approved body, `master`, repository role and the absence of the proposed branch;
- live `master` SHA `a3ef3ac02ee60e2b7e661ed6ef7698852dc15799`;
- the exact one-file proposal and approved content;
- proposal digest, approval digest, documentation version 1, approved review and `not_run` testing state.

DevPilot persisted the final application approval and acknowledgement, then attempted publication once. GitHub rejected the first mutation, `POST /git/blobs`, with `404 Not Found`. DevPilot recorded `status=failed`, `error_code=GITHUB_PUBLICATION_FAILED`, and did not continue to tree, commit, branch or pull-request creation. The outcome was definite, so reconciliation and blind retry were correctly skipped.

Independent read-back confirmed:

- `master` remains at the pinned SHA;
- `devpilot/issue-1-publication` does not exist;
- no matching pull request exists;
- the persisted failed state is stable across refresh;
- `tests_not_run_acknowledged=true` and the final approval timestamp were preserved.

At the time of that attempt, the configured OAuth scopes were `read:user,user:email`, which cannot write repository Git objects. Completing the live publication required configuring an appropriate repository-write OAuth scope, restarting the backend, and reconnecting GitHub so DevPilot could receive a newly authorized token. The failed approval was not eligible for reuse.

## 13. Fresh OAuth and replacement publication preview

Classification: **Fresh workflow verified and awaiting a new final publication authorization; no GitHub writes performed**.

DevPilot was confirmed to use a classic GitHub OAuth App. The local configuration now requests the minimum repository-write scope suitable for this public disposable repository: `public_repo`, in addition to the existing identity scopes. After stopping the stale backend process, restarting the selector-loop development server, and completing a fresh GitHub authorization, the authenticated `/user` response reported the effective scopes `public_repo, read:user, user:email`. No credential or token value was printed.

The post-reconnect read-only preflight confirmed:

- repository `Hitesh-1501/CalculateAgeInMinutes`, default branch `master`;
- effective repository permissions include `pull`, `triage`, `push`, `maintain`, and `admin`;
- Issue #1 remains open with title `DevPilot publication smoke test`;
- live `master` remains `a3ef3ac02ee60e2b7e661ed6ef7698852dc15799`;
- `devpilot/issue-1-publication` remains absent.

A new approval chain was created through DevPilot's application APIs. The failed publication and its approval digest were not reused:

- analysis `fa66170e-9cb1-4c32-aea6-1ef95e5554ee`, model `gemini-3.6-flash`;
- engineering plan `53bee45a-f416-4340-aa11-e1c908cda2db`, containing exactly one approved task and one required file;
- workflow `d341ded5-f15b-42d6-a1fc-1a00f4df8978`, completed with the isolated branch still represented truthfully as `proposed`, `created=false`;
- Coding Agent proposal creates only `devpilot-publication-smoke.md` with the exact persisted three-line Markdown content;
- Testing Agent status `not_run`, with no commands executed because `TEST_RUNNER_ENABLED=false`;
- Review decision `approved` and documentation draft version 1;
- proposal digest `388b4fee84a452ba95dfd2b089baacd4686b29278e0a46890172c908c13f84d4`;
- new approval digest `5fb85f1115f3cb6238bd036604216b74852ecb3a8806f59c0ec2133aed114d46`;
- publication status `awaiting_approval`, source branch `devpilot/issue-1-publication`, target `master`, commit message `Add DevPilot publication smoke marker`.

The authenticated Workflow screen rendered the persisted task, exact one-file readiness state, `not run` testing result, approved human review, documentation version, source and target branches, pinned SHA, and disabled final approval control. The acknowledgement checkbox and `PUBLISH` confirmation were intentionally left untouched. A final read-only GitHub check again confirmed that `master` was unchanged and the source branch remained absent.

Verification for this checkpoint:

- OAuth and publication API/GitHub tests: **23 passed**;
- workflow API regression: **22 passed**;
- isolated AI regression: **165 passed, 4 skipped**;
- frontend TypeScript/Vite build: **passed**, 2,042 modules transformed;
- frontend ESLint: **passed**.

One attempted combined pytest command selected zero tests because its supplied AI path was invalid; it was superseded by the successful direct workflow API run and the documented isolated AI suite above.

No blob, tree, commit, branch, pull request, direct `master` update, merge, or deployment was performed. The new digest requires separate explicit user authorization that also acknowledges the truthful `not_run` test state before DevPilot's final approval and publication endpoints may be called.

## 14. Successful live GitHub publication

Classification: **Published successfully through DevPilot's guarded publication service**.

After separate explicit authorization of workflow `d341ded5-f15b-42d6-a1fc-1a00f4df8978` and approval digest `5fb85f1115f3cb6238bd036604216b74852ecb3a8806f59c0ec2133aed114d46`, DevPilot revalidated the OAuth scope, repository identity, Issue #1 scope, exact persisted proposal, documentation version, review decision, target branch and pinned `master` SHA. The user explicitly acknowledged the truthful `not_run` Testing Agent status.

DevPilot then created the authorized Git objects and pull request in the disposable demonstration repository:

- repository: `Hitesh-1501/CalculateAgeInMinutes`;
- source branch: `devpilot/issue-1-publication`;
- target branch: `master`;
- commit: `95927ce947112eab1a88028c9abcd344032b15bb`;
- pull request: `https://github.com/Hitesh-1501/CalculateAgeInMinutes/pull/2`;
- persisted publication status: `pr_created`.

Independent GitHub read-back verified that the remote branch points to the saved commit, the commit parent is the approved pinned SHA, the commit message and exact one-file content match the persisted proposal, the pull request is open with the expected source and target branches, and `master` remains unchanged. The pull request was not merged or closed.

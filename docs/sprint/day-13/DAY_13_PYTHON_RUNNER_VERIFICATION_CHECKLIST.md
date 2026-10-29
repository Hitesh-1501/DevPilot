# Day 13 — Python Runner Verification Checklist

Use this checklist only in the user's normal development environment with Docker Desktop running. It must not be run against production data, development data, live GitHub publication, or generated private repository content.

## 1. Preconditions

- Confirm branch: `git branch --show-current` must be `codex/day-13-testing-agent-finalization`.
- Confirm Docker Desktop uses the intended local Linux engine.
- Use only deterministic fixtures in `backend/app/tests/ai/workflow`.
- Do not set application, GitHub, Gemini, database, or repository secrets in the container.
- Do not enable host execution as a fallback.

## 2. Build and inspect the approved image

Building may require network access to obtain the pinned base/pytest package when they are not cached. Review and authorize that separately.

```powershell
docker build --pull=false -t devpilot-test-runner:day13 docker/test-runner
docker run --rm --pull never devpilot-test-runner:day13 python --version
docker run --rm --pull never devpilot-test-runner:day13 python -m pytest --version
$runnerImageId = docker image inspect --format '{{.Id}}' devpilot-test-runner:day13
if ($runnerImageId -notmatch '^sha256:[0-9a-f]{64}$') { throw 'Runner image ID is not immutable.' }
$env:TEST_RUNNER_IMAGE_DIGEST = $runnerImageId
```

Record the exact Python version, pytest version, Docker version, Dockerfile commit, image ID, and build date. Do not substitute the tag for `$runnerImageId` in application configuration.

## 3. Fail-closed provenance checks

Verify:

- missing `TEST_RUNNER_IMAGE_DIGEST` returns runner unavailable/not-run;
- a tag such as `devpilot-test-runner:day13` is rejected by profile validation;
- malformed and different `sha256:` IDs are rejected;
- removing the local image makes execution fail without a pull;
- `docker events` or daemon logs show no image pull during runner execution.

Restore the verified local image before continuing.

## 4. Deterministic backend contracts

From the repository root:

```powershell
$env:PYTHONPATH = '.;backend'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
python -m pytest backend/app/tests/ai/workflow/test_runner_contract.py backend/app/tests/ai/workflow/test_runtime_profile_runner.py backend/app/tests/ai/workflow/test_testing_workspace.py backend/app/tests/ai/workflow/test_post_change_agents.py --confcutdir=backend/app/tests/ai -q
```

Expected: all deterministic tests pass. These tests do not prove real isolation.

## 5. Real Docker integration

```powershell
$env:RUN_DOCKER_RUNNER_TESTS = '1'
python -m pytest backend/app/tests/ai/workflow/test_docker_runner.py --confcutdir=backend/app/tests/ai -q
```

Required evidence:

- successful compilation and pytest fixture;
- failing pytest returns a real non-zero exit and measured failure count;
- timeout kills and removes the exact container;
- protected files are rejected before Docker;
- non-root identity;
- network connection fails;
- root filesystem write fails;
- application secrets are absent;
- read-only proposal workspace;
- no host execution.

Do not mark skipped tests as passed.

## 6. Additional safe manual cases

Use bounded deterministic fixtures only:

- a Python file with a syntax error;
- Python source with no eligible test file;
- one passing `test_*.py`;
- one failing `*_test.py`;
- a missing import to confirm dependency unavailability is reported honestly;
- output larger than 20,000 bytes to confirm truncation metadata;
- a sleeping test to confirm timeout;
- low-level cancellation in a controlled runner test;
- daemon interruption to confirm cleanup failure evidence.

After every timeout/cancellation case:

```powershell
docker ps -a --filter label=devpilot.testing=true
```

Expected: no remaining Batch B container. If one remains, record its attempt label and stop acceptance; do not broadly delete unrelated containers.

## 7. Isolated API/database acceptance

Only after creating a dedicated disposable PostgreSQL test database and isolated Redis database, run the focused workflow/publication API tests according to the existing project test runbook. Confirm the database identity before mutation.

Verify:

- `execute_tests=false` makes zero Docker calls;
- explicit execution persists profile/image/source/workspace/phase evidence;
- repeated requests do not create concurrent execution;
- another user cannot access or cancel the run;
- failed testing blocks publication;
- compile-only/not-run requires acknowledgement;
- changing saved testing evidence invalidates prepared approval;
- historical schema-version-1 evidence remains readable.

Do not use `devpilot_db` or an existing user development database.

## 8. Frontend acceptance

```powershell
Set-Location frontend
node --test
npm.cmd run build
npm.cmd run lint
```

In an authenticated fixture-backed browser, verify profile/version, image ID, compile status, pytest status, selected files, measured counts, timeout/cancellation, truncation, cleanup, unavailable runner, historical evidence, and not-run publication acknowledgement. Opening the Testing stage must not execute anything.

## 9. Acceptance record

Record each item as PASS, FAIL, SKIPPED, or BLOCKED. Batch B becomes fully accepted only when real Docker tests pass with the exact configured image ID and no isolation/cleanup regression exists.

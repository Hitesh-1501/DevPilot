# Day 13 — Nine-Language Local Docker Acceptance

Run this only in the user's normal Windows development environment with Docker Desktop using Linux containers. It is an acceptance runbook, not evidence that these checks passed in the managed executor.

## Safety prerequisites

1. Check out `codex/day-13-testing-agent-finalization` with a clean understanding of local changes. Do not use development/production databases.
2. Confirm `docker version` shows both client and Linux server. Stop on permission errors.
3. Approve every base-image digest and provisioning recipe before building. Do not replace digest references with mutable tags.
4. Do not expose application/GitHub/AI/database secrets to runner images or containers.
5. Use only the gated deterministic fixtures below. Never execute repository-generated commands on the host.

## Provision and record immutable images

The angle-bracket values below must be independently verified administrator-approved SHA256 base digests. Do not copy an example digest from documentation without verification.

```powershell
docker build --pull=false -f docker/test-runner/Dockerfile -t devpilot-python-runner:day13 .
docker build --pull=false --build-arg NODE_BASE_IMAGE=node:22.14.0-slim@sha256:<approved-node-base-digest> -f docker/test-runner/web.Dockerfile -t devpilot-web-runner:day13 .
docker build --pull=false --build-arg JVM_BASE_IMAGE=<approved-jvm-image>@sha256:<approved-jvm-base-digest> -f docker/test-runner/jvm.Dockerfile -t devpilot-jvm-runner:day13 .
docker build --pull=false --build-arg GO_BASE_IMAGE=<approved-go-image>@sha256:<approved-go-base-digest> -f docker/test-runner/go.Dockerfile -t devpilot-go-runner:day13 .
docker build --pull=false --build-arg RUST_BASE_IMAGE=<approved-rust-image>@sha256:<approved-rust-base-digest> -f docker/test-runner/rust.Dockerfile -t devpilot-rust-runner:day13 .
docker build --pull=false --build-arg NATIVE_BASE_IMAGE=<approved-native-image>@sha256:<approved-native-base-digest> -f docker/test-runner/native.Dockerfile -t devpilot-native-runner:day13 .

$pythonId = docker image inspect --format '{{.Id}}' devpilot-python-runner:day13
$webId = docker image inspect --format '{{.Id}}' devpilot-web-runner:day13
$jvmId = docker image inspect --format '{{.Id}}' devpilot-jvm-runner:day13
$goId = docker image inspect --format '{{.Id}}' devpilot-go-runner:day13
$rustId = docker image inspect --format '{{.Id}}' devpilot-rust-runner:day13
$nativeId = docker image inspect --format '{{.Id}}' devpilot-native-runner:day13
$ids = @($pythonId,$webId,$jvmId,$goId,$rustId,$nativeId)
if ($ids.Where({ $_ -notmatch '^sha256:[0-9a-f]{64}$' }).Count) { throw 'Every runner must resolve to an immutable local image ID.' }
```

Record the six IDs and the toolchain checks emitted by the Dockerfile builds. The JVM image must contain both the exact JDK and Kotlin tools; the web image must contain the exact Node and TypeScript tools.

## Configure only this test process

```powershell
$env:TEST_RUNNER_IMAGE_DIGEST = $pythonId
$env:TEST_RUNNER_JAVASCRIPT_IMAGE_DIGEST = $webId
$env:TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST = $webId
$env:TEST_RUNNER_JAVA_IMAGE_DIGEST = $jvmId
$env:TEST_RUNNER_KOTLIN_IMAGE_DIGEST = $jvmId
$env:TEST_RUNNER_GO_IMAGE_DIGEST = $goId
$env:TEST_RUNNER_RUST_IMAGE_DIGEST = $rustId
$env:TEST_RUNNER_C_IMAGE_DIGEST = $nativeId
$env:TEST_RUNNER_CPP_IMAGE_DIGEST = $nativeId
$env:RUN_DOCKER_RUNNER_TESTS = '1'
$env:RUN_WEB_DOCKER_RUNNER_TESTS = '1'
$env:RUN_COMPILED_DOCKER_RUNNER_TESTS = '1'
$env:PYTHONPATH = '.;backend'
```

## Execute bounded fixtures

```powershell
python -m pytest `
  backend/app/tests/ai/workflow/test_docker_runner.py `
  backend/app/tests/ai/workflow/test_web_docker_runner.py `
  backend/app/tests/ai/workflow/test_compiled_docker_runner.py `
  --confcutdir=backend/app/tests/ai -q
```

Expected evidence:

- Python compile/pytest pass and assertion failure.
- JavaScript CJS/ESM pass and TAP failure counts.
- TypeScript type-check plus emitted entry-point pass/failure.
- Java and Kotlin bounded entry-point pass/failure.
- Go, Rust, C, and C++ pass/failure.
- Every result records the configured local image ID, exact argv, exit status, bounded output, and confirmed cleanup.

## Isolation, timeout, and cleanup acceptance

Run the deterministic runner-boundary suite and then inspect only resources carrying DevPilot's labels:

```powershell
python -m pytest backend/app/tests/ai/workflow/test_runtime_profile_runner.py --confcutdir=backend/app/tests/ai -q
docker ps -a --filter label=devpilot.testing=true
docker volume ls --filter label=devpilot.testing=true
```

Expected: no residual test container or scratch volume after success, failure, timeout, or cancellation. Do not use broad `docker rm`, `docker volume prune`, or cleanup commands. If a scoped resource remains, record its exact attempt label and treat acceptance as failed.

Inspect a captured `docker run` invocation or daemon events to confirm `--pull never`, `--network none`, read-only root/workspace, UID/GID 65532, all capabilities dropped, no-new-privileges, PID/memory/CPU bounds, no Docker socket/secrets, bounded output, and one exact attempt-scoped scratch volume. Compiler-only/interpreted profiles use `noexec`; Go/Rust/C/C++ use executable scratch only for their approved test phase output.

## Persisted API and browser acceptance

Only after creating a disposable PostgreSQL database whose name ends `_test` and an isolated Redis database, run the existing workflow/publication ownership suites with mock providers. Verify v1-v4 reload, source/proposal/workspace binding, duplicate prevention, failed-test publication blocking, not-run acknowledgement, and approval invalidation.

Start the fixture-backed app and inspect Testing Agent at 1440, 1024, 768, and 390 px. Verify all nine detected-language states, measured versus unknown counts, compile-versus-test distinction, historical results, keyboard labels, and that navigation performs zero execution mutations.

Save command output, immutable IDs, exact test counts, scoped Docker resource checks, API results, and screenshots. Without that evidence, keep the capability **Implemented — real execution pending**.

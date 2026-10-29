# Day 13 — Testing Agent Batch Plan

> **Current state (2026-10-29): DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED.** Batches A–E are reconciled in `DAY_13_MASTER_REQUIREMENT_ACCEPTANCE_MATRIX.md`. Seven languages have real Docker evidence. Java/Kotlin Docker, authenticated browser/responsive acceptance, and every other verification-pending matrix item are deferred because the development laptop has 8 GB RAM. Do not provision more images or begin resource-heavy acceptance until the developer explicitly resumes it.

## Planning principles

Day 13 should extend the existing proposal verification and Docker isolation instead of creating a competing execution path. Each batch must be reviewable, keep publication separately approved, and stop before expanding to the next batch.

The plan assumes the Docker engine and a safe test environment are available for acceptance. If they are not, implementation may be reported as verification pending but must not be called complete.

## Batch B — Runtime profile foundation and Python hardening

### Scope

- Add a server-owned runtime-profile registry with stable IDs, versions, immutable image digests, supported evidence, exact argv builders, and resource budgets.
- Make runner execution accept a validated profile plan rather than free command/image strings.
- Enforce allowlisted digest references and no implicit image pulls.
- Preserve current container controls and add explicit profile/image/limit evidence, output truncation metadata, cleanup status, and bounded cancellation primitives.
- Move Python detection and commands into the first profile without expanding dependency installation.
- Separate compilation and pytest phases while preserving truthful top-level compatibility.
- Add deterministic unit, contract, Docker integration, timeout, cancellation, and cleanup tests.

### Explicit exclusions

- No new language.
- No pip installation, network access, arbitrary pytest arguments, repository scripts, or full-repository checkout.
- No publication or approval changes.

### Dependencies

- Approved immutable Python runner image digest available to the executor.
- Docker engine access for integration verification.
- Backward-compatible evidence-contract design reviewed before persistence changes.

### Acceptance criteria

- A client/model cannot select an image or command.
- Python compile and pytest phases use the verified pinned proposal workspace.
- Syntax success without executed tests remains visibly not run for tests.
- Timeout and cancellation terminate and reconcile containers with persisted evidence.
- Historical testing JSON remains readable.
- Existing workflow, ownership, source identity, task scope, and publication tests pass.

### Stop condition

Stop after Python/profile acceptance and report real Docker evidence. Do not begin JavaScript/TypeScript work automatically.

## Batch C — JavaScript and TypeScript profiles plus result-contract integration

**Implementation status (2026-10-27): IMPLEMENTED — VERIFICATION PENDING.** Python carryover contracts, JavaScript/TypeScript profiles, deterministic mixed-language planning, schema-version-3 evidence, and frontend presentation are implemented and deterministically tested. Docker, persisted API/database, and authenticated browser acceptance remain blocked by the local environment. See `DAY_13_BATCH_C_WEB_LANGUAGE_INTEGRATION_AUDIT.md` and `DAY_13_BATCH_BC_REMAINING_VERIFICATION.md`.

### Scope

- Add pinned JavaScript and TypeScript profiles using the Batch B registry.
- Persist bounded detection evidence and deterministic mixed-language execution plans.
- Keep JavaScript syntax checks accurately labelled; add framework tests only if a separately approved, preinstalled, no-download contract exists.
- Formalize TypeScript config selection, config/reference bounds, and missing-dependency errors.
- Introduce backward-compatible phase/reason fields for unsupported, runner unavailable, compile error, runtime error, timeout, and cancellation.
- Update backend API types and frontend Testing Agent presentation for profiles, phases, partial results, retry eligibility, and truncation.

### Explicit exclusions

- No `npm install`, `npx`, lifecycle scripts, arbitrary package scripts, or internet access.
- No Java/Kotlin/Go/Rust/C/C++ work.
- No broad visual redesign.

### Dependencies

- Batch B runtime-profile and evidence foundation accepted.
- Immutable Node/TypeScript image digest and deterministic fixtures.

### Acceptance criteria

- Supported and unsupported language evidence appears before execution.
- Mixed Python/JavaScript/TypeScript proposals run deterministic per-profile plans within total budgets.
- One profile's failure cannot be hidden by another profile's success.
- Existing historical results render correctly.
- Immediate query invalidation updates the UI without navigation; repeated clicks cannot duplicate execution.

### Stop condition

Stop after web-language profiles and UI/API compatibility are verified.

## Batch D — Compiled and systems language profiles

**Implementation status (2026-10-27): PARTIAL ACCEPTANCE — ENVIRONMENT BLOCKED.** Bounded Java, Kotlin/JVM, Go, Rust, C, and C++ profiles, deterministic mixed-language planning, schema-version-4 evidence, backend wiring, frontend presentation, provisioning recipes, and deterministic regressions are implemented. Required real Docker, persisted API/database, and authenticated-browser evidence remains blocked. See `DAY_13_BATCH_D_COMPILED_LANGUAGE_AUDIT.md`, `DAY_13_COMPILED_LANGUAGE_ACCEPTANCE_MATRIX.md`, and `DAY_13_BATCH_BC_REMAINING_VERIFICATION.md`.

### Scope

- Implement, in separate reviewable increments, Java, Kotlin/JVM, Go, Rust, C, and C++ profiles in the order documented in the language matrix.
- Start each language with compiler/type validation and only add test execution when a deterministic no-download contract exists.
- Add bounded manifest/project detection and explicit ambiguity handling.
- Keep Android/Kotlin separate from plain Kotlin/JVM; report Android unsupported until a dedicated, pinned, resource-reviewed image is approved.
- Add deterministic fixtures for success, compile failure, test failure, timeout, unsupported dependency, protected path, and mixed-language aggregation.

### Explicit exclusions

- No arbitrary Gradle, Maven, Make, CMake, Cargo, Go, or repository scripts supplied by repository/model content.
- No dependency downloads or public registries.
- No host compilers or host execution.

### Dependencies

- Batches B and C accepted.
- A reviewed immutable image and exact argv policy per language.
- Capacity review for image sizes, cold start, memory, disk, and concurrency.

### Acceptance criteria per language

- Detection evidence is bounded and reproducible.
- The profile image is digest-pinned and allowlisted.
- Exact server-generated commands are covered by rejection tests.
- Real Docker success/failure/timeout/cancellation evidence passes in the approved environment.
- Unsupported dependencies fail closed with a precise next action.
- No result claims more than the executed phase measured.

### Stop condition

Stop after each language increment for review; do not bundle all languages into one unverifiable change.

## Batch E — End-to-end acceptance, resilience, and operational readiness

**Batch E status (2026-10-28): PARTIAL ACCEPTANCE.** Real immutable-image Docker acceptance passed for Python, JavaScript, TypeScript, Go, Rust, C and C++. Persisted workflow/publication API acceptance passed 66 tests against disposable PostgreSQL/Redis services; frontend tests/build/lint pass. Java/Kotlin real Docker and authenticated browser verification remain pending. See `DAY_13_BATCH_E_FINAL_TESTING_AGENT_ACCEPTANCE.md`, `DAY_13_FINAL_LANGUAGE_SUPPORT_MATRIX.md`, and `DAY_13_FINAL_PENDING_VERIFICATION.md`.

### Scope

- Exercise newly approved workflows with deterministic validated proposals across supported profiles.
- Verify dependency baselines, refresh/history, retries, cancellation, duplicate prevention, task/stage reconciliation, and publication prerequisites.
- Verify orphan cleanup/reconciliation, concurrency budgets, engine/image unavailable behavior, and partial mixed-language outcomes.
- Run backend API/database integration, Docker integration, frontend tests/build/lint, browser keyboard/responsive acceptance, and `git diff --check`.
- Produce final support claims based only on executed evidence.

### Safety scenarios

- image missing or digest mismatch;
- Docker unavailable or permission denied;
- attempted arbitrary command/image/package install;
- protected path or untrusted baseline;
- timeout and user cancellation;
- output/artifact/resource limit reached;
- late response after run/task switch;
- failed tests and not-run tests at publication gate;
- unauthorized cross-account run access.

### Acceptance criteria

- Every supported language has executed deterministic container evidence in the approved environment.
- Every unsupported/ambiguous case fails closed without host fallback.
- Persisted phase evidence survives refresh and historical navigation.
- Current stage/task state reflects the latest attempt while prior failures remain in activity history.
- No duplicate executions arise from navigation, retries, Strict Mode, or repeated clicks.
- Publication still requires separate human review, acknowledgement where applicable, approval, and explicit confirmation.
- No unresolved P0/P1 execution or authorization defect remains.

### Final classification

Use these verdicts per language and capability:

- **PASS:** required container, API/database, and UI evidence executed successfully.
- **IMPLEMENTED — VERIFICATION PENDING:** implementation exists but required real execution evidence is absent.
- **BLOCKED:** a documented environment/external prerequisite prevents acceptance.
- **FAIL:** a reproduced requirement does not work safely.

Do not convert a blocked Docker run, source review, unit test, or build result into a PASS.

## Cross-batch non-goals

- No live AI calls are required to verify the runner.
- No GitHub publication, branch write, PR creation, merge, deployment, or secret exposure.
- No weakening of approval, ownership, pinned revision, authorized scope, digest, or protected-path gates.
- No automatic execution when a page or stage is opened.
- No fabricated coverage, test cases, language support, or historical evidence.
- No dependency installation until separately authorized and threat-modelled.

## Batch A handoff (historical)

Batch A provides the verified architecture baseline, capability matrix, known gaps, and incremental plan. The next permitted action is user review and explicit authorization for Batch B. No Batch B implementation was started.

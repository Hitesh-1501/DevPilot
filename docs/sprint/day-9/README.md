# Day 9 — GitHub and Database Reliability

## 1. Branch and baseline

- Starting branch: `codex/day-8-engineering-lifecycle`
- Approved Day 8 baseline: `f62ff84`
- Day 9 branch: `codex/day-9-reliability`
- The Day 8 working tree was clean before branching.
- Days 1–8 behavior, historical workflow compatibility, final publication approval, patch validation and ownership checks were preserved.
- No merge, push, deployment, live GitHub write or Day 10 work occurred.

## 2. Verified defects found and fixed

### Interrupted publication had no recovery operation

Day 8 persisted `publishing` and `needs_reconciliation` accurately but deliberately stopped rather than retrying an ambiguous remote mutation. There was no safe operation to inspect remote state and recover a verified commit or pull request.

Day 9 adds owner-scoped `POST /api/v1/workflows/{run_id}/publication/reconcile`. The operation is read-only against GitHub. It accepts remote state only when all of the following match the persisted approved intent:

- repository and default branch;
- contents-write permission;
- isolated unprotected head branch;
- exact branch head commit;
- exact pinned parent SHA;
- exact commit message;
- exact changed-file set;
- exact UTF-8 content for created/updated files and confirmed absence for deleted files;
- pull-request head SHA and base branch, when a PR exists.

An absent branch or unverifiable response remains `needs_reconciliation` with a manual-intervention reason. Reconciliation never recreates blobs, trees, commits, branches or pull requests.

### Remote state could outlive approval safely but not resume after expiry

A verified commit whose approval expired before PR creation could not renew approval without losing truthful remote state. Day 9 keeps the status `changes_committed`, records `PUBLICATION_REAPPROVAL_REQUIRED`, and allows a fresh approval only for the unchanged bound publication before the PR stage resumes.

### Review and documentation could change after remote mutation

Review and documentation writes are now rejected after publication enters `publishing`, `changes_committed`, `needs_reconciliation` or `pr_created`. Approval locks review, draft and publication rows before evaluating the binding. Publication also recomputes the approval binding immediately before remote work. These changes prevent a concurrent review or draft change from bypassing the approved snapshot.

### Default test database was not migration-aware

The previous fixture reused `<development database>_test` and called `Base.metadata.create_all`. Existing tables were not altered when Alembic added columns, causing the normal suite to fail on a stale unversioned database.

The default is now `<development database>_pytest_test`. The fixture creates it when absent and runs the real Alembic upgrade chain before importing the application. If an explicitly selected test database has tables but no `alembic_version`, the suite refuses to stamp or destructively repair the unknown schema and asks for a fresh `*_test` database.

### Publication errors were collapsed in the UI

The Publication panel now uses the shared API error parser, so safe backend permission, rate-limit, timeout, stale-state and reconciliation messages are visible. Repeated reconciliation clicks are disabled while the request is pending.

## 3. Testing Agent execution and isolation evidence

Classification: **Blocked** for execution; **implemented and verified** for truthful `not_run` persistence and display.

`docker version` found the client but could not connect to the Docker Desktop Linux engine. No alternate runner in the repository demonstrates all required controls: disposable lifecycle, unprivileged execution, CPU/memory/process/disk limits, hard timeout/cancellation, restricted filesystem, network isolation, removal of application/GitHub/AI secrets, bounded artifact transfer/logs and reliable cleanup.

DevPilot therefore continues to recommend commands without executing repository or generated code. Test and regression states remain `not_run`, executed-command results remain empty, and measured coverage remains unavailable. No unsafe host subprocess substitute was added.

## 4. GitHub publication and reconciliation status

Classification: **Implemented and verified with deterministic substitutes; not live-tested**.

Verified automated cases include:

- protected/default branch rejection;
- pinned base and contents-write checks;
- ambiguous mutation persistence without blind retry;
- remote success followed by missing local commit identity, simulated by a persisted `publishing` row;
- exact remote commit recovery without a GitHub write;
- exact existing PR recovery without duplicate creation;
- rejection of an extra unapproved remote file;
- wrong-owner rejection;
- concurrent publication allowing one writer;
- commit preservation and PR-only retry;
- expired approval renewal after a verified commit;
- review/documentation locking after remote state exists.

If no approved branch exists, an orphaned unreferenced Git object cannot be identified safely through the persisted Day 8 intent. That case remains manual reconciliation rather than creating a possibly duplicate commit.

## 5. Database and transaction reliability

- Publication, review and documentation remain in the existing Day 8 tables; Day 9 requires no schema change.
- Row locks serialize review/draft/approval/publication transitions around the bound snapshot.
- A remote commit can be recovered after a process or database failure leaves local status at `publishing`.
- Remote progress is never treated as atomic with the local transaction.
- Existing notification event keys continue to deduplicate PR-created/reconciled notifications.
- Historical workflow JSON and branch-response compatibility tests remain in the complete suite.
- The complete Alembic chain upgraded a fresh `devpilot_day9_migration_test` database to the single head `f7a8b9c0d1e2`.

## 6. Live GitHub verification

Classification: **Deferred**.

No test account/repository and no separate live-write authorization were identified for Day 9. No live read or mutation was performed. Deterministic substitutes verify contracts but do not prove current GitHub account permissions, protection rules, rate limits or mutation behavior.

## 7. Live AI provider verification

Classification: **Deferred**.

The regression suite uses the deterministic provider fixture. No explicitly authorized bounded live-provider call was made, and no credential or prompt content was printed. Mock results do not prove live Gemini availability.

## 8. Backend API and service changes

- Added `POST /api/v1/workflows/{run_id}/publication/reconcile` using the existing approval-digest request contract.
- Added `PublicationService.reconcile` with ownership supplied by the existing workflow/repository API boundary.
- Added `GitHubPublisher.reconcile_publication` for exact read-only remote verification.
- Strengthened approval and publication binding checks.
- Locked review/documentation once remote state exists.
- Made backend pytest setup migration-aware and fail closed for unknown unversioned schemas.

## 9. Frontend integration and state changes

- Added the reconciliation API call and TanStack Query mutation.
- Added a **Reconcile remote state** action for `publishing` and `needs_reconciliation`.
- Pending state prevents duplicate reconciliation requests.
- Verified commit state is preserved after approval expiry and the UI requests renewed approval before PR creation.
- Backend error messages are rendered through the shared safe error parser.
- Refresh continues to load publication state from the persisted lifecycle endpoint.

## 10. Files modified

- `backend/app/api/v1/workflows.py`
- `backend/app/services/publication_service.py`
- `backend/app/tests/conftest.py`
- `backend/app/tests/api/test_publication_api.py`
- `backend/app/tests/github/test_publication.py`
- `github/publication.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/hooks/useWorkflows.ts`
- `frontend/src/features/workflow/components/PublicationPanel.tsx`
- `docs/sprint/day-1/FEATURE_MATRIX.md`
- `docs/sprint/day-9/README.md`

No dependency or migration file was added.

## 11. Verification results

### Backend

- Focused publication API and GitHub contracts: **15 passed**, 7 existing deprecation warnings.
- Complete safe backend suite using the corrected default migration-aware pytest database: **403 passed, 9 skipped**, 17 warnings, 34.35 seconds.
- The 9 skips are opt-in live GitHub tests.
- Warnings are existing Pydantic/Starlette deprecations and existing AsyncMock coroutine warnings in GitHub fetcher tests.
- Python compilation: passed; the local interpreter prints its existing real-location warning.

### Frontend

- `npm.cmd run build`: passed, 2,042 modules transformed in 8.14 seconds.
- `npm.cmd run lint`: passed.

### Database/migrations

- Alembic reports one head: `f7a8b9c0d1e2`.
- Fresh isolated PostgreSQL upgrade through every migration: passed.
- The stale historical `devpilot_db_test` database was not deleted, reset or stamped.

### Browser integration

Classification: **Implemented but unverified in a Day 9 browser run**.

The UI compiles and its API behavior is covered by database-backed API tests, but a dedicated deterministic Day 9 browser fixture was not started. Publication reconciliation rendering, refresh and navigation should receive a browser pass before release. Day 8 already verified review/documentation/approval persistence in an isolated browser fixture; that evidence does not prove the new reconciliation button.

## 12. Remaining limitations

- Safe Testing Agent execution remains blocked by the unavailable verified isolation runtime.
- Live GitHub read/write and live AI-provider behavior remain unverified.
- An ambiguous operation with no identifiable remote branch/commit remains manual by design.
- The new reconciliation UI has build/lint coverage but no automated browser test.
- Existing backend warnings remain; no safety check was weakened to suppress them.
- No automatic merge or deployment exists or was added.

## 13. Day 10 readiness

Day 9 is ready for review. The deterministic publication contracts, interrupted-operation recovery, approval renewal, concurrency protections, migration-aware test setup, complete backend regression suite and frontend checks pass. Day 10 should not begin until this branch is reviewed. Before release, the project still needs a verified isolated test runner or an explicit accepted blocker, an authorized live GitHub/provider smoke, and a browser pass for reconciliation states.

# Day 15 Batch B.2 — Lifecycle and Durable Execution Audit

Date: 2026-11-04  
Branch: `codex/day-15-workflow-final-audit`  
Verdict: **PASS for deterministic/persisted scope**

## Confirmed root causes

1. The final coding task wrote `workflow_runs.status=completed` and
   `completed_at`, even though Impact, Testing, Review, Documentation, human
   publication approval and PR creation had not happened.
2. Reports grouped that coding-only status as terminal and used its timestamp
   for full-run duration.
3. Coding and post-change execution held a workflow row lock and the request
   transaction across GitHub reads, provider calls and isolated runner work.
   There was no durable attempt owner, lease or request idempotency record.
4. Publication code and frontend filters assumed the old overloaded
   `completed` value.

## Corrections implemented

- Added nullable, backward-compatible milestones for coding, downstream
  validation and publication plus separate milestone timestamps.
- New runs now progress through `coding_complete`, `validation_failed`,
  `awaiting_publication`, and only reach overall `completed` after a verified
  PR result is persisted. `completed_at` is overall-terminal only.
- Legacy rows are mapped at read time from their saved post-change/publication
  evidence. Historical fields are not backfilled or rewritten.
- Added durable `workflow_execution_attempts` with workflow ownership,
  operation kind, optional task/request identity, immutable binding digest,
  worker owner token, bounded 15-minute lease, outcome and timestamps.
- Coding and post-change execution commit the attempt claim and visible running
  state before external work. Results reacquire the workflow and attempt locks
  and compare ownership before saving.
- Cancellation marks the active attempt cancelled. A late provider response is
  rejected and cannot overwrite the saved cancellation.
- Expired leases become immutable history and a new attempt can recover the
  task. The database unique active-owner constraint prevents two workers from
  owning the same workflow.
- Frontend coding/post-change mutations send request UUIDs. Duplicate completed
  requests return the saved result; active duplicates fail with 409.
- Workflow list, detail and Reports now distinguish coding complete,
  validation failure, publication pending and published completion.
- Report terminal/success duration uses full terminal evidence. Coding-only and
  approval-pending runs are not put into the success denominator.
- Publication review/approval safeguards and explicit `PUBLISH` flow remain
  unchanged. No remote write was performed in this batch.

## Files changed

Backend:

- `backend/alembic/versions/a4b5c6d7e8f9_workflow_lifecycle_execution_attempts.py`
- `backend/app/models/workflow.py`, `backend/app/models/__init__.py`
- `backend/app/repositories/workflow_repository.py`
- `backend/app/repositories/application_repository.py`
- `backend/app/services/workflow_service.py`
- `backend/app/services/workflow_lifecycle.py`
- `backend/app/services/publication_service.py`
- `backend/app/services/application_service.py`
- `backend/app/api/v1/workflows.py`, `backend/app/api/v1/application.py`
- `backend/app/schemas/workflow.py`
- focused workflow/publication/report tests
- `backend/scripts/verify_day15_b2_migration.py`

Frontend:

- `frontend/src/features/workflow/api/workflowApi.ts`
- workflow status/list/workspace page utilities and components
- Reports URL/status presentation and status selector

## Verification evidence

| Check | Result |
|---|---|
| Workflow API including cancellation, stale lease, request replay and multi-worker claim | **58 passed** |
| Reports + public/private publication API/service group | **39 passed** |
| Engineering-plan/source approval + private authorization regressions | **17 passed** |
| Review-safety/report service group | **10 passed** |
| Python compileall (`backend/app`, `ai`) | **PASS** |
| Frontend TypeScript/Vite production build | **PASS**; 2,084 modules |
| Frontend ESLint | **PASS** |
| Alembic heads | **PASS**; one head `a4b5c6d7e8f9` |
| Dedicated PostgreSQL migration round trip | **PASS** |
| Live Gemini/GitHub writes | **NOT RUN — prohibited** |
| Heavy Docker language runners | **NOT RUN — out of scope** |

The tests use deterministic provider/GitHub fixtures and the guarded `_test`
database configuration. They do not constitute live provider or live GitHub
acceptance.

## Remaining risks / follow-up

- Attempts use bounded leases rather than a new queue/heartbeat framework, as
  requested. Work exceeding the lease is safely superseded, but there is no
  background heartbeat or automatic worker scheduler.
- Legacy completion times remain preserved and are deliberately omitted as
  overall duration unless a persisted PR result establishes terminal success.
- D15-A-009 (persisting blocked/cancelled outcome on every individual stage)
  and D15-A-011 (publication transitions in unified activity history) remain
  Batch C work; they were not expanded into this batch.
- Authenticated browser visual acceptance remains a later integration gate.


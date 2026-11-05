# Day 15 Batch C — Workflow Orchestration and Evidence Audit

Date: 2026-11-05  
Branch: `codex/day-15-workflow-final-audit`  
Verdict: **PASS for deterministic and persisted scope**

## Confirmed defects

1. LangGraph and the service-driven coding/downstream path wrote stage states
   independently. The coordinator could emit a blocked event while persisting a
   completed stage, and invalid/replayed transitions had no shared validator.
2. Task and downstream cancellation/failure history existed as events, but the
   current stage map did not consistently persist `blocked` or `cancelled`.
3. Engineering plans stored only a mutable approval string. Actor, decision time,
   rationale and an exact plan/source/task digest were absent.
4. Publication records were authoritative, but review, approval, expiry,
   reconciliation and PR creation were not consistently appended to workflow
   activity history and had no replay key.

## Corrections

- Added `ai.graph.transitions` as the shared deterministic transition contract.
  Both LangGraph's pre-coding nodes and service-driven coding/downstream stages
  use it. It validates supported stages/outcomes, retries and terminal replay.
- Added explicit `blocked` and `cancelled` stage outcomes. Cancellation marks the
  actual current open stage without fabricating results for later stages.
- Preserved Batch B.2 attempt ownership, idempotency and lease recovery. The
  transition contract changes state only after the existing service/API safety
  checks; no LLM makes authorization or approval decisions.
- Added append-only `engineering_plan_decisions` evidence with actor, timestamp,
  optional rationale, decision, plan digest and pinned source identity. New
  workflow starts validate the decision digest and account. Historical approved
  plans without a decision row remain explicitly legacy-compatible.
- Added nullable workflow `event_key` and a unique `(run_id, event_key)` contract.
  Publication lifecycle changes now append sanitized, idempotent events while
  normalized review/documentation/publication records remain authoritative.
- Publication events contain statuses and evidence identifiers only; rationale,
  source content, repository paths and credentials are not copied into history.
- Batch B.1 mixed-task publication and local/proposed branch semantics remain
  compatible and passed their existing regressions.

## Changed files

- `ai/graph/transitions.py`
- `ai/graph/state.py`
- `ai/graph/devpilot_graph.py`
- `backend/alembic/versions/b5c6d7e8f9a0_orchestration_evidence_consistency.py`
- `backend/app/api/v1/issues.py`
- `backend/app/models/__init__.py`
- `backend/app/models/engineering_plan.py`
- `backend/app/models/workflow.py`
- `backend/app/repositories/engineering_plan_repository.py`
- `backend/app/repositories/workflow_repository.py`
- `backend/app/schemas/engineering_plan.py`
- `backend/app/services/engineering_plan_service.py`
- `backend/app/services/publication_service.py`
- `backend/app/services/workflow_service.py`
- `backend/app/tests/ai/workflow/test_transition_contract.py`
- `backend/app/tests/api/test_publication_api.py`
- `backend/app/tests/services/test_engineering_plan_service.py`
- `backend/scripts/verify_day15_c_migration.py`
- `docs/sprint/day-15/DAY_15_BATCH_C_ORCHESTRATION_AUDIT.md`
- `docs/sprint/day-15/DAY_15_BATCH_C_ACCEPTANCE_MATRIX.md`
- `docs/sprint/day-15/DAY_15_BATCH_C_MIGRATION_ACCEPTANCE.md`
- `docs/sprint/day-15/DAY_15_REQUIREMENTS_GAP_MATRIX.md`
- `docs/sprint/day-15/DAY_15_FIX_PLAN.md`

## Verification

| Check | Result |
|---|---|
| Workflow, plan, graph and public/private publication matrix | **122 passed** |
| Engineering Plan API ownership/decision regressions | **14 passed** |
| Shared transition contract tests | Included above; retry, replay, invalid terminal reversal and cancellation passed |
| Dedicated PostgreSQL migration round trip | **PASS** |
| Alembic heads | **PASS** — one head `b5c6d7e8f9a0` |
| Python compileall | **PASS** |
| Frontend production build | **PASS** |
| Frontend ESLint | **PASS** |
| Live GitHub/Gemini | **NOT RUN — prohibited** |
| Heavy Docker language runners | **NOT RUN — out of scope** |

## Remaining limitations

- LangGraph intentionally remains the pre-coding computation engine. The
  persisted service is authoritative for coding, validation and publication;
  this batch reconciles them through one transition contract rather than moving
  security-sensitive decisions into graph prompts.
- Legacy approved plans remain readable and may start under the pre-existing
  current-plan/source checks, but are labeled as legacy decision evidence in the
  saved workflow context. They are not silently backfilled with a fabricated actor.
- Authenticated browser history rendering remains a later integration gate.


# Day 4 — AI Issue Analysis & Engineering Planning

Verified on 2026-10-10 on branch `codex/day-4-analysis-planning`, based on the approved Day 3 commit `8e2545f`. The work remains uncommitted and has not been merged, pushed, or published. `feature/coding` remains untouched at `9cfbf6f88d8d87f6971926d9cb94653e11e6c6c7`.

## 1. Features implemented

- Issue analysis now validates provider output through the existing `LLMClient` abstraction, applies a bounded 45-second generation deadline, sanitizes provider failures, and persists ordinary provider/validation failures in analysis history.
- Analysis screens separate reported issue evidence from AI inference, label confidence as a model self-assessment, and identify affected areas as unverified suggestions rather than repository-confirmed paths.
- Engineering plans now include business impact, implementation risk and rationale, rollback/recovery guidance, required-file suggestions with provenance, estimated-effort guidance, an implementation approach, ordered tasks and dependencies, and a testing strategy.
- Analysis and plan history remain associated with the correct issue. The UI supports generation, regeneration, retry, approval, rejection, refresh, and browser-back flows without combining onboarding with normal repository navigation.
- Provider unavailable and malformed-output failures have safe, persisted error states with retry actions. A newly generated analysis makes prior plans visibly stale and disables their approval/workflow actions.
- The shared confirmation dialog now traps keyboard focus, closes with Escape, starts on the safe cancel action, and restores focus to its opener.

## 2. Files created and modified

AI and contracts:

- `ai/agents/engineering_planner/main.py`
- `ai/agents/engineering_planner/schemas.py`
- `ai/agents/engineering_planner/validation.py`
- `ai/agents/issue_analyzer/main.py`
- `ai/agents/issue_analyzer/schemas.py`
- `ai/llm/gemini_client.py`
- `ai/llm/mock_client.py`
- `ai/llm/structured.py` (new)
- `ai/prompts/engineering_plan.py`
- `ai/prompts/issue_analysis.py`

Backend and migration:

- `backend/alembic/versions/d4a1b2c3e4f5_plan_review_details.py` (new)
- `backend/app/api/v1/issues.py`
- `backend/app/models/engineering_plan.py`
- `backend/app/repositories/engineering_plan_repository.py`
- `backend/app/repositories/issue_generation_lock.py` (new)
- `backend/app/schemas/engineering_plan.py`
- `backend/app/services/engineering_plan_service.py`
- `backend/app/services/issue_analysis_service.py`
- `backend/app/services/workflow_service.py`

Frontend:

- `frontend/src/features/issues/api/analysisApi.ts`
- `frontend/src/features/issues/api/engineeringPlanApi.ts`
- `frontend/src/features/issues/pages/AIAnalysisPage.tsx`
- `frontend/src/features/issues/pages/EngineeringPlanPage.tsx`
- `frontend/src/features/issues/styles/ai-analysis.css`
- `frontend/src/features/issues/utils/aiError.ts` (new)
- `frontend/src/features/onboarding/components/ConfirmDialog.tsx`

Tests, isolated verification, and evidence:

- `backend/app/tests/ai/agents/engineering_planner/test_day4_contract.py` (new)
- `backend/app/tests/ai/agents/engineering_planner/test_main.py`
- `backend/app/tests/ai/agents/issue_analyzer/test_main.py`
- `backend/app/tests/ai/llm/test_gemini_client.py`
- `backend/app/tests/api/test_engineering_plan.py`
- `backend/app/tests/api/test_workflows_api.py`
- `backend/app/tests/plan_fixtures.py` (new)
- `backend/app/tests/services/test_day4_review_safety.py` (new)
- `backend/app/tests/services/test_engineering_plan_service.py`
- `backend/scripts/day4_smoke_server.py` (new)
- `backend/scripts/verify_day4.py` (new)
- `docs/sprint/day-4/analysis-failure.jpg` (new)
- `docs/sprint/day-4/plan-approved.jpg` (new)
- `docs/sprint/day-4/README.md`

No dependency files were changed.

## 3. Routes and API behavior

The existing frontend routes remain in use:

- `/issues/:repositoryId/:issueNumber`
- `/issues/:repositoryId/:issueNumber/analysis`
- `/issues/:repositoryId/:issueNumber/engineering-plan`

The existing issue analysis, engineering-plan, decision, and workflow endpoints remain the public API surface. Day 4 adds no competing routes. Plan responses now expose nullable `review_details`; old database rows therefore remain readable. Stale source analysis is returned as `400 ENGINEERING_PLAN_STALE_ANALYSIS`, and a bounded lock conflict returns `409 ISSUE_GENERATION_BUSY`.

## 4. Schema, migration, and compatibility

Migration `d4a1b2c3e4f5` follows Day 3 migration `c7d2a9e4f1b3` and adds nullable JSONB `engineering_plans.review_details`. The isolated migration test upgraded a fresh database through the Day 3 head, inserted a legacy plan, upgraded to Day 4, and confirmed the historical summary remained intact with `review_details = NULL`.

Historical plans can still be displayed. A historical row without the new review contract cannot be newly approved or used to start a workflow; it must be regenerated. No migration was applied to a development or production database.

## 5. AI validation and reliability

- Structured output is revalidated even if a provider returns a Pydantic model instance.
- Extra fields, empty or oversized text, duplicate task IDs, missing dependencies, self-dependencies, cycles, and task ordering violations are rejected.
- Suggested file paths reject absolute paths, traversal, backslashes, percent/control characters, glob syntax, Windows device names, and unsafe trailing characters.
- Protected paths (`.git`, `.env*`, `.ssh`, `.aws`, `.github`) are rejected at every depth. Common manifests and configuration files are also rejected from model-inferred scope.
- Required files use the explicit `ai_suggestion` provenance. Day 4 does not claim that these paths exist in the repository.
- Provider initialization, provider execution, timeout, and malformed-output messages are bounded and sanitized before persistence or display.

## 6. Approval and rejection safety

- Generation and decisions take a bounded per-issue database row lock.
- Approval reloads the stored plan, verifies issue ownership/association, requires the latest completed analysis and latest plan, and reruns schema and semantic validation.
- Rejection is limited to completed plans awaiting a decision.
- Rejected, stale, legacy-incomplete, cyclic, or protected-path plans cannot start a workflow.
- Workflow start holds the issue lock while checking current analysis, current plan, plan validity, and approved status.
- A concurrent approve/reject test using separate database sessions and a barrier confirmed exactly one decision succeeds.

## 7. Tests, build, and lint

Backend isolated suite:

```text
backend/.venv/Scripts/python.exe backend/scripts/verify_day4.py
347 passed, 9 skipped, 17 warnings in 27.11s
```

This used PostgreSQL 18 with dedicated database `devpilot_day4_20261009_test`, Redis database 13, fake signing/provider credentials, and deterministic GitHub/AI replacements. The nine opt-in live GitHub tests were skipped. The warnings are existing Pydantic/Starlette deprecations and unawaited `AsyncMock` warnings in older GitHub fetcher tests.

Focused AI suite (also included in the full result):

```text
backend/.venv/Scripts/python.exe -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q
133 passed, 7 warnings
```

Frontend checks after the final dialog and stale-plan copy fixes:

```text
npm.cmd run lint
passed

npm.cmd run build
passed — 2032 modules transformed; built in 21.23s
```

`git diff --check` passed. The final tree contains only the listed uncommitted Day 4 changes.

## 8. Browser journey verified

The isolated browser fixture used the real FastAPI routes, authentication handoff, PostgreSQL persistence, Redis session flow, React application, and deterministic GitHub/AI substitutes. It verified:

- Issue Detail → AI Analysis → Engineering Plan → Approve
- A separate generated plan → Reject, including keyboard focus trapping and Escape behavior
- Provider-unavailable and malformed-output persistence, safe messages, disabled actions, and successful retry
- Regeneration after a newer analysis, stale-plan messaging, and blocked stale approval/workflow actions
- Two ordered tasks with a visible `T2` → `T1` dependency
- Reload and browser-back persistence, long fixture titles, history selection, loading states, and the 829 px-wide in-app browser layout without horizontal overflow

Evidence: [approved plan](./plan-approved.jpg) and [provider failure](./analysis-failure.jpg).

No workflow execution, GitHub write, live provider call, merge, push, or publication was performed.

## 9. Known limitations and unresolved issues

- The browser tool kept an effective width of 829 px after requesting a 390 px viewport. The dedicated mobile viewport check is therefore unverified; responsive CSS and the 829 px narrow layout were checked.
- Live Gemini and live GitHub integration behavior was not exercised. Tests and browser verification use deterministic replacements and label their generated data accordingly.
- AI generation still runs inside the request transaction. The 45-second provider timeout and 5-second competing-lock timeout bound normal failures, but a process crash can roll back the in-progress failure record; durable background jobs remain future work.
- Suggested files remain AI proposals until a later repository-inspection phase verifies them. Protected/configuration paths stay blocked.
- Development and production databases have not been migrated. Before running this branch against an intended local database, apply the reviewed Alembic upgrade to that database explicitly.
- Existing test warnings remain; no check was weakened to hide them.

## 10. Day 5 readiness

Day 4 is ready for review with the limitations above. The analysis-to-plan journey, failure paths, stale authorization protections, migration compatibility, backend regression suite, frontend build, and lint are verified. Day 5 has not started and requires separate approval.

## Local verification

With the project's PostgreSQL and Redis services running, the isolated backend verification command is:

```powershell
backend/.venv/Scripts/python.exe backend/scripts/verify_day4.py
```

For the deterministic website journey, start the fixture API from the repository root:

```powershell
backend/.venv/Scripts/python.exe backend/scripts/day4_smoke_server.py
```

Then start the frontend in a second terminal:

```powershell
cd frontend
$env:VITE_API_URL = 'http://localhost:8014/api/v1'
npm.cmd run dev -- --host localhost --port 5174 --strictPort
```

Open `http://localhost:8014/__test__`, choose fixture sign-in, and follow the Issue Detail → AI Analysis → Engineering Plan flow. The control page can switch the deterministic provider between success, unavailable, and malformed-output modes without contacting GitHub or an AI provider.

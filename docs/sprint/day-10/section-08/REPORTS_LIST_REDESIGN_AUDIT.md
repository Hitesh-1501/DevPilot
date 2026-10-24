# Section 08 Batch 01 — Reports List Redesign Audit

Date: 22 October 2026 (Asia/Calcutta)

## Scope

This batch changes only the Reports list and the existing reports read API needed to support accurate filtered metrics, charts, search, and sorting. Report detail, dashboard, workflow, publication, and external export behavior were not changed.

Visual references inspected:

- Target: `C:/Users/Asus/Documents/DevPilotAI_resouces/08_Supporting_Screens/target_screens/reports_list.png`
- Empty state: `C:/Users/Asus/Documents/DevPilotAI_resouces/08_Supporting_Screens/target_screens/reports_empty_state_screen.png`
- Previous implementation: `C:/Users/Asus/Documents/DevPilotAI_resouces/08_Supporting_Screens/current_design/reports_list.png`

## Before / after assessment

The previous page used a narrow generic layout, immediately requested data for every filter edit, exposed only three summary cells, had no charts, and allowed table content to wrap into unreadable columns. Search, server-backed sorting, measured duration, truthful stage distribution, a structural loading state, and a distinct filtered-empty state were absent.

The redesigned page now provides:

- A target-aligned header with a Reports icon, concise purpose, real last-updated timestamp, and explicit refresh action.
- A compact filter surface with draft controls and an Apply action. Invalid date ranges are blocked next to the controls rather than sent to the API.
- Four evidence-backed summary cards: matching workflows, successful validated workflows, failed workflows, and average measured execution duration.
- A success trend and current-stage distribution derived across the complete filtered result set on the server. The charts are not calculated from the current 20-row page.
- A workflow history panel with server-backed issue/repository search, stable sorting, pagination, readable status and validation details, and links bound to the exact saved run.
- Skeleton, request error/retry, no-history, and no-filter-match states.
- Responsive layouts for desktop, tablet, and mobile. At mobile width the table becomes labeled run cards, long issue/repository text wraps, and links remain usable without page-level horizontal overflow.

No trend deltas, sparklines, coverage, test totals, publication success, or export control were added because the current backend does not persist evidence for those claims or expose a supported export operation.

## Reporting semantics

The existing `GET /api/v1/reports` route remains ownership-scoped and uses the existing Router → Service → Repository → SQLAlchemy path.

A run counts as successful only when:

1. The saved workflow status is `completed`.
2. Every persisted task is completed.
3. At least one task has a saved code proposal.
4. The persisted post-change result is completed.

A completed coding run with missing or failed downstream validation therefore does not appear as successful. Failed totals include a failed run, a failed saved task, or a failed post-change result. Cancelled runs remain a separate terminal state. Publication is deliberately excluded from the success claim; no PR is described as published without a separately persisted, verified publication result.

Average duration uses only runs with a real `completed_at` timestamp at or after `created_at`. Missing or inconsistent timestamps are excluded and the UI displays `Unavailable` when no measured duration exists.

Search matches saved issue titles and repository full names. Sorts use an explicit allowlist and a workflow ID tie-breaker, producing stable pagination.

## Files changed

### Frontend

- `frontend/src/features/application/pages/ReportsPage.tsx`
  - Rebuilt the Reports list structure, interactions, charts, table, and page states.
- `frontend/src/features/application/styles/application.css`
  - Added scoped Reports desktop, tablet, mobile, loading, empty, chart, and table-card styling.
- `frontend/src/features/application/api/applicationApi.ts`
  - Added typed report aggregation, current-stage, search, and sort fields.
- `frontend/src/features/application/utils/reportPresentation.ts`
  - Added deterministic status, stage, duration, tone, and chart-path presentation helpers.
- `frontend/src/features/application/utils/reportPresentation.test.mjs`
  - Covers unavailable durations, status semantics, and trend construction.

### Backend

- `backend/app/api/v1/application.py`
  - Added bounded search and allowlisted sort parameters to the existing Reports route.
- `backend/app/repositories/application_repository.py`
  - Applied owned, filtered search/sort queries and collected complete filtered aggregate evidence.
- `backend/app/services/application_service.py`
  - Added truthful success/failure classification, measured duration, last-updated, stage distribution, and daily trend aggregation.
- `backend/app/schemas/application.py`
  - Extended the response schema without altering persisted models or requiring a migration.
- `backend/app/tests/api/test_application_api.py`
  - Added response aggregation and server-backed search assertions.
- `backend/app/tests/services/test_application_reports.py`
  - Added focused status-classification regression tests.

No dependency or database-schema changes were introduced.

## Verification

| Check | Result |
|---|---|
| `node --test src/features/application/utils/reportPresentation.test.mjs` | PASS — 3 tests |
| `npm.cmd run build` | PASS — TypeScript and Vite production build, 2,055 modules |
| `npm.cmd run lint` | PASS |
| Isolated report semantics pytest | PASS — 2 tests |
| Reports API database regression | PASS — 1 test against `devpilot_db_pytest_test`; 7 existing Pydantic deprecation warnings |
| Python compile check for changed backend modules | PASS |

The first API regression exposed a Pydantic forward-reference collision between the trend field name `date` and the imported type. The schema now aliases the Python date type explicitly, and the corrected API test passes.

## Browser and screenshot evidence

The real development route at `http://localhost:5173/reports` was opened in an isolated browser. It redirected to `http://localhost:5173/login` because that browser had no authenticated DevPilot session. OAuth was not started and credentials were not copied or fabricated for visual evidence.

Consequently, authenticated 1440 px, 1024 px, and 390 px screenshots remain pending. The production component was not visually accepted from build output alone. The responsive rules are implemented and compiler/lint verified, but final pixel comparison requires an authenticated browser session supplied through the normal application flow.

## Remaining limitations

- Visual comparison at the three requested widths remains pending for lack of an authenticated browser session.
- The trend groups runs by their saved start date; it does not imply causal performance or publish success.
- Stage distribution represents each run's persisted `current_stage`, including `Not started` when absent. It does not fabricate completed stages.
- The page intentionally has no Export action because no supported Reports export contract exists.

## Assessment

**PARTIAL — implementation and automated verification pass; authenticated visual acceptance and screenshots remain pending.**

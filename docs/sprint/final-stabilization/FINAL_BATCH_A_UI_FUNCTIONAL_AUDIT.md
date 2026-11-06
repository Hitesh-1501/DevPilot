# Final Stabilization — Batch A UI & Functional Audit

Date: 2026-11-06

Branch: `codex/final-stabilization-release`

Baseline: `988ce44` (`develop`, including the merged Days 16–18 Knowledge Base work)

## Scope and safety

This pass was limited to repository search, affected search/dropdown presentation,
Knowledge Base state verification, and Reports/Report Details correctness. It made
no GitHub writes, AI-provider calls, production/development database mutations,
commits, pushes, merges, deployments, schema changes, or dependency changes.

## Confirmed root causes

1. The global header and Repositories page only supported an explicit submitted
   search. They had no bounded two-character suggestion lifecycle, keyboard
   selection, stale-response protection, or account-change invalidation.
2. Repository search presentation was duplicated across pages. Its nested form,
   input, and page-specific focus rules produced visually heavy focus borders.
3. The onboarding repository picker filtered after one character, which was
   inconsistent with the approved two-character suggestion threshold.
4. Reports treated `validation_failed` as failed evidence but excluded it from
   the terminal denominator used for success rate. This made the displayed rate
   contradict the persisted lifecycle evidence.
5. Reports filter selects used the browser's default color scheme and a heavy
   outline. On platforms that honor `color-scheme`, the options could appear as a
   bright native popup inconsistent with DevPilot.
6. The reported Knowledge Base infinite-skeleton defect was already fixed in the
   merged Days 16–18 baseline. The active page has independent abortable
   repository/knowledge requests, request identities, timeout classification,
   and explicit loading, data, empty, error, and timeout render paths.

## Changes implemented

### Repository suggestions

- Added one shared `RepositorySearchBox` used by the global header and
  Repositories page.
- Suggestions begin after two trimmed characters and use the existing authorized,
  account-scoped repository endpoint with a maximum of eight results.
- Preserved explicit full-search submission.
- Added Arrow Up/Down wrapping, Enter selection, Escape close, mouse selection,
  visible active option, and combobox/listbox relationships.
- Clicking a suggestion navigates to the existing `/repositories/:id` route.
- Added a 180 ms debounce, an 8 second request timeout, `AbortController`, request
  identity checks, and pending-debounce cancellation.
- Account changes abort requests, clear suggestions, and cause a same-query fetch
  to be evaluated against the new account rather than retaining old results.
- The onboarding picker now begins local filtering after two characters and
  exposes an accessible threshold hint. It still performs no automatic GitHub
  synchronization.

### Search and dropdown presentation

- Centralized repository search styles in a scoped dark-theme stylesheet.
- Replaced nested bright focus borders with a single subtle token-derived ring.
- Added dark suggestion states for loading, no matches, error, hover, keyboard
  focus, and selected options.
- Existing repository visibility and language filters were already custom dark
  menus, so their implementation was preserved.
- Reports native selects now request a dark browser color scheme, use dark option
  colors where supported, and retain a restrained accessible focus indicator.

### Reports and Report Details

The audited persisted flow is:

`PostgreSQL workflow/report rows -> repository -> ApplicationService/reporting
service -> /api/v1/reports and /api/v1/reports/{run_id}/artifact -> ReportsPage
and ReportDetailsPage`.

- Ownership remains enforced by repository/service queries.
- Report list filters, pagination, lifecycle status, saved durations, and metrics
  continue to come from persisted values.
- Report details still perform a read-only artifact GET on navigation. Artifact
  generation/refresh remains an explicit user POST; opening the page does not
  generate an artifact.
- Missing artifacts remain absent/404, stale artifacts remain stale/409 until an
  explicit refresh, and artifact versions/provenance remain intact.
- Fixed terminal success-rate classification so `validation_failed` is included
  as terminal failure evidence. `coding_complete` and `awaiting_publication`
  remain non-terminal and are not misrepresented as final outcomes.

### Knowledge Base verification

The merged implementation was preserved. Source and automated checks confirm:

- skeletons render only for an actual initial request;
- empty responses settle to the illustrated empty state;
- network/backend failures settle to the illustrated error state with Retry;
- abort/timeout failures settle to the timeout state with Retry;
- valid rows render the list/detail experience;
- late repository or knowledge responses cannot overwrite the current request;
- private knowledge remains policy-blocked.

## Files changed

- `backend/app/services/application_service.py`
- `backend/app/tests/services/test_application_reports.py`
- `frontend/src/components/AppHeader.tsx`
- `frontend/src/features/application/styles/application.css`
- `frontend/src/features/dashboard/styles/dashboard-shell.css`
- `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`
- `frontend/src/features/repositories/components/RepositorySearchBox.tsx`
- `frontend/src/features/repositories/finalBatchA.test.mjs`
- `frontend/src/features/repositories/pages/RepositoriesPage.tsx`
- `frontend/src/features/repositories/styles/repositories.css`
- `frontend/src/features/repositories/styles/repository-search-box.css`
- `frontend/src/features/repositories/utils/repositorySearch.ts`
- Batch A documentation in `docs/sprint/final-stabilization/`

No dependencies or migrations were added.

## Verification evidence

| Check | Result | Evidence |
|---|---:|---|
| Full frontend Node tests | PASS | 192 passed, 0 failed |
| Repository AI contract | PASS | 2 passed |
| Repository persisted search tests | PASS | 6 passed using guarded `devpilot_db_pytest_test` |
| Report service classification | PASS | 3 passed |
| Application/reporting persisted API tests | PASS | 7 passed using guarded `devpilot_db_pytest_test` and isolated test Redis configuration |
| Frontend production build | PASS | 2,091 modules; existing large-chunk warning only |
| ESLint | PASS | 0 errors |
| Python compilation | PASS | `backend/app` and `ai` |
| In-chat authenticated browser | BLOCKED | IAB could not reach host Vite: `ERR_CONNECTION_TIMED_OUT` |
| 1440/1024/768/390 visual acceptance | NOT RUN | Requires browser-to-host connectivity and an authenticated fixture session |

The checked-in `backend/.venv` still lacks a runnable pytest installation. Tests
were executed with the available system Python and the required project
`PYTHONPATH`; persisted suites remained protected by the existing `_test`
database guard.

## Remaining limitations

- Native select popup rendering is ultimately browser/OS controlled. The dark
  color-scheme hint and option colors are applied, while repository filters keep
  using the existing fully styled custom menu.
- Authenticated browser interaction and responsive screenshots remain pending
  because the in-chat browser cannot access the host Vite server. Automated
  interaction contracts and production rendering compilation passed, but these
  are not substitutes for visual acceptance.
- The existing Vite chunk-size warning is unrelated to this focused stabilization
  work and was not changed.

## Batch A verdict

**PARTIAL ACCEPTANCE** — scoped implementation and deterministic/persisted checks
pass. Authenticated multi-viewport browser acceptance remains blocked by local
browser connectivity and is not claimed as complete.

# DevPilot Day 6 — Remaining Application Functionality

Verified on 2026-10-10 on branch `codex/day-6-app-functionality`, created from the clean approved Day 5 compatibility baseline `a850b76`. The branch preserves the legacy workflow string-branch response adapter and all prior Day 1–5 security controls. `feature/coding` was not merged or modified.

## 1. Features completed

- Dashboard totals and recent repository, issue, and workflow activity now come from authenticated, owner-scoped PostgreSQL records.
- Reports provides paginated workflow history with status, repository, and date filters; task outcomes and persisted code-change counts; and links to the exact workflow run, issue analysis, and engineering plan.
- Workflow pages can load an exact owned run by `runId`, while normal issue navigation continues to show the latest run.
- Notifications persist supported plan decisions and workflow/coding-task outcomes. Unique per-user event keys prevent duplicates. Read/unread state, unread totals, mark-read, mark-all-read, timestamps, resource navigation, and empty states are supported.
- Settings shows DevPilot account details, GitHub connection status, and persisted repository configurations. Editing remains in the existing validated repository settings screen. Logout uses the existing session-revocation and cache-clearing path.
- Profile shows the authenticated DevPilot/GitHub identity, avatar, email, account timestamps, refresh-safe state, and retry behavior. GitHub-managed identity remains read-only.
- Sidebar, header notification badge, profile menu, and all Day 6 routes use the existing application shell and theme.

## 2. Files created and modified

Backend additions include `app/api/v1/application.py`, `app/models/notification.py`, `app/repositories/application_repository.py`, `app/repositories/notification_repository.py`, `app/schemas/application.py`, `app/services/application_service.py`, `app/services/notification_service.py`, the notification migration, and `app/tests/api/test_application_api.py`.

Existing backend router, model registry, engineering-plan decision endpoints, and workflow execution endpoints were updated to register the APIs and emit notifications in the same database transaction.

Frontend additions are under `frontend/src/features/application/` for the shared API, Reports, Notifications, Settings, Profile, and styles. The dashboard, application routes, header, workflow history hooks/pages, and shell styles were updated. The feature matrix was updated only for verified behavior.

No dependency was added or upgraded.

## 3. New APIs

- `GET /api/v1/dashboard`
- `GET /api/v1/reports`
  - bounded pagination (`1..100` per page)
  - optional validated status, repository, `date_from`, and `date_to` filters
  - rejects reversed date ranges
- `GET /api/v1/notifications`
  - bounded pagination and optional unread-only filter
- `POST /api/v1/notifications/{notification_id}/read`
- `POST /api/v1/notifications/read-all`
- `GET /api/v1/settings`

All endpoints require authentication. Aggregates and histories are joined through the authenticated user's GitHub account and repositories. Notification mutations require direct user ownership.

## 4. Database schema and migration

Alembic revision `e6f7a8b9c0d1` adds `notifications` with user ownership, an event key, kind, title, message, internal resource URL, read state, created timestamp, and read timestamp. `(user_id, event_key)` is unique and notification creation uses `ON CONFLICT DO NOTHING` for concurrency-safe deduplication.

The migration upgraded the dedicated `devpilot_day4_20261009_test` database from `d4a1b2c3e4f5` to the new head without deleting existing rows. Day 1–5 tables and historical workflow JSON remain unchanged.

## 5. Dashboard verification

API/database tests prove repository, open issue, workflow, task outcome, and code-change counts exclude another user's records. The browser fixture displayed one persisted repository, one open issue, one completed workflow, recent issue activity, recent workflow activity, and correct navigation. Empty data is represented as zero or an explicit empty state; no statistics are fabricated.

## 6. Reports verification

Tests cover persisted workflow totals, completed and failed task outcomes, code-change counts, owner isolation, status filtering, empty filtered results, and invalid date ranges. The browser displayed the deterministic workflow, measured counts, repository association, timestamps, and Workflow/Analysis/Plan links. Exact workflow links include the persisted run ID.

No productivity, time-saving, coverage, AI-accuracy, or provider-performance metric is calculated because those values are not stored.

## 7. Notifications verification

Tests prove duplicate event emission creates one row, unread state persists, marking read records a timestamp, and another authenticated user cannot read or mutate the notification. Plan approval/rejection and workflow/coding-task outcomes emit notifications within the existing transaction.

The browser displayed read and unread notifications, showed the correct unread badge, marked all notifications read, cleared the badge, and retained the read state after refresh.

## 8. Settings and Profile verification

Tests and browser checks verified authenticated account data, onboarding completion, GitHub connection identity, persisted configured branch and supported flags, repository settings links, profile metadata, and read-only GitHub identity labeling. No access token, refresh token, provider key, or other credential is returned by the new contracts.

Settings does not introduce global toggles that the backend cannot persist. Repository changes continue through the existing owner-checked validation/save API.

## 9. Navigation and browser verification

A temporary loopback-only browser fixture used the dedicated PostgreSQL test database, Redis DB 13, a deterministic account/repository/issue/plan/workflow, and persisted notifications. It made no GitHub or AI calls and was removed after verification.

Verified routes:

- `/dashboard`
- `/reports`
- `/notifications`
- `/settings`
- `/profile`
- existing report links to issue workflow, analysis, and engineering plan

Refresh preserved authentication and notification read state. Browser back returned from Profile to Settings. The shared header and sidebar remained present. No browser console error was observed; the existing React Router v7 future-flag warnings remain.

## 10. Tests, build, and lint

Focused Day 6 plus engineering-plan/workflow regression tests:

```text
34 passed, 7 warnings in 12.02s
```

The final focused application/workflow regression rerun after the last navigation change passed:

```text
21 passed, 7 warnings in 8.63s
```

Complete backend suite against the dedicated migrated PostgreSQL database and isolated Redis DB, with live GitHub disabled:

```text
382 passed, 9 skipped, 17 warnings in 35.51s
```

The skips are the opt-in live GitHub tests. Existing Pydantic/Starlette deprecations and unrelated `AsyncMock` warnings remain.

Frontend production build:

```text
passed — 2,040 modules transformed in 9.30s
```

Frontend ESLint passed with no reported errors. `alembic heads` reports the single expected head `e6f7a8b9c0d1`. `git diff --check` found no whitespace errors; Git emitted only an LF-to-CRLF working-copy warning for `DashboardPage.tsx`.

## 11. Remaining defects and unsupported requirements

- Notifications begin with events emitted after this migration; historical plan/workflow events are not backfilled because a safe one-time product policy was not specified.
- The app has no background worker or real-time transport. Notifications refresh on navigation and after local read actions.
- Stored repository flags are shown and remain editable through existing validated configuration, but full runtime enforcement of every legacy flag remains incomplete.
- AI/provider timing, token usage, cost, coverage, productivity, time saved, and AI accuracy are unavailable because DevPilot does not persist authoritative measurements.
- Report history is bounded and paginated; no PDF/export/external analytics were added.
- Live GitHub/provider behavior was not exercised. Browser verification used deterministic local fixtures.
- Comprehensive viewport/accessibility redesign remains Day 7/8 work.

## 12. Day 7 readiness

Day 6 provides functional persisted Dashboard, Reports, Notifications, Settings, and Profile screens with authenticated isolation, truthful data, exact history navigation, tested persistence, and shared-shell navigation. Day 7 can proceed to the separately approved visual refinement or remaining sprint slice after review. It should not infer unsupported analytics or weaken the existing approval, ownership, branch, or patch-validation gates.

# Route, screen, and API inventory

Audited from `frontend/src/app/App.tsx` and backend router/schema code at
`8c14181`. The browser journey was not run. Component existence means source
exists, not that the complete flow has been verified.

## Actual frontend routes

Paths under `features/` below are relative to `frontend/src/`.

| Actual route | Screen / source | Boundary and verified source-level behavior | Remaining states / navigation |
|---|---|---|---|
| `/` | `features/landing/pages/LandingPage.tsx`, `HomeRoute` | Public; authenticated flag redirects to dashboard. Session splash precedes routing. | Capability claims must reflect shipped features; live session validity is not checked by HomeRoute. |
| `/login` | `features/auth/pages/LoginPage.tsx` | Public; starts backend GitHub redirect, connecting indicator. | Offline/timeout and denied OAuth recovery; keyboard/responsive review. |
| `/auth/github/callback` | `features/auth/pages/GitHubCallbackPage.tsx` | Exchanges one-time code, loads profile, chooses onboarding/dashboard; visible error/loading. | Atomic backend handoff/browser binding; replay/expired-code/reload checks. |
| `/onboarding/configuration` | `features/onboarding/pages/ConfigurationPage.tsx` | Protected; actually a GitHub Connected intro, not the configuration form. | Static `Username` label and connection claim; verify real account state. |
| `/onboarding/repository-access` | `features/onboarding/pages/RepositoryAccessPage.tsx` | Protected onboarding repository selector/search/sync with selected state. | Network/rate-limit/permission states; large accounts and retry. This is not normal repository navigation. |
| `/onboarding/repository-permissions` | `features/onboarding/pages/PermissionsPage.tsx` | Protected permissions step. | Match permission requirements to enabled features; don't require PR write for read-only work. |
| `/onboarding/project-configuration` | `features/onboarding/pages/ProjectConfigurationPage.tsx` | Protected; loads branch/config, calls validate then save, saving feedback. | Validation must be enforced at API save; preserve form on timeout; show only supported feature toggles. |
| `/onboarding/ready` | `features/onboarding/pages/ReadyPage.tsx` | Protected; checks selected repo/saved/completed Zustand flags; redirects to dashboard after 4 seconds. | Client flags are not authoritative persisted access/config validation; reload/returning-user tests. |
| `/dashboard` | `features/dashboard/pages/DashboardPage.tsx` | Protected AppLayout; real profile name, fabricated metrics/repositories plus unconditional empty cards. | Replace hard-coded data and contradictions; loading/empty/error/retry; link normal repository flow. |
| `/repositories` | `Placeholder` in `app/App.tsx` | Protected heading only. | Normal list/search/detail/branch/settings journey missing. |
| `/issues` | `features/issues/pages/IssuesListPage.tsx` | Protected AppLayout; repository/status/priority/search filters, sync, pagination, loading/error/empty. | Account-wide pagination/fan-out, client priority filtering, timeout/offline and 403 distinctions. |
| `/issues/:repositoryId/:issueNumber` | `features/issues/pages/IssueDetailPage.tsx` | Body/metadata/labels/comments; analysis entry and GitHub links. | Comments failure silently becomes no comments; repository name resolved from first 100 repos; stale request handling. |
| `/issues/:repositoryId/:issueNumber/analysis` | `features/issues/pages/AIAnalysisPage.tsx` | Analyze/retry and structured result display. | Confidence not rendered; affected areas not verified paths; provider-specific unavailable/timeout UI. |
| `/issues/:repositoryId/:issueNumber/engineering-plan` | `features/issues/pages/EngineeringPlanPage.tsx` | Plan generation/history data, tasks, dependencies, testing strategy, effort estimate, approve/reject and workflow handoff. | Missing impact/risk/rollback/required-files data; effort provenance; concurrent approval and regeneration behavior. |
| `/issues/:repositoryId/:issueNumber/workflow` | `features/workflow/pages/WorkflowPage.tsx` | Latest issue run, repository-understanding card, tasks/timeline, start/cancel/retry; query hooks. | Active graph ends ready_for_execution; no active coding action/viewer; durable progress and selectable old run details need work. |
| `/engineering-plan` | `features/workflow/pages/WorkflowsListPage.tsx` | Sidebar label is AI Workflow; actual route is workflow list/history, not plan editor. | Preserve compatibility while considering a clearer alias later; do not assume `/workflows` exists. |
| `/reports` | `Placeholder` | Protected heading only. | No reports list/detail/result contract. |
| `/notifications` | `Placeholder` | Protected heading only. | No read/unread persistence, list or notification contract. |
| `/settings` | `Placeholder` | Protected heading only. | Repository config/theme exist elsewhere; no general settings UI. |
| `*` | `Navigate` to `/` | Unknown routes return home/dashboard. | No explicit not-found screen. |

There is no `/profile`, repository detail, branch-detail, test-results, review,
documentation, PR, or knowledge route in the active router. The candidate
`CodeChangeViewer.tsx` on `feature/coding` is an inline workflow component, not a
standalone route. Do not invent current routes for illustrated screens.

## Required navigation versus current capability

**Initial access:** Login -> GitHub OAuth -> callback validation -> repository
configuration/permission/validation -> Ready -> Dashboard. This is represented
by the existing auth/onboarding routes, with the safety/state gaps above.

**Normal navigation:** Dashboard -> Repositories List -> Repository Details ->
Branches / Issues / Settings. This is blocked by the placeholder repository page
and absent details. Reuse onboarding APIs, not the entire onboarding navigation
and completion state. A future `/repositories/:repositoryId` route with tabs is
a **proposal only**, to be settled in Day 3; current issue URLs remain stable.

**Core engineering:** Issue Detail -> Analysis -> Engineering Plan -> Human
Approval -> Workflow -> Repository Understanding -> Task Breakdown -> Coding ->
Patch Validation -> Code Change Viewer. Active implementation stops at task
handoff. Candidate Week 5 code needs R5-R8 fixes before the remainder is usable.

**Later stage:** impact -> testing -> review -> documentation -> developer
approval -> PR, plus reports/history/knowledge. These illustrated paths are not
registered routes or working agents. Define routes only with approved backend
contracts and testable slices.

## API contract groups used in the feature matrix

All versioned endpoints below have prefix `/api/v1`. Schema details come from
`backend/app/schemas`; request bodies and authentication are enforced server-side.
The complete literal method/path inventory follows these groups.

**A - Authentication.** `GET /auth/github` redirects to GitHub; callback receives
code/state/error and produces a frontend handoff redirect on success.
`POST /auth/github/exchange` accepts `{code}`. Refresh/logout accept
`{refresh_token}`. Tokens include access_token, refresh_token, token_type,
expires_in. `GET /auth/me` returns user identity plus onboarding_completed.
Auth failures use 401; the current callback denial returns API error rather than
a complete frontend recovery transition. Raw credentials must never be logged.

**B - Repositories/configuration.** List supports search/page/per_page (up to
100) and returns repositories plus total_count/total_pages/has_next/has_previous.
Sync is capped at 20 pages x 100 entries. Branches have page/per_page and Link
pagination. Permissions returns repository_id and capability booleans.
Configuration GET returns owner/name/configured_branch and three AI/PR flags.
Validation body currently contains only repository_id and configured_branch;
response contains valid, errors, branch and permission map. Save body adds
ai_analysis_enabled, automatic_issue_analysis_enabled and
draft_pull_requests_enabled. This mismatch prevents capability-aware validation
without a small contract extension. Repository ownership is checked. No dedicated
repository-detail endpoint exists.

**C - Issues/comments.** Repository-scoped sync/list/detail; state/search/page/
per_page list parameters; UUID repository identity plus GitHub issue number.
Issues persist title/body/state/labels/author/assignee/comments_count/timestamps.
Comments are read live from GitHub with pagination. Foreign repositories denied;
unsynced/missing issue returns a not-found response. A partial page is not a
complete cross-repository search result.

**D - Analysis.** Analyze mutation, latest analysis, append-only analyses history.
Response: id, issue_id, status, model_used, problem_summary, possible_cause,
severity, affected_areas, recommendations, confidence, error_message, created_at.
Confidence is a bounded model assessment. No verified affected-file evidence
field. Mock output labels itself `[mock]`; live execution not checked in audit.

**E - Plan/approval.** Generate/latest/history plus plan-specific approve/reject.
Response: id, issue_id, analysis_id, status, approval_status, model_used,
summary, approach, tasks, testing_strategy, error_message, created_at. Tasks:
id/title/description/type/priority/dependencies/estimated_complexity. No impact,
plan risk, required-file, rollback or time-estimate fields. Completed analysis
required; completed/awaiting_approval plan can be decided. Rejected/unapproved
plans are refused by workflow start.

**F - Workflow.** Start body `{repository_id, issue_number, plan_id?}`; latest plan
used when omitted. List filters repository_id/issue_number; detail by run UUID;
cancel mutation. Response: repository/issue/plan IDs, status/current_stage/
current_task_id, stages, tasks, repository_understanding, errors, events,
created/updated/completed timestamps. Task fields add files, verified flag,
expected outcome, status/order/agent. Current start runs synchronously through
LangGraph before commit. Later stage enum labels are not agent implementations.

**G - Candidate coding, not active.** `feature/coding` adds
`POST /api/v1/workflows/{run_id}/tasks/{task_id}/execute`, returning extended
WorkflowRunResponse with task branch/code_change and code_changes. CodeChangeResult
has task_id/summary/files/risk_notes/dependencies_added. FileModification has
path/action/explanation/new_content/patch/original_content. Validator has
is_valid/errors/warnings/validated_files. This is source-reviewed, not live-tested.
It publishes no commits/PRs; remote ref creation may fail and fall back to a warning.

**Errors and health.** AppException uses `{error:{code,message}}`; framework
validation errors use FastAPI's detail structure, so frontend normalization must
handle both. GitHub exceptions are not uniformly translated at every route.
`/api/v1/health` returns a static API-health response, not dependency readiness;
the audit separately probed PostgreSQL and Redis. `/` returns a welcome message.

## Actual backend endpoint inventory

The following table is generated from the inspected route decorators, with
the registered router/version prefixes applied. It contains 31 method/path pairs
across 28 distinct paths. It excludes candidate contract G.

| Method | Actual path | Source / handler |
|---|---|---|
| GET | /api/v1/auth/me | backend/app/api/v1/auth.py:52 - get_current_user_profile |
| POST | /api/v1/auth/refresh | backend/app/api/v1/auth.py:78 - refresh_access_token |
| POST | /api/v1/auth/logout | backend/app/api/v1/auth.py:92 - logout |
| GET | /api/v1/auth/github | backend/app/api/v1/auth.py:109 - github_login |
| GET | /api/v1/auth/github/callback | backend/app/api/v1/auth.py:131 - github_callback |
| POST | /api/v1/auth/github/exchange | backend/app/api/v1/auth.py:233 - github_oauth_exchange |
| POST | /api/v1/github/repositories/sync | backend/app/api/v1/github.py:60 - sync_github_repositories |
| GET | /api/v1/github/repositories | backend/app/api/v1/github.py:133 - list_github_repositories |
| GET | /api/v1/github/repositories/{repository_id}/branches | backend/app/api/v1/github.py:193 - list_repository_branches |
| GET | /api/v1/github/repositories/{repository_id}/permissions | backend/app/api/v1/github.py:273 - get_repository_permissions |
| GET | /api/v1/github/repositories/{repository_id}/configuration | backend/app/api/v1/github.py:344 - get_repository_configuration |
| POST | /api/v1/github/repositories/{repository_id}/configuration/validate | backend/app/api/v1/github.py:409 - validate_repository_configuration |
| POST | /api/v1/github/repositories/{repository_id}/configuration | backend/app/api/v1/github.py:436 - save_repository_configuration |
| GET | /api/v1/health | backend/app/api/v1/health.py:23 - health_check |
| POST | /api/v1/github/repositories/{repository_id}/issues/sync | backend/app/api/v1/issues.py:115 - sync_repository_issues |
| GET | /api/v1/github/repositories/{repository_id}/issues | backend/app/api/v1/issues.py:184 - list_repository_issues |
| GET | /api/v1/github/repositories/{repository_id}/issues/{issue_number} | backend/app/api/v1/issues.py:234 - get_repository_issue |
| GET | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/comments | backend/app/api/v1/issues.py:269 - list_issue_comments |
| POST | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/analyze | backend/app/api/v1/issues.py:366 - analyze_repository_issue |
| GET | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/analysis | backend/app/api/v1/issues.py:443 - get_latest_issue_analysis |
| GET | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/analyses | backend/app/api/v1/issues.py:477 - list_issue_analyses |
| POST | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/engineering-plan | backend/app/api/v1/issues.py:554 - generate_engineering_plan |
| GET | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/engineering-plan | backend/app/api/v1/issues.py:604 - get_latest_engineering_plan |
| GET | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/engineering-plans | backend/app/api/v1/issues.py:638 - list_engineering_plans |
| POST | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/engineering-plan/{plan_id}/approve | backend/app/api/v1/issues.py:692 - approve_engineering_plan |
| POST | /api/v1/github/repositories/{repository_id}/issues/{issue_number}/engineering-plan/{plan_id}/reject | backend/app/api/v1/issues.py:729 - reject_engineering_plan |
| POST | /api/v1/workflows | backend/app/api/v1/workflows.py:95 - start_workflow |
| GET | /api/v1/workflows | backend/app/api/v1/workflows.py:138 - list_workflows |
| GET | /api/v1/workflows/{run_id} | backend/app/api/v1/workflows.py:175 - get_workflow |
| POST | /api/v1/workflows/{run_id}/cancel | backend/app/api/v1/workflows.py:185 - cancel_workflow |
| GET | / | backend/app/main.py:106 - root |

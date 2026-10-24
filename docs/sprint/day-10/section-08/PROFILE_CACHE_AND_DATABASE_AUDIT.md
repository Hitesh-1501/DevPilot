# Profile Analytics Caching and PostgreSQL Persistence Audit

Audit date: 23 October 2026. Scope: the active `codex/day-10-ui-redesign`
checkout. The running source, SQLAlchemy metadata, Alembic chain and a read-only
inspection of the configured development PostgreSQL database were treated as the
source of truth. Historical diagrams were used as intent only.

## Outcome

Profile analytics had two confirmed cache gaps. `ProfilePage` fetched Dashboard,
GitHub analytics and Notifications into component state on every mount, and the
backend retained external GitHub analytics only in Redis for five minutes. A
navigation remount therefore always reached the backend, while a Redis expiry or
backend restart repeated the bounded GitHub request fan-out.

The fix adds user/account-isolated TanStack Query entries and one coherent,
validated PostgreSQL snapshot per GitHub account, observation period and source.
No chart-specific tables were created. Reports, Dashboard metrics, activity
history and workflow metrics remain derived from their existing durable records.

The read-only database inspection found **14 application tables** plus
`alembic_version` at revision `b9c0d1e2f3a4`. The new migration adds one table,
so the current code-defined schema contains **15 application tables** plus the
framework-owned `alembic_version` table. The development database was not
upgraded. Migration `c0d1e2f3a4b5` was applied and tested only through the
guarded `*_test` database fixture.

## Profile cache implementation

### Frontend

The Profile support data now uses three separate, user-keyed query families:

| Data | Query key | staleTime | gcTime | Invalidation |
| --- | --- | ---: | ---: | --- |
| Local Dashboard/workflow metrics | `profile-data/dashboard/{user}` | 1 minute | 15 minutes | Workflow start/cancel/task/post-change/publication changes and repository sync/configuration save |
| External GitHub analytics | `profile-data/github-analytics/{user}` | 15 minutes | 24 hours | Explicit **Refresh analytics** only; account logout/session failure clears the complete QueryClient |
| Recent persisted notifications | `profile-data/recent-activity/{user}` | 1 minute | 10 minutes | Normal staleness; independent of GitHub analytics |

TanStack Query deduplicates in-flight requests with the same key. Normal Profile
remounts reuse fresh data and do not refetch GitHub analytics. Local Dashboard
metrics still refetch after a relevant mutation invalidates their prefix.
Unrelated UI actions do not invalidate GitHub history. Existing logout, refresh
failure and OAuth callback flows call `clearServerState()`, preventing account A
data from appearing for account B.

The explicit refresh button calls `/profile/analytics?refresh=true`, disables
itself while pending, and replaces only the GitHub analytics query on success.
The existing visual layout is preserved. A small status notice appears only when
the backend serves a stale saved snapshot.

### Backend and persistent snapshot

`profile_analytics_snapshots` stores the last validated complete response:

- account binding: `github_account_id` with `ON DELETE CASCADE`;
- request binding: `period_days` and `source`;
- validated response: JSONB created only from `ProfileAnalyticsResponse`;
- provenance: `fetched_at`, `expires_at`, `source`, `is_partial` and a safe
  `error_status` code;
- uniqueness: `(github_account_id, period_days, source)`;
- indexes: account and expiry;
- no OAuth token, request headers, raw provider bodies or credentials.

The coherent snapshot TTL is **one hour**. This is a deliberate compromise:
identity, stars, languages and contributions change slowly, while repository
activity benefits from an hourly bound. These sections share the same verified
owned-repository sample, so refreshing and persisting them atomically avoids a
mixed snapshot whose charts describe different repository scopes. Redis remains
the fastest layer for **15 minutes**. A provider failure retains the last good
payload, marks the safe error code, applies a five-minute retry backoff, and
returns `cache.state = stale`. An explicit refresh bypasses normal freshness.

The backend resolves the current GitHub account before reading any cache and
uses the account UUID in both cache layers. A per-account async lock deduplicates
concurrent provider refreshes in one application process; the database unique
constraint makes retries idempotent across processes. Successful refreshes use
PostgreSQL `ON CONFLICT DO UPDATE`. Failed refreshes never replace the trusted
payload.

### Provider calls before and after

Before this change, every Profile remount made three backend requests. GitHub
analytics hit Redis for at most five minutes; after expiry/restart it could issue
one identity request, up to ten repository pages, one GraphQL contribution query,
up to twenty language requests, up to three event pages and up to forty bounded
commit pages.

After this change:

- a Profile revisit while the frontend query is fresh makes **zero backend and
  zero GitHub requests** for GitHub analytics;
- after frontend eviction, a fresh Redis or PostgreSQL snapshot makes **one
  backend request and zero GitHub requests**;
- only an expired snapshot or an explicit refresh performs the bounded provider
  refresh;
- concurrent callers in one process share that refresh.

## Exact table inventory

Every application table uses a UUID `id` primary key. Ownership is explicit below;
where ownership is indirect, API/service queries traverse the stated chain.

| Table / model | Purpose and feature | Important foreign keys / ownership | Indexes and uniqueness | Lifecycle and current use |
| --- | --- | --- | --- | --- |
| `users` / `User` | DevPilot identity | Root owner | Unique indexed email and username | Durable; actively used by auth/profile |
| `github_accounts` / `GitHubAccount` | One connected GitHub identity and OAuth credential | `user_id → users` cascade; one per user | unique `user_id`; unique indexed `github_id` | Durable until disconnect/user deletion; actively used by all GitHub reads |
| `user_sessions` / `UserSession` | Refresh-session lifecycle | `user_id → users` cascade | indexed user; unique indexed refresh token | Durable until logout/expiry cleanup; actively used by auth |
| `repositories` / `Repository` | Synchronized GitHub repository metadata | `github_account_id → github_accounts` cascade | indexed account; unique indexed GitHub ID | Durable synchronized mirror; actively used by repositories/issues/workflows |
| `project_configurations` / `ProjectConfiguration` | Selected branch and AI/publication preferences | `repository_id → repositories` cascade | unique indexed repository | One current row per repository; actively used by settings and execution gates |
| `issues` / `Issue` | Synchronized GitHub issue metadata | `repository_id → repositories` cascade | indexed repository; unique indexed GitHub ID | Durable synchronized mirror; actively used |
| `issue_analyses` / `IssueAnalysis` | Versioned structured issue analysis and failures | `issue_id → issues` cascade | indexed issue | Append-only analysis history; actively used |
| `engineering_plans` / `EngineeringPlan` | Versioned plans, task graph, approval and review details | `issue_id → issues`, `analysis_id → issue_analyses`, both cascade | indexed issue and analysis | Append-only plan versions; actively used by approval/workflow binding |
| `workflow_runs` / `WorkflowRun` | Saved workflow state, task snapshots, proposals, impact/testing/review/documentation context and errors | repository, issue and plan FKs, all cascade; ownership through repository/account/user | indexes on all three FKs | Durable run snapshot; actively used by Sections 06–08 |
| `workflow_events` / `WorkflowEvent` | Activity History and immutable stage/task attempts | `run_id → workflow_runs` cascade | indexed run; unique `(run_id, sequence)` | Append-only per run; actively used, including failed/retried history |
| `notifications` / `Notification` | Saved user notifications and read state | `user_id → users` cascade | user and created time indexes; unique `(user_id, event_key)` | Durable/idempotent; actively used by Notifications and Profile Recent Activity |
| `workflow_review_decisions` / `WorkflowReviewDecision` | Human review bound to proposal digest | workflow cascade; reviewer user restrict | indexed/unique workflow | One current decision per workflow; actively used by publication safety |
| `workflow_documentation_drafts` / `WorkflowDocumentationDraft` | Editable PR documentation bound to run/repository/issue/plan/digest | four cascading FKs | indexed/unique workflow | One versioned current draft per workflow; actively used |
| `workflow_publications` / `WorkflowPublication` | Publication approval, exact binding, attempts and remote PR reconciliation | workflow cascade; requester/approver users restrict | indexed/unique workflow | One publication lifecycle per workflow; actively used |
| `profile_analytics_snapshots` / `ProfileAnalyticsSnapshot` | Last validated external GitHub Profile analytics | `github_account_id → github_accounts` cascade | indexed account/expiry; unique account + period + source | New; overwritten only by a validated refresh, stale data retained through provider failure |

`alembic_version` is Alembic's framework table and is not counted as an
application table.

### Schema and migration consistency

The SQLAlchemy metadata contains the same 15 application tables represented by
the migration head after this change. The guarded test database upgraded through
the full Alembic chain to `c0d1e2f3a4b5` and exercised the new row. The configured
development database is intentionally still at `b9c0d1e2f3a4` with the prior 14
tables; applying migrations there was outside this task's non-destructive audit.
Historical database diagrams name aspirational tables such as AI sessions,
memory and reports that do not exist in the active schema; they were not counted
or created.

## Section-by-section persistence mapping

Legend: **A** direct PostgreSQL row, **B** derived from persisted rows, **C**
cached external data, **D** deliberately ephemeral, **E** missing required
persistence.

| Section | Classification and actual persistence | Finding/action |
| --- | --- | --- |
| Authentication/accounts | **A** users, GitHub account, sessions. Profile identity is user/account data plus provider fields. OAuth transient state remains Redis by design (**D**). | No persistence table added. Snapshot never contains credentials. Existing at-rest credential design remains a separate security concern. |
| Repositories/issues | **A** repository metadata/configuration/issues; comments are provider reads (**D**). Ownership is repository → account → user. | No missing durable product record found. Repository totals on Dashboard are **B**. |
| Analysis/plans | **A** versioned analyses, plans, approvals, task graph and review details. | No gap found. Regeneration remains append-only. |
| Section 06 workflow/coding | **A** run JSONB stores pinned context, task dependencies/statuses, original/proposed content, validation evidence and unified patches; events store history. Counts/diffs are **B**. | No duplicate code-change table needed. Existing row locks, plan binding and event uniqueness cover durable retry state. |
| Section 07 post-change/publication | Impact, Testing, Review and generated Documentation results are **A** in `workflow_runs.context`; human review/draft/publication have dedicated **A** tables; activity is `workflow_events`. | No required result disappeared after reload/restart in the inspected contract. Separate publication approval remains durable. |
| Reports | **B** from workflows, tasks and post-change context. | No report table created; current reports are deterministic projections, not authored report documents. |
| Notifications | **A** notifications/read timestamps, with idempotent event key. | No gap found. |
| Profile GitHub analytics | Previously Redis-only **C**, therefore lost across backend restart. Now PostgreSQL snapshot **A+C**, Redis **C**, frontend query cache **C**. | Confirmed gap fixed with one coherent table. |
| Settings | **A** GitHub account plus repository configuration flags. UI-only filters are **D**. | No gap found. |

No additional genuine persistence gap was confirmed, so no tables were added for
derived charts, task cards, status cards, report summaries, filters or temporary
loading state.

## Verification

| Check | Result |
| --- | --- |
| Profile analytics deterministic service tests | PASS — 17 tests; cache reuse, fresh/expired snapshots, explicit refresh, concurrency, stale fallback, account isolation, commit aggregation and safe provider errors |
| Snapshot repository integration test | PASS — guarded `*_test` PostgreSQL database; migration chain applied; upsert uniqueness, persistence, expiry/error state and credential exclusion verified |
| Application API tests | PASS — 5 tests, including authenticated ownership requirements |
| Focused workflow/publication persistence regressions | PASS — 7 tests; saved diffs, failed/successful retries, post-change results, duplicate-event avoidance, concurrent start reuse, approval expiry and uncertain publication state |
| SQLAlchemy metadata inventory | PASS — 15 application tables at code head |
| Alembic heads | PASS — one head, `c0d1e2f3a4b5` |
| Development database inspection | PASS, read-only — 14 application tables plus `alembic_version`, revision `b9c0d1e2f3a4`; no migration applied |
| Frontend production build | PASS |
| Frontend lint | PASS |
| Frontend Profile cache/presentation tests | PASS — 30 tests, including repeat navigation/in-flight deduplication, account keys and targeted invalidation |
| Python compilation | PASS |
| Live GitHub/Gemini/GitHub writes | Not run, as required |

The integration fixture creates or upgrades only a database whose name ends in
`_test` and uses an isolated Redis database. It does not drop/truncate the
development database. The migration creates a new empty table and does not alter
or rewrite existing rows, so a pre-migration backup is not required for existing
table data; normal deployment backup policy still applies.

## Final matrix

| Section | Existing tables | Data persisted | Missing data | Action taken | Verification |
| --- | --- | --- | --- | --- | --- |
| Auth | users, accounts, sessions | Identity, account binding, sessions | None in persistence scope | Audit only | Model/schema inspection |
| Repositories/issues | repositories, configuration, issues | Metadata, settings, issue mirror | Provider comments intentionally ephemeral | Audit only | Service/repository trace |
| Analysis/plans | analyses, plans | Versions, failures, approvals, tasks | None found | Audit only | Model/service trace |
| Workflow/coding | runs, events | Task graph, proposals, diffs, statuses, evidence | None found | Audit only | Existing tests/reports plus source trace |
| Post-change/publication | runs, events, review, drafts, publications | Agent results, human decisions, publication/reconciliation | None found | Audit only | Existing Section 07 regressions plus source trace |
| Reports/notifications/settings | notifications plus derived/configuration records | Notifications/read state and configuration; reports derived | No report snapshot required | Audit only | Query/service trace |
| Profile analytics | new profile snapshot plus existing account | Validated provider snapshot, freshness/provenance/error status | Live provider completeness remains bounded | Added durable cache and frontend query caching | 17 unit + 1 PostgreSQL integration + 2 frontend cache tests |

## Remaining risks and limits

- The in-process refresh lock does not coordinate provider work across multiple
  backend workers. The unique upsert prevents duplicate rows, but two workers can
  still make the same GitHub reads at an expiry boundary. A distributed lock can
  be added if DevPilot is deployed with multiple workers and observed request
  volume justifies it.
- GitHub activity remains a bounded observation, as documented in
  `PROFILE_COMMIT_ACTIVITY_FIX.md`; persistence does not make partial provider
  coverage complete.
- The development database requires a separately approved normal deployment of
  migration `c0d1e2f3a4b5` before the running application can use snapshots.
- No live GitHub request was used to validate current token scopes or rate-limit
  budget. Deterministic provider fixtures were used throughout.

# Day 12 — Defect Backlog

Only confirmed or strongly evidenced findings are included. Unverified controls, unavailable providers, and unsupported features are not converted into defects.

## Prioritized backlog

### D12-A-001 — Configured repository branch is not the workflow/publication base

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 final B+C acceptance). The 10-test deterministic backend set and 165-test frontend suite/build/lint pass. Capability checks still find no PostgreSQL/Redis/backend/frontend listener, and prior async/loopback blockers remain; persisted migration/API acceptance is blocked. See `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- **Severity:** P1
- **Confidence:** HIGH-CONFIDENCE source finding
- **Screens/components:** Repository Settings, Engineering Plan, Workflow Start, Publication
- **Affected source:**
  - `frontend/src/features/repositories/pages/RepositoryDetailsPage.tsx`
  - `backend/app/services/project_configuration_service.py`
  - `backend/app/services/engineering_plan_service.py`
  - `backend/app/services/issue_analysis_service.py`
  - `backend/app/services/workflow_service.py`
  - `backend/app/services/publication_service.py`
- **Expected:** after a user validates and saves a configured branch, analysis, plan, workflow source revision, trusted originals, and publication base all bind to that branch.
- **Evidence:** the repository settings UI states that the configured branch is the base used by AI analysis and approved workflows. The configuration is persisted, but workflow source pinning and publication use `repository.default_branch`; no workflow/publication read of `ProjectConfiguration.configured_branch` was found.
- **Reproduction:** use a fixture repository whose GitHub default is `main`; save `develop` as configured branch; start an approved plan and inspect its pinned SHA/context/publication target. Source indicates `main` will be used.
- **Contract impact:** core workflow can analyze and publish against a different source branch than the configured/approved user intent. Approval gates remain, but their source identity can be wrong.
- **Smallest safe fix:** resolve one authoritative effective source branch from the owned, validated project configuration; persist it with plan/run snapshots; use that snapshot everywhere downstream, including publication. Do not silently rewrite historical runs.
- **Required regression:** default `main`, configured `develop`; assert analysis/plan/run SHA and publication base use `develop`; historical run remains unchanged if configuration later changes; missing/deleted configured branch blocks safely.
- **Implemented in:** Batch B; see `DAY_12_BATCH_B_WORKFLOW_SAFETY_AUDIT.md`.

### D12-A-003 — Publication human-input state can persist across run selection

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 final B+C acceptance). Exact-run remount/query contracts continue to pass in the 165-test suite. No reachable local application or DOM harness is available, so dirty Run A → Run B dialog/focus/late-response acceptance remains blocked. See `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- **Severity:** P1
- **Confidence:** HIGH-CONFIDENCE source finding
- **Screen/component:** `PublicationPanel`
- **Affected source:** `frontend/src/features/workflow/components/PublicationPanel.tsx`, workflow run-selection parent
- **Expected:** switching `runId` resets all local review/publication input and closes any confirmation dialog; the screen must reflect only the selected run's lifecycle.
- **Evidence:** decision, rationale, commit message, acknowledgement, typed confirmation, and dialog-open state initialize once. The synchronization effect updates only documentation draft fields and is not keyed to `runId`.
- **Reproduction:** open publication for run A, type `PUBLISH`, acknowledge unexecuted tests, edit commit message or open confirmation; select run B while retaining the publication view. React can reuse the component instance and preserve run A input.
- **Contract impact:** stale human intent is shown in another run. Backend approval/digest validation reduces unintended-write risk, but the UI violates exact-run confirmation and can submit an inappropriate message/decision to run B.
- **Smallest safe fix:** key the publication panel by `runId` or comprehensively reset all local state and dialog/focus state whenever run identity changes. Prefer controlled values where practical.
- **Required regression:** switch A→B with every field dirty and dialog open; assert B shows only B lifecycle, unchecked acknowledgement, blank confirmation, closed dialog, and B-scoped mutations.
- **Implemented in:** Batch B; see `DAY_12_BATCH_B_WORKFLOW_SAFETY_AUDIT.md`.

### D12-A-002 — Opening Repository Access triggers a synchronization mutation

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 final B+C acceptance). GET-only mount and guarded explicit sync contracts continue to pass. No reachable local application is available, so Strict Mode/network-panel GET/POST counts remain blocked. See `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE source finding
- **Screen/component:** `RepositoryAccessPage`
- **Affected source:**
  - `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`
  - `frontend/src/features/onboarding/api/githubApi.ts`
- **Expected:** route entry performs a read of persisted repositories. Refresh/Sync is explicit, guarded, and user initiated.
- **Evidence:** mount effect calls `loadRepositories()`, which calls `getAllRepositories()`. That function first awaits `syncRepositories()` (POST) and only then reads stored repositories. React development Strict Mode can replay mount effects.
- **Reproduction:** navigate to `/onboarding/repository-access` and inspect requests; a sync POST occurs without clicking Refresh.
- **Contract impact:** hidden external GitHub read/database write; possible duplicate sync attempts and unnecessary rate usage.
- **Smallest safe fix:** make `getAllRepositories()` read-only; expose explicit sync separately; if first-use synchronization is a product requirement, make it a clearly labelled, idempotent action with an in-flight guard rather than a mount side effect.
- **Required regression:** route entry performs GET only; one Refresh click performs one POST despite rerender/double click; error retains saved list and offers retry.
- **Implemented in:** Batch B; see `DAY_12_BATCH_B_WORKFLOW_SAFETY_AUDIT.md`.

### D12-A-004 — Reports filters do not restore from browser history

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 final B+C acceptance). URL-authoritative parsing/transitions and malformed-value checks pass within the 165-test suite. A real Back/Forward/reload/detail-return browser session remains blocked because no local application is reachable. See `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE source finding; browser reproduction pending
- **Screen/component:** `ReportsPage`
- **Affected source:** `frontend/src/features/application/pages/ReportsPage.tsx`
- **Expected:** report query parameters are the restorable/deep-linkable state; Back/Forward updates controls and results to the URL state.
- **Evidence:** local filter/search/sort/page state initializes from `useSearchParams()` once. A separate effect always writes local state back using `replace`, with no effect that consumes later URL changes.
- **Reproduction:** apply filter A, navigate to another report URL/filter or use history, then Back. Source indicates stale local state can overwrite the restored URL.
- **Contract impact:** misleading deep link/history, wrong visible result set for the address bar.
- **Smallest safe fix:** make URL parameters the canonical applied state or add guarded two-way synchronization that consumes `urlParams` changes without loops. Preserve draft-vs-applied filter behavior.
- **Required regression:** direct deep link, apply, clear, Back, Forward, reload, invalid page/date, and detail→reports return all restore identical controls and request parameters.
- **Implemented in:** Batch C; browser acceptance remains pending.

### D12-A-005 — Onboarding exit copy promises behavior that does not occur

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 final B+C acceptance). Leave policy/session-progress preservation passes in the 165-test suite. Real browser Back/Escape/focus, explicit logout request, and session-expiry acceptance remain blocked by the unavailable local application. See `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- **Severity:** P2
- **Confidence:** CONFIRMED source/UI mismatch
- **Screen/component:** onboarding cancel/back guards
- **Affected source:**
  - `frontend/src/features/onboarding/hooks/useBrowserBackGuard.ts`
  - `ConfigurationPage.tsx`, `RepositoryAccessPage.tsx`, `PermissionsPage.tsx`, `ProjectConfigurationPage.tsx`
- **Expected:** a dialog promising sign-out must call the normal logout flow; a dialog promising lost progress must clear only the stated recoverable onboarding state, or the copy must accurately say navigation preserves progress.
- **Evidence:** shared dialog copy says the user will be signed out, while `confirmLeave()` only navigates to `/login`. Repository Access says progress will be lost but navigates to `/`; an authenticated `HomeRoute` redirects to dashboard and the persisted onboarding store is not cleared.
- **Reproduction:** authenticate, enter onboarding, cancel and confirm; inspect auth/store state and subsequent route.
- **Contract impact:** user is misled about session and persisted input; sensitive shared-device expectation may be wrong.
- **Smallest safe fix:** decide the supported product behavior. If “sign out,” invoke the existing logout/cache-clear flow and then navigate. If “leave setup,” preserve auth/progress and rewrite every dialog consistently.
- **Required regression:** confirm/cancel via click, Escape, browser Back; assert auth state, cache state, onboarding store, route, and focus restoration match copy.
- **Implemented in:** Batch C; browser acceptance remains pending.

### D12-A-007 — Repository picker exposes incomplete listbox keyboard semantics

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 Batch D). The incomplete custom listbox was replaced by a labelled native radio group, focused behavior tests and the complete frontend suite pass, and build/lint pass. Rendered keyboard, touch and screen-reader acceptance remains blocked by the unavailable browser environment. See `DAY_12_BATCH_D_ACCESSIBILITY_RESPONSIVE_AUDIT.md`.
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE accessibility finding
- **Screen/component:** Repository Access repository picker
- **Affected source:** `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`
- **Expected:** an ARIA `listbox` supports composite widget keyboard behavior (Arrow keys, Home/End, focused/active option) or uses native radio/list semantics that match its behavior.
- **Evidence:** container has `role="listbox"` and buttons have `role="option"`, but no option key handler, roving tabindex, or active-descendant management exists.
- **Reproduction:** focus a repository option and use Arrow Down/Home/End; selection/focus behavior is not implemented.
- **Contract impact:** keyboard/screen-reader users receive a listbox promise without listbox operation.
- **Smallest safe fix:** either implement a single-select listbox pattern completely or remove the composite roles and expose a labelled native radio-style group/buttons with normal Tab behavior.
- **Required regression:** Arrow Up/Down, Home/End, Enter/Space, selected announcement, focus retention after filtering, and mobile touch.
- **Planned batch:** D

### D12-A-008 — Reports sort and Notifications tab semantics are incomplete

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 Batch D). Reports now places dynamic `aria-sort` on the active column header and exposes guarded, labelled controls for all four existing sort keys; Notifications now has one focusable tabpanel labelled by the selected tab. Focused behavior tests and the complete frontend suite pass, but rendered accessibility-tree and screen-reader acceptance remains blocked. See `DAY_12_BATCH_D_ACCESSIBILITY_RESPONSIVE_AUDIT.md`.
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE accessibility finding
- **Screens/components:** `ReportsPage`, `NotificationsPage`
- **Affected source:**
  - `frontend/src/features/application/pages/ReportsPage.tsx`
  - `frontend/src/features/application/pages/NotificationsPage.tsx`
- **Expected:** active table sort is announced through `aria-sort`; a tab's `aria-controls` target is a labelled `tabpanel` associated with the active tab.
- **Evidence:** report headers show icons but no `aria-sort`. Notification tabs reference `notification-feed-panel`; that section has no `role="tabpanel"` or active-tab `aria-labelledby`.
- **Reproduction:** inspect accessibility tree with a report sort active and switch notification categories with a screen reader.
- **Contract impact:** important state/relationship is visual only or ambiguous.
- **Smallest safe fix:** put `aria-sort` on the correct `<th>` and update with direction; make feed a tabpanel and derive its label from the selected tab without breaking filter semantics.
- **Required regression:** DOM accessibility assertions for all sort directions; tab Arrow/Home/End plus selected tab/panel relationship.
- **Planned batch:** D

### D12-A-006 — Repository search does not match full repository identity

- **Status:** IMPLEMENTED — VERIFICATION PENDING (2026-10-26 final B+C acceptance). Two compiled PostgreSQL-query tests pass for name/owner/full identity, literal wildcard escaping, account scope and stable ordering. Real PostgreSQL/API fixture execution remains blocked because no disposable database/async runtime is available. See `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- **Severity:** P3
- **Confidence:** HIGH-CONFIDENCE source finding
- **Screens/components:** header repository search and Repository list
- **Affected source:** `backend/app/repositories/repository_repository.py` and existing repository search callers
- **Expected:** repository search implied by `owner/name` presentation should match name and full name/owner consistently.
- **Evidence:** repository repository builds `Repository.name.ilike(...)` only; `full_name`, owner, description, and language are not part of text search.
- **Reproduction:** store `Acme/mobile` and search `Acme`; the `name` column `mobile` does not match.
- **Contract impact:** valid repository can appear missing; no data/safety impact.
- **Smallest safe fix:** extend the existing bounded query to name/full_name/owner (and only add description/language if the UI promises them). Preserve ownership filter and escaped/bound parameters.
- **Required regression:** name, owner, full-name, case-insensitive, no-match, pagination, and cross-account isolation.
- **Implemented in:** Batch C; PostgreSQL/API integration remains pending.

## Intentional limitations (not defects)

| Item | Reason |
| --- | --- |
| OpenAI provider selection | Explicitly labelled Coming Soon; no supported backend contract |
| Theme switching | Displayed as unavailable; no fabricated persistence |
| Global notification preferences | No supported general settings API |
| Testing Agent `not_run` without a controlled runner | Safety requirement; generated commands must not execute on the host |
| No live Gemini/GitHub/publication result in this audit | Explicit Batch A restriction and external authorization boundary |

## External verification required

- OAuth round trip, GitHub permissions/rate limits, repository/issue synchronization freshness
- Gemini model availability, billing/quota, and provider-specific failure recovery
- Controlled isolated-runner execution, if configured
- GitHub publication and uncertain-outcome reconciliation
- Authenticated browser viewports, focus, Back/Forward, deep links, and responsive overflow

## Test-environment issue (not an application defect)

`backend/.venv` still lacks pytest. The machine's existing Python 3.13 pytest installation can run deterministic synchronous backend units, but this managed Windows environment blocks while Python creates asyncio's internal socket pair before async test bodies execute. Batch B therefore ran focused event-loop-free units without network/database access; the full async/API/database suite remains blocked until the approved backend test environment is restored. Do not treat source inspection or the focused units as database integration proof.

# Day 12 Batch C — Navigation, Forms, Contract Correctness Audit

## Result

The three Batch C corrections are implemented on `codex/day-12-functional-audit`. Focused and complete frontend tests, deterministic backend query-contract tests, build, lint, Python compilation, the Alembic head check, and diff validation pass. The verdict remains **IMPLEMENTED — VERIFICATION PENDING** for D12-A-004, D12-A-005, and D12-A-006 because this managed environment still cannot run a real React browser interaction session or the PostgreSQL-backed async repository/API tests.

No live GitHub or AI request, publication, database mutation, migration execution, commit, push, merge, tag, or deployment was performed. Batch D was not started.

## 1. Branch and starting state

| Item | Value |
| --- | --- |
| Branch | `codex/day-12-functional-audit` |
| Starting HEAD | `a73f199 correct workflow branch binding and publication safety` |
| Starting working tree | Clean |
| Branch operations | None |

The previously committed Day 12 Batch A/B/B.1 work and source-identity migration were preserved.

## 2. Sources examined

- Project rules, Day 1 README/feature matrix/sprint plan, architecture overview, final requirements, theme, visual, UI-state, and quality/safety rules.
- Day 10/11 UI, accessibility, motion, Reports, onboarding, and workflow audits.
- Day 12 Batch A interaction inventory/audit, defect backlog, Batch B safety audit, and Batch B.1 final verification.
- Reports list/detail components and API contracts; React Router query/return-target handling.
- Onboarding routes, browser-back guard, confirmation dialog, Zustand onboarding/auth/profile state, account-scoped query cache, and existing explicit sign-out utility.
- GitHub repository API/service/repository/model/test path and current ownership/pagination filters.

## 3. D12-A-004 — Reports URL and history

### Root cause

Applied filters, search, sorting, and page were copied from `useSearchParams()` into component state only during the initial render. A later effect serialized that local state back into the URL with `replace: true`. Browser Back/Forward or a direct in-app URL transition could therefore be overwritten by stale local state, and intentional filter transitions did not create useful history entries.

### Correction and state model

- URL query parameters are now the sole authority for applied `status`, `repository`, `from`, `to`, `q`, `sort`, `direction`, and `page` state.
- The report request is derived directly from a validated URL snapshot.
- Only the draft filter controls and draft search text remain local. They resynchronize when Back/Forward changes the corresponding applied URL values.
- Apply, Search, Clear, sort, and pagination create intentional router query transitions; the old render-effect URL writer was removed, eliminating its write loop.
- Applying filters/search or changing sort resets page to 1. Pagination changes only page. Draft edits alone do not fetch.
- Report-detail links carry the canonical originating Reports URL, so Back to Reports restores the exact supported view.
- Unsupported status/sort/direction values, invalid UUIDs, impossible dates, overlong search values, and invalid pages fall back safely before reaching the API. A reversed valid date range is cleared.
- Search input is capped at the backend's existing 120-character limit.
- Existing stale-data/error presentation is unchanged; an obsolete response cannot update after its URL request effect is cleaned up.

Focused tests exercise direct filtered links, deterministic serialization, filter A→B state transitions/page reset, reparsing the prior URL as Back behavior, and malformed parameters. Actual browser history traversal remains pending.

## 4. D12-A-005 — truthful onboarding exit

### Root cause

The shared browser-back guard said confirmation would sign the user out but only navigated to `/login`. The Repository Access footer had a separate dialog claiming progress would be lost, but it navigated to `/`; authenticated routing then returned the user to Dashboard while persisted onboarding state remained. The first configuration screen's Back action also navigated directly to `/login`, which did not match authenticated route behavior.

### Product decision and correction

The smallest behavior consistent with current state ownership is **Leave setup**, not sign out:

- Confirming leaves onboarding for `/dashboard` with replacement navigation.
- Authentication, account-scoped server cache, selected repository, permissions, and saved/incomplete onboarding state remain untouched.
- Every onboarding browser-back confirmation uses one truthful message: the session and saved setup progress are preserved.
- Configuration and Repository Access footer exits now open the same confirmation instead of navigating directly or using contradictory local dialogs.
- Cancel, overlay dismissal, and Escape retain the existing accessible `ConfirmDialog` behavior and restore focus.
- Internal Back buttons on later steps continue to navigate to the preceding setup step.
- Explicit sign-out remains the existing separate account action. It still calls `signOut()`, best-effort revokes the refresh session, clears onboarding/profile/query state, and clears credentials. No logout request is made by Leave setup.

The focused test executes the shared leave policy with a navigation spy and verifies auth/setup snapshots remain unchanged. Mouse, Escape, focus restoration, real browser Back/Forward, and session-expired routing remain pending browser acceptance.

## 5. D12-A-006 — repository identity search

### Root cause

`RepositoryRepository.list_by_github_account()` applied one `ILIKE` predicate to `Repository.name` only. Persisted `owner` and `full_name` existed but were omitted, and `%`/`_` in user input acted as SQL wildcard characters rather than literal search text.

### SQL and ownership behavior

- Search now OR-matches `name`, `full_name`, and `owner` with case-insensitive `ILIKE` predicates.
- Backslash, `%`, and `_` are escaped and each predicate declares `ESCAPE '\\'`, so user search is literal substring text.
- SQLAlchemy continues to bind all values as parameters.
- `Repository.github_account_id == github_account_id` remains an independent mandatory AND filter in both count and row queries; no other account or private content is searched.
- Existing visibility/language filters, offset/limit pagination, and endpoint contract are preserved.
- Ordering is now stable across same-name repositories using lowercased name followed by repository ID.

Two event-loop-free query-contract tests compile the actual PostgreSQL SQLAlchemy statements and verify all three fields, literal wildcard parameters, account scoping, stable ordering, pagination, and empty results. PostgreSQL fixture tests were expanded for owner/full-name/case and literal wildcard behavior, but could not execute in this managed environment.

## 6. Verification results

| Check | Result | Evidence level |
| --- | --- | --- |
| Focused Batch C frontend tests | **PASS — 4 passed** | Executed pure behavioral contracts plus source integration assertions |
| Complete frontend Node suite | **PASS — 165 passed, 0 failed/skipped** | Executed frontend regression suite |
| Frontend production build | **PASS — 2,083 modules** | TypeScript + Vite production build; existing large-chunk warning remains |
| ESLint | **PASS** | Full frontend lint |
| Focused repository/source-identity backend tests | **PASS — 10 passed** | 2 compiled repository-query tests + 8 prior deterministic source-identity tests; 5 warnings because plugin autoload remained disabled |
| PostgreSQL repository integration tests | **BLOCKED — not run** | No disposable PostgreSQL service; existing async socket-pair blocker remains |
| Relevant backend API/ownership tests | **BLOCKED — not run** | Same async/database environment boundary |
| Python compilation | **PASS** | `backend/app` compileall |
| Alembic head | **PASS — one head, `d1e2f3a4b5c6`** | Head/source check only, not migration execution |
| Migration upgrade/downgrade/re-upgrade | **BLOCKED — not run** | Only known configured target is non-test `devpilot_db`; it was not touched |
| Browser/component acceptance | **BLOCKED — not run** | In-chat browser cannot reach host loopback; no laptop-control fallback or fabricated screenshots |
| `git diff --check` | **PASS** | Working changes |

Commands executed included `node --test`, the focused Batch C Node file, `npm.cmd run build`, `npm.cmd run lint`, focused event-loop-free pytest with plugin autoload disabled, Python compileall, Alembic heads, and `git diff --check`.

## 7. Batch B carryover

- **D12-A-001:** the 8 deterministic configured-`develop`/pinned-SHA/publication tests pass again as part of the 10-test backend run. Disposable database migration, persisted API ownership, deleted/stale-ref integration, and historical-row execution remain pending.
- **D12-A-003:** the complete frontend suite continues to pass exact-run publication remount/query isolation checks. Dirty Run A → Run B dialog/focus/late-response browser interaction remains blocked.
- **D12-A-002:** the complete frontend suite continues to pass GET-only mount and explicit duplicate-guarded sync contracts. Real Strict Mode/network-panel request counts remain blocked.
- **Migration:** Alembic still has one source-consistent head. Upgrade/downgrade/re-upgrade was not attempted against `devpilot_db` and is not claimed as passing.

Known environment failures were not repeatedly retried. Safe remaining instructions are in `DAY_12_BATCH_C_VERIFICATION_CHECKLIST.md` and the Batch B.1 report.

## 8. Responsive and accessibility observations

No page structure or CSS breakpoint was changed. Reports continues to use its existing desktop/tablet/mobile table/card overflow rules, and onboarding continues to use the shared responsive dialog. Existing keyboard trapping, Escape cancel, cancel-first focus, focus restoration, visible focus styling, and reduced-motion rules remain intact.

Source and build verification found no new animation-triggered request path. Rendered checks at 1440, 1024, 768, and 390 px remain pending because browser loopback access is unavailable; no screenshots were fabricated.

## 9. Files modified

### Reports

- `frontend/src/features/application/pages/ReportsPage.tsx`
- `frontend/src/features/application/utils/reportsUrlState.ts`
- `frontend/src/features/application/day12BatchC.test.mjs`

### Onboarding

- `frontend/src/features/onboarding/hooks/useBrowserBackGuard.ts`
- `frontend/src/features/onboarding/utils/onboardingExitPolicy.ts`
- `frontend/src/features/onboarding/pages/ConfigurationPage.tsx`
- `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`
- `frontend/src/features/onboarding/pages/PermissionsPage.tsx`
- `frontend/src/features/onboarding/pages/ProjectConfigurationPage.tsx`

### Repository search

- `backend/app/repositories/repository_repository.py`
- `backend/app/tests/ai/test_repository_search_contract.py`
- `backend/app/tests/repositories/test_repository_repository.py`

### Documentation

- `docs/sprint/day-12/DAY_12_BATCH_C_NAVIGATION_CONTRACT_AUDIT.md`
- `docs/sprint/day-12/DAY_12_BATCH_C_VERIFICATION_CHECKLIST.md`
- `docs/sprint/day-12/DAY_12_DEFECT_BACKLOG.md`

No dependency, API route, schema, or migration was added.

## 10. Remaining risks and verdicts

| Defect | Verdict | Remaining evidence |
| --- | --- | --- |
| D12-A-004 | **IMPLEMENTED — VERIFICATION PENDING** | Real React Router Back/Forward, reload, detail-return, and responsive browser interaction |
| D12-A-005 | **IMPLEMENTED — VERIFICATION PENDING** | Real browser/hardware Back, Escape/focus, session-expired, and explicit logout request observation |
| D12-A-006 | **IMPLEMENTED — VERIFICATION PENDING** | PostgreSQL fixture/API tests for real `ILIKE ESCAPE`, pagination, and cross-account isolation |
| D12-A-001 | **IMPLEMENTED — VERIFICATION PENDING** | Disposable migration and persisted API/ownership path |
| D12-A-003 | **IMPLEMENTED — VERIFICATION PENDING** | Run A → B component/browser interaction |
| D12-A-002 | **IMPLEMENTED — VERIFICATION PENDING** | Browser Strict Mode/network request observation |

Batch D was not started.

# DevPilot Day 12 — Batch D Accessibility and Responsive Audit

Audit date: 26 October 2026 (Asia/Calcutta).

## 1. Branch and starting state

- Required branch confirmed: `codex/day-12-functional-audit`.
- Starting HEAD: `8347de9 improve reports navigation, onboarding exit, and repository search`.
- Starting `git status --short`: clean.
- No branch creation/switch, reset, stash, clean, commit, push, merge, tag, deployment, live AI request, GitHub write, or database access occurred.
- Completed Batch A–C code and documentation were preserved.

## 2. Context reviewed

The implementation was checked against:

- `AGENTS.md`, Day 1 README, feature matrix, and sprint plan.
- DevPilot Final Requirements, Theme UI Rules, Visual Design Requirements, UI Behavior and States, Quality and Safety Rules, and architecture notes.
- Day 10 accessibility/visual acceptance reports and the Day 11 final UI/motion audit.
- `DAY_12_DEFECT_BACKLOG.md`, `DAY_12_INTERACTION_INVENTORY.md`, `DAY_12_BATCH_C_NAVIGATION_CONTRACT_AUDIT.md`, and `DAY_12_BATCH_BC_FINAL_ACCEPTANCE.md`.
- The actual Repository Access, Reports, Notifications, shared keyboard utility, URL-state utility, component styles, API contracts, and existing regression tests.

Application source and executed tests remained the source of truth. No API, route, metric, backend behavior, dependency, or page was added.

## 3. D12-A-007 — Repository picker

### Root cause

`RepositoryAccessPage` exposed a container as `role="listbox"` and each ordinary button as `role="option"`, but it had no active-option model, roving focus, `aria-activedescendant`, or listbox Arrow/Home/End handling. Pointer selection worked, but the accessibility tree promised a composite interaction that did not exist.

### Selected pattern and rationale

The picker now uses a labelled native single-select radio group:

- a real `fieldset` and screen-reader-only `legend` name the group;
- each repository is a native `input type="radio"` associated with its full visible label;
- the established selected-repository store remains authoritative through `checked` and the existing selection handler;
- only the browser-native radio group is in the option tab sequence, avoiding a large custom button tab sequence;
- browser-native Arrow-key movement and Space activation provide the expected single-select behavior;
- a concise hidden instruction explains Tab and Arrow-key operation;
- the fieldset and search control expose a disabled/busy state during initial loading;
- pointer and touch selection remain label-driven;
- a visible `focus-within` outline follows the focused radio even though the native input is visually hidden;
- filtering, Sync GitHub, loading, empty, failure, retry, selection persistence, and Continue behavior are otherwise unchanged.

Native radio semantics intentionally use selection-following-focus. No API request is attached to radio focus or Arrow-key movement; only local selected-repository state changes. Sync remains an explicit, duplicate-guarded action.

## 4. D12-A-008 — Reports sorting

### Root cause

The table rendered visual Arrow icons inside sort buttons but did not put `aria-sort` on the owning column headers. The existing URL contract supported `started`, `updated`, `status`, and `issue`; the table exposed only three controls and did not show the saved update timestamp. Repeated sort input was also accepted while a report request was pending.

### Correction

- The actual active `<th>` now receives `aria-sort="ascending"` or `aria-sort="descending"`; inactive sortable headers omit the attribute.
- All four existing backend/URL sort keys have a matching visible header and value. `updated` uses the already returned `updated_at`; no new sort capability or API contract was introduced.
- Sort buttons are explicit `type="button"` controls with action-oriented accessible labels that announce the next direction.
- Native button Enter/Space activation is retained; there is no extra key handler that could issue a duplicate click.
- Sort controls are disabled while a report request is pending, and `changeSort` also fails closed while loading.
- `nextReportsSort`, `reportsAriaSort`, and `reportsSortActionLabel` centralize and deterministically test the applied URL sort behavior.
- Each sort action still writes the existing URL-authoritative state and resets the page once, preserving browser history, Back/Forward behavior, pagination, refresh, and canonical report return links.
- Existing desktop table and narrow card-style `data-label` rendering now show the same Updated value and applied sort state.

## 5. D12-A-008 — Notifications tabs

### Root cause

Notifications already had a named `tablist`, stable tab IDs, exactly one selected/tabbable tab, and roving Arrow/Home/End logic. Every tab referenced `notification-feed-panel`, but that target was a plain section labelled by its internal heading, not a `tabpanel` associated with the active tab.

### Correction

- The existing feed is now one dynamic `role="tabpanel"`.
- Its `aria-labelledby` always references the stable ID of the selected tab.
- Every tab's existing `aria-controls` points to that panel.
- `tabIndex={0}` provides a predictable Tab destination into the panel before its internal actions.
- ArrowLeft/ArrowRight and Home/End continue to select and focus the target tab through the shared roving-key utility.
- Enter/Space and pointer/touch activation remain native buttons.
- Asynchronous notification loading and mutations do not replace the tab controls, so selected tab and focus state remain stable.
- Existing category filters, unread actions, pagination, loading, stale-data, empty, retry, and error behavior are unchanged.

## 6. Responsive and state review

Source, CSS, type/build, and regression review covered Repository Access, Reports, and Notifications at the established desktop/tablet/mobile breakpoints:

- the radio-group conversion resets native fieldset margin, padding, border, and minimum width, preventing new overflow;
- long repository names keep the existing ellipsis/min-width behavior;
- repository labels retain the existing 51 px minimum row height and mobile metadata wrapping;
- Reports remains inside its existing independently scrollable table wrapper and narrow-screen card presentation;
- Notifications retains its horizontally scrollable tabs, visible focus treatment, and responsive feed/filter layout;
- reduced-motion rules and loading/empty/error/retry/disabled states remain intact.

No responsive defect was reproduced by source/build verification, so no decorative or unrelated layout change was made. Real checks at 1440, 1024, 768, and 390 px, mobile touch, browser accessibility-tree inspection, screen-reader announcement, and actual focus behavior are **BLOCKED** because the managed in-chat browser cannot reach the host loopback application. The previously confirmed unavailable loopback experiment was not repeated.

## 7. Regression evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Focused Batch D test | **PASS — 3/3** | Native repository group contract; all four report sort keys/directions/ARIA helpers; notification tab relationships and Arrow/Home/End behavior |
| Complete frontend Node suite | **PASS — 168/168** | No Batch A–C or broader frontend regression |
| Frontend production build | **PASS — 2,083 modules** | TypeScript and Vite completed; existing >500 kB chunk advisory remains |
| ESLint | **PASS** | No reported lint violations |
| `git diff --check` | **PASS** | Line-ending notice only |
| Backend tests | **Not required** | No backend source or contract changed |
| Rendered browser/DOM acceptance | **BLOCKED** | No reachable authenticated application or DOM harness; not represented as passing |

The focused tests exercise deterministic keyboard/sort logic and assert the production semantic relationships. They are meaningful regression protection, but source/component-contract tests do not replace real browser, assistive-technology, or touch acceptance.

No keyboard focus movement invokes Sync GitHub, report fetching, notification mutation, or any other write. Report sort buttons are natively activated once and are disabled during the pending request.

## 8. Modified files

### Production frontend

- `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`
- `frontend/src/features/onboarding/styles/repository-access.css`
- `frontend/src/features/application/pages/ReportsPage.tsx`
- `frontend/src/features/application/pages/NotificationsPage.tsx`
- `frontend/src/features/application/utils/reportsUrlState.ts`

### Tests and documentation

- `frontend/src/features/application/day12BatchD.test.mjs`
- `docs/sprint/day-12/DAY_12_DEFECT_BACKLOG.md`
- `docs/sprint/day-12/DAY_12_BATCH_D_ACCESSIBILITY_RESPONSIVE_AUDIT.md`
- `docs/sprint/day-12/DAY_12_BATCH_D_VERIFICATION_CHECKLIST.md`

No dependency, backend file, API, route, schema, migration, or database was changed.

## 9. Defect verdicts

| Defect | Verdict | Remaining acceptance evidence |
| --- | --- | --- |
| D12-A-007 | **IMPLEMENTED — VERIFICATION PENDING** | Real Chrome/Firefox native radio keyboard behavior, focus after filtering, touch selection, screen-reader name/selection announcement, and target viewport checks |
| D12-A-008 | **IMPLEMENTED — VERIFICATION PENDING** | Rendered accessibility-tree confirmation of `aria-sort` and tabpanel relationships, keyboard-only sort/tab walkthrough, screen-reader announcement, and target viewport checks |

D12-A-001 through D12-A-006 remain **IMPLEMENTED — VERIFICATION PENDING** exactly as required. Batch E was not started.

## 10. New issues

No new in-scope product defect was reproduced. The existing production bundle-size advisory remains outside Batch D scope.

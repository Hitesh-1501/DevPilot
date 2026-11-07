# Final UI Regression Hotfix Audit

## Verdict

**PASS for reproduced source and automated frontend regressions; PARTIAL for
rendered browser acceptance.**

The hotfix was completed on `codex/final-stabilization-release` without changing
authentication rules, API contracts, account isolation, workflow approvals,
publication behavior, or Knowledge Base policy controls. The in-chat browser
could not reach the host Vite server, so viewport screenshots and live protected
route transitions remain blocked rather than being represented as passed.

## Confirmed root causes and corrections

### 1. Dashboard cold-load corruption

`DashboardPage` renders the shared `PremiumMetricCard`, but the component's base
layout and SVG rules were stored in the lazy `application.css` chunk used by
Reports, Settings, Profile, and Notifications. A direct `/dashboard` load therefore
rendered card copy and an unbounded SVG path before that unrelated chunk had ever
loaded. Visiting an application page loaded the missing rules and made the same
Dashboard appear correct on return.

The shared card contract now lives in the eagerly loaded `product-ui.css`. The
duplicate lazy-route definition was removed from `application.css`. The metric
SVG is bounded, uses a transparent background and a non-filled path from the
first Dashboard render.

### 2. Repeated connection screen during protected navigation

Every protected route previously instantiated its own `ProtectedShell`, which
remounted `ProtectedRoute`, `ProtectedConnectivityGate`, and `AppLayout` on every
route change. Each gate mount correctly revalidated `/auth/me`, but ownership at
the leaf-route level incorrectly converted ordinary navigation into repeated
global connection validation.

All protected application routes now share one nested `ProtectedAppShell` and
`Outlet`. Session/connectivity validation remains at protected application entry,
and real offline/recovery events retain the existing secure revalidation path.
Lazy destination chunks use a page-level fallback inside the stable sidebar and
header instead of replacing the whole application shell.

### 3. Knowledge Base empty-state actions

Knowledge Base reused `section05-button`, a class owned by the lazy AI Analysis /
Engineering Plan stylesheet. On a direct `/knowledge` visit those controls had no
route-local styling, producing weak alignment and inconsistent hit areas.

Knowledge Base now owns `knowledge-action` and its primary variant, including
consistent dimensions, alignment, focus, hover, disabled, responsive, and
reduced-motion states. Empty, error, timeout, retry, Reports, and Analyze Issue
actions keep their existing behavior and data semantics.

### 4. Cross-route consistency review

The confirmed failures were both lazy-chunk ownership defects. Shared metric
styles were moved to the shared layer, while Knowledge Base-specific action
styles were moved into its own route stylesheet. No unrelated route CSS was
reordered or broadly reverted. Reports, repository search, workflow, settings,
profile, and notification behavior remains unchanged.

## Files changed by this hotfix

- `frontend/src/app/App.tsx`
- `frontend/src/app/routeLoading.test.mjs`
- `frontend/src/app/uiRegressionHotfix.test.mjs`
- `frontend/src/styles/product-ui.css`
- `frontend/src/features/application/styles/application.css`
- `frontend/src/features/knowledge/pages/KnowledgeBasePage.tsx`
- `frontend/src/features/knowledge/styles/knowledge.css`
- this audit and acceptance matrix
- `FINAL_STABILIZATION_PLAN.md`

Existing Batch D1–E2 changes in the dirty worktree were preserved.

## Verification

| Check | Result |
|---|---|
| Focused route/CSS/connectivity/Knowledge tests | **PASS** — 15 passed, 0 failed |
| Full frontend Node suite | **PASS** — 201 passed, 0 failed, 0 skipped |
| TypeScript/Vite production build | **PASS** — completed in 10.62 seconds |
| ESLint | **PASS** — 0 reported errors |
| In-chat browser opening `http://127.0.0.1:5173/dashboard` | **BLOCKED** — `ERR_CONNECTION_TIMED_OUT` |
| Backend compatibility suite | **NOT RUN** — no backend contract changed and the checked-in backend environment remains incomplete |

The focused tests prove stable protected route ownership, an in-shell lazy
fallback, eagerly available metric styling, and Knowledge Base-owned action
styles. They are not a substitute for rendered browser acceptance.

## Browser evidence and remaining limitations

Vite started successfully on the host, but the in-chat browser could not reach
the loopback server. Therefore:

- no before/after screenshot was fabricated;
- 1440, 1024, 768, and 390 px rendered acceptance remains **BLOCKED**;
- hard refresh, cache-disabled load, and repeated authenticated navigation need
  one final check in a browser that can reach the host;
- offline and session recovery retain their automated contract coverage but were
  not re-demonstrated in a live authenticated browser during this pass.

No Gemini call, GitHub write, database mutation, commit, push, merge, deployment,
or release occurred.

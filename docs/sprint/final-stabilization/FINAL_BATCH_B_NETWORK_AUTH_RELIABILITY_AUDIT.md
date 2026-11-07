# Final Stabilization — Batch B Network, Authentication & Reliability Audit

Date: 2026-11-06

Branch: `codex/final-stabilization-release`

Starting revision: `f01f747` (`improve repository search, UI consistency and reporting accuracy`)

## Scope and safety

This pass changed only shared frontend network/session behavior and the manual
Knowledge Base/repository read recovery paths. It made no database or dependency
changes and performed no live GitHub writes, AI-provider calls, commits, pushes,
merges, deployments, or development/production database mutations.

## Confirmed defects

1. Protected routes had no application-level connectivity boundary. Offline
   startup still mounted interactive pages, and a disconnect had no consistent
   full-page state.
2. `AppLayout` called `ensureProfile`, which swallowed the reason for profile
   loading failure. The shell could not distinguish offline, backend unreachable,
   or an invalid session.
3. Reconnection was not ordered behind session revalidation. TanStack Query's
   default reconnect behavior could refresh active reads before `/auth/me` had
   re-established the current account identity.
4. The default mutation network mode could pause an offline mutation for later
   execution. That is unsafe for workflow/publication operations with uncertain
   outcomes, even though mutation retries were already disabled.
5. The OAuth callback treated every `/auth/me` failure after successful exchange
   as permission to continue into onboarding. A backend outage or timeout could
   therefore misroute a returning user.
6. The login action did not stop an OAuth redirect while the browser explicitly
   reported offline.
7. Intentional Axios cancellation was classified as a generic network failure.
8. Repository list loading lacked abort/request-identity protection. A recovery
   refresh could race an earlier list request.
9. Manual Knowledge Base and repository reads were outside TanStack Query and had
   no secure recovery notification after session revalidation.
10. The protected gate relied on `navigator.onLine` and the browser's
    `online`/`offline` events. On Windows, a connected network adapter can keep
    that value `true` after external internet routing is lost, leaving the
    protected application interactive indefinitely.

## Corrections implemented

### Protected connectivity gate

- Added a protected-route connectivity gate with explicit `checking`, `online`,
  `offline`, `reconnecting`, `backend-unavailable`, and `access-denied` phases.
- Offline startup does not mount the protected application.
- A disconnect after load preserves the mounted application but marks it `inert`
  beneath a full-page state, preventing interactive network actions while
  retaining local component state.
- Browser `online` does not immediately expose the app. It first calls the saved
  authenticated `/auth/me` path, verifies the same session version still owns
  the response, refreshes active read queries, then announces recovery.
- Late validation from a logged-out or replaced session cannot update the current
  profile.
- Temporary connectivity loss never clears credentials or logs out the user.
- A terminal 401/403 does not masquerade as a backend outage. The access-denied
  view offers an explicit sign-in action that clears account-scoped profile,
  onboarding, query, and authentication state before returning to login.
- The state card is keyboard-focusable, uses alert/status semantics, and provides
  restrained responsive/reduced-motion styling.
- Added two bounded, independent internet reachability probes. The fallback is
  contacted only if the primary fails; a single blocked endpoint cannot create
  a false offline result. Probe URLs may be replaced through
  `VITE_CONNECTIVITY_PROBE_URLS` for controlled deployments.
- Added a ten-second protected-session heartbeat plus focus and visibility
  checks. This detects internet loss even when `navigator.onLine` never changes.
- Probe failure blocks the application as offline. Successful internet probes
  followed by `/auth/me` failure remain a distinct backend/session state.
- The offline card now includes a DevPilot-themed network illustration while
  retaining the accessible Retry action and reduced-motion behavior.

### Safe request and mutation behavior

- Kept bounded automatic query retry: at most one retry for safe transient reads.
- Disabled TanStack's automatic reconnect refetch so it cannot race central
  session validation. The gate performs the one ordered active-read refresh.
- Kept `retry: false` for all mutations and set mutation `networkMode: "always"`.
  An offline/failed mutation now settles explicitly instead of remaining paused
  for silent replay after reconnection.
- Existing workflow idempotency keys, execution leases, cancellation handling,
  publication approval, explicit `PUBLISH`, and reconciliation APIs were not
  changed.
- Added a distinct non-retryable `aborted` error classification for intentional
  Axios cancellation.

### Authentication and account isolation

- The existing authenticated client still performs one shared access-token
  refresh for concurrent 401 responses.
- Only terminal refresh failures (400/401/403 or missing refresh token) clear
  account state and redirect. Network/timeout/provider loss does not log out.
- Logout still clears profile, onboarding state, credentials, and TanStack
  account-scoped cache.
- A normal OAuth identity handoff now clears the previous auth session version
  before installing new tokens. This invalidates late responses from the prior
  account while preserving the separate private-authorization callback flow.
- The OAuth callback no longer falls back to onboarding on timeout/network/server
  failure. If token exchange completed and profile validation failed, Retry
  revalidates the established session without replaying the one-time exchange.
  An uncertain exchange failure instead requires a fresh sign-in.
- Session-expiry notice and clean login redirect behavior remain intact.
- Login now detects offline/online events, explains the offline state, and blocks
  duplicate or offline OAuth redirects.

### Recovery of manual reads

- After successful session revalidation, DevPilot emits one internal recovery
  event for safe GET lifecycles only.
- Knowledge Base reloads repository access and the current bounded knowledge
  search. Existing request IDs and AbortControllers prevent stale overwrite.
- Repository suggestions re-run the current two-character query.
- Repository list reads now abort superseded loads and ignore late responses;
  they refresh once after secure recovery.
- No GitHub sync, AI analysis, workflow execution, report generation, or
  publication mutation is triggered by reconnection.

### Upstream failure distinctions

The existing backend and frontend contracts were retained and verified:

- offline is derived from browser connectivity;
- no HTTP response while online is backend/network unreachable;
- 408/504 and Axios timeout codes are timeout;
- 401 initiates one safe session refresh, then expires the session if terminal;
- 403 is permission denied and non-retryable, with the protected shell showing
  the dedicated access-required recovery state;
- 429 preserves the saved provider message and is retryable only for safe reads;
- GitHub 502/503 errors retain sanitized GitHub-specific codes/messages;
- HTTP 402 preserves AI billing detail and is never automatically retried;
- generic 5xx errors retain a safe backend-provided message where available.

## Files changed

- `frontend/src/api/errorMessage.ts`
- `frontend/src/api/errorMessage.test.mjs`
- `frontend/src/app/queryClient.ts`
- `frontend/src/features/auth/components/ProtectedConnectivityGate.tsx`
- `frontend/src/features/auth/finalBatchB.test.mjs`
- `frontend/src/features/auth/pages/GitHubCallbackPage.tsx`
- `frontend/src/features/auth/pages/LoginPage.tsx`
- `frontend/src/features/auth/styles/connectivity.css`
- `frontend/src/features/auth/utils/connectivityProbe.ts`
- `frontend/src/features/auth/utils/connectivityState.ts`
- `frontend/src/features/knowledge/pages/KnowledgeBasePage.tsx`
- `frontend/src/features/onboarding/day11BatchA.test.mjs`
- `frontend/src/features/repositories/components/RepositorySearchBox.tsx`
- `frontend/src/features/repositories/pages/RepositoriesPage.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/routes/ProtectedRoute.tsx`
- Batch B documentation in `docs/sprint/final-stabilization/`

No backend source, database migration, package, or lock file changed.

## Verification evidence

| Check | Result | Evidence |
|---|---:|---|
| Full frontend Node suite | PASS | 197 passed, 0 failed |
| Focused offline/auth/knowledge/repository/publication frontend suite | PASS | 24 passed, 0 failed |
| Auth service, GitHub exception and AI provider diagnostics | PASS | 11 passed |
| Authentication and OAuth exchange API | PASS | 10 passed against guarded deterministic fixtures |
| Publication permission, interruption and reconciliation API | PASS | 3 passed against guarded `_test` PostgreSQL and mocked GitHub |
| Frontend production build | PASS | 2,094 modules; pre-existing large-chunk warning only |
| ESLint | PASS | 0 errors |
| Python compilation | PASS | `backend/app` and `ai` |
| In-chat protected-app offline fixture | PASS | actual rendered full-page offline state, inert protected UI, Retry action, and session-validated recovery |

The Windows sandbox blocked async socket-pair initialization for the first
backend attempt. The exact deterministic tests were rerun outside that socket
sandbox with the approved pytest command and passed. Persisted tests remained
guarded to the repository's dedicated `_test` database and mocked providers.

## Browser verification status

The in-chat browser reached the real Vite application and rendered the actual
`ProtectedRoute`/`ProtectedConnectivityGate` around `/dashboard`. A deterministic
local authenticated fixture was used only for browser acceptance and was removed
afterward. With `navigator.onLine` not used as the failure trigger and both
reachability endpoints unavailable, the browser visibly showed the full-page
"No internet connection" state on startup. The same failure introduced while
the dashboard was mounted replaced it with the blocking overlay. Restoring
reachability kept the gate closed until `/auth/me` succeeded, then restored the
dashboard. Authentication remained installed throughout, and no mutation ran.

This is genuine rendered-browser evidence for the repaired offline gate. The
physical Windows Wi-Fi adapter was not disabled by automation, and the wider
Batch B browser matrix (real timeout, account switch, provider limit, and
ambiguous publication scenarios) remains pending.

## Remaining limitations

- Reachability endpoints can be blocked by enterprise networks. Two endpoints,
  fallback-only execution, and an environment override reduce this risk; the
  approved deployment should set endpoints appropriate to its network policy.
- Existing Vite bundle-size warnings are unrelated to Batch B.
- Live GitHub rate-limit/provider behavior was not invoked; deterministic backend
  exception mappings and frontend classifications were tested instead.

## Batch B verdict

**PARTIAL ACCEPTANCE** — the live offline-gate repair is browser-verified and all
automated checks pass. The broader Batch B browser matrix listed above remains
outside this repair pass.

# Final Stabilization — Batch B Acceptance Matrix

| Requirement | Status | Evidence / remaining action |
|---|---:|---|
| Continue on stabilization branch | PASS | `codex/final-stabilization-release` |
| Offline protected-app startup | PASS | gate prevents protected app mount until connection/session check |
| Disconnect during use | PASS | browser event produces full-page inert overlay without logout |
| Reconnect session revalidation | PASS | `/auth/me`, session-version guard, then active-read refresh |
| Backend unreachable distinction | PASS | online no-response maps to backend-unavailable state |
| Timeout distinction | PASS | Axios/408/504 timeout classification and safe Retry |
| GitHub/Gemini upstream distinction | PASS | sanitized backend codes/messages preserved by shared classifier |
| Temporary network loss does not log out | PASS | only terminal refresh failures redirect/clear auth |
| Session expiry notice | PASS | one-time notice test and terminal refresh contract |
| Protected 401/403 recovery | PASS | dedicated access-denied state and explicit account-safe sign-in action |
| Logout/account switch cache clearing | PASS | profile/onboarding/query/auth state cleared; session version invalidates late reads |
| OAuth callback network failure | PASS | no onboarding fallback; profile Retry never replays one-time exchange; uncertain exchange restarts sign-in |
| Offline login action | PASS | button disabled and duplicate/offline guard |
| Abort classification | PASS | cancelled requests are non-retryable, not network failures |
| Safe bounded read retry | PASS | one retry only for network/timeout/rate-limit/server reads |
| No automatic mutation retry | PASS | `retry: false` |
| No paused mutation replay | PASS | mutation `networkMode: "always"` |
| No reconnect refetch race | PASS | automatic refetch disabled; gate performs ordered refresh |
| Knowledge Base after reconnect | PASS | recovery event uses existing abort/request-ID lifecycle |
| Repository search after reconnect | PASS | suggestions re-evaluate current query |
| Repository list stale response protection | PASS | AbortController plus request identity |
| Publication ambiguous outcome safety | PASS | 3 persisted API safety tests; reconciliation unchanged |
| HTTP 402 billing preservation | PASS | frontend regression retained in 196-test suite |
| HTTP 403 and 429 behavior | PASS | 403 uses access-denied recovery; 429 preserves bounded safe-read behavior |
| Full frontend tests | PASS | 196 passed |
| Focused backend tests | PASS | 24 passed |
| Production build | PASS | completed successfully |
| ESLint | PASS | completed successfully |
| Python compilation | PASS | completed successfully |
| Authenticated browser acceptance | BLOCKED | in-chat browser could not reach host Vite server |

Overall verdict: **PARTIAL ACCEPTANCE**. No automated or persisted safety test is
failing; real browser network-transition evidence remains unavailable.

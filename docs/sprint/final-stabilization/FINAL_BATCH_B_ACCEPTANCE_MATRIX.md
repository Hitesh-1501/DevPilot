# Final Stabilization — Batch B Acceptance Matrix

| Requirement | Status | Evidence / remaining action |
|---|---:|---|
| Continue on stabilization branch | PASS | `codex/final-stabilization-release` |
| Offline protected-app startup | PASS | rendered browser gate blocks protected app when both independent reachability probes fail |
| Disconnect during use | PASS | rendered browser heartbeat produces full-page inert overlay without logout even without an offline event |
| Reconnect session revalidation | PASS | rendered browser restores only after reachability and `/auth/me`, then refreshes active reads |
| False-positive connectivity probe | PASS | fallback success keeps connection online when only the primary probe is blocked |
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
| Full frontend tests | PASS | 197 passed |
| Focused backend tests | PASS | 24 passed |
| Production build | PASS | completed successfully |
| ESLint | PASS | completed successfully |
| Python compilation | PASS | completed successfully |
| Offline gate browser acceptance | PASS | actual Vite `/dashboard` rendered offline startup, mid-session blocking and recovery with a deterministic auth fixture |
| Wider authenticated browser matrix | BLOCKED | physical Wi-Fi toggle, real provider limits, account switching and ambiguous publication remain pending |

Overall verdict: **PARTIAL ACCEPTANCE**. The reported offline-gate regression is
fixed and browser-verified; unrelated wider Batch B browser scenarios remain.

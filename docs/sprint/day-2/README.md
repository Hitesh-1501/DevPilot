# Day 2 — Authentication, onboarding, and GitHub reliability

Implemented on `codex/day-2-auth-reliability` from the approved Day 1 commit
`f007fde`. The unmerged `feature/coding` branch was not modified.

## Delivered

- OAuth state is bound to the initiating browser with a short-lived HttpOnly,
  SameSite cookie. Redis validates and consumes the state in one Lua operation;
  a binding mismatch does not consume the valid state.
- OAuth token handoff creation and consumption are atomic Redis operations. Only
  one concurrent consumer can receive a handoff, and tokens remain out of URLs.
- OAuth callback failures redirect to the existing frontend callback with stable,
  non-sensitive error codes. GitHub and Redis failures do not expose provider
  response bodies.
- Configuration save now repeats authoritative validation. It checks repository
  ownership, resolves the configured branch with GitHub's exact branch endpoint,
  and requires push permission only when draft pull requests are enabled.
- Frontend API requests have 15-second timeouts. A transient refresh failure no
  longer signs the user out, and a session version prevents a late refresh from
  restoring credentials after logout.
- Logout, invalid-session handling, and account changes clear onboarding,
  profile, and TanStack Query data to prevent account cache crossover.
- Tests derive a guarded `*_test` PostgreSQL database and a separate Redis
  database. The Redis test database is cleared only at suite boundaries. Live
  GitHub tests require `RUN_LIVE_GITHUB_TESTS=1` and otherwise use a non-secret
  placeholder token.
- The TypeScript ESLint dependency/configuration, malformed shared package file,
  and tracked virtual-environment config were repaired. The local environment
  file remains present and ignored.

## Verification

- Focused auth/configuration suite: **16 passed**.
- Complete backend suite after live-test isolation: **308 passed, 9 skipped**.
  The skips are the explicitly marked live GitHub tests. Existing warnings from
  Starlette and older AsyncMock fixtures remain.
- `npm.cmd run build`: **passed**. The sandbox denied Vite's file `realpath`, so
  the same build was rerun outside the filesystem sandbox and succeeded.
- `npm.cmd run lint`: **passed with zero warnings** after the final hook fix.
- `git diff --check`: run as a final gate before reporting.

## Remaining limits

- A live OAuth browser round-trip was not run because no interactive GitHub
  credential flow was authorized for this task. Backend callback, Redis, and
  frontend compilation paths are covered independently.
- The repository still has no frontend unit-test runner. Refresh/logout race and
  cache-clearing behavior is type-checked and structurally guarded, but a browser
  concurrency test remains a useful follow-up.
- OAuth access and refresh tokens remain in the existing persisted Zustand
  local-storage design. Moving credentials to server-managed HttpOnly sessions
  would be a separate contract and migration.
- The complete backend suite still reports pre-existing dependency and AsyncMock
  warnings. They do not fail the suite but should be cleaned up before release.

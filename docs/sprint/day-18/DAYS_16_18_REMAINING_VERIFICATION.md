# Days 16–18 Remaining Verification

Date: 2026-11-05

## Required for full acceptance

### 1. Authenticated browser and accessibility acceptance

The in-chat browser returned `ERR_CONNECTION_TIMED_OUT` for the local Vite server. In a browser
that can reach the local frontend/backend fixture environment:

1. Sign in with a disposable DevPilot test account.
2. Open `/knowledge` with public repository knowledge fixtures.
3. Verify initial, loading, results/detail, no-match, timeout, offline, forbidden and retry states.
4. Verify report/issue citations and long content.
5. Open an issue analysis, find candidates, select 1–3, apply them, then explicitly Analyze.
6. Switch issues/repositories during lookup and verify no late response leaks.
7. Confirm selection alone creates no analysis, plan or workflow.
8. Check keyboard order, checkbox announcement, focus visibility and reduced motion.
9. Capture 1440, 1024, 768 and 390px evidence with no page-level horizontal overflow.

### 2. Private knowledge policy decision

Private ingestion/search/reuse remains disabled. Full private acceptance requires explicit approval
of retention opt-in, duration, disconnect/revocation behavior and deletion rules. Until then,
`PRIVATE_KNOWLEDGE_POLICY_REQUIRED` is the intended result and must not be bypassed.

### 3. Optional live integration evidence

No live Gemini or GitHub call was made. A future bounded test may validate provider behavior, but
it is not a substitute for deterministic ownership, provenance and policy checks.

## Current status

- Implementation: complete for approved public-knowledge scope.
- Deterministic/persisted acceptance: passed.
- Browser acceptance: blocked.
- Private policy acceptance: pending explicit user decision.
- Overall: PARTIAL.


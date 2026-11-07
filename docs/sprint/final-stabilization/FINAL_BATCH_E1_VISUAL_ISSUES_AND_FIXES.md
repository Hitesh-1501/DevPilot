# Final Stabilization Batch E1 Visual Issues and Fixes

## Confirmed findings

### E1-ENV-001 — In-chat browser cannot reach host Vite

- **Classification:** environment blocker, not a confirmed DevPilot defect.
- **Evidence:** both `127.0.0.1:5173` and the host LAN address on port `5174`
  returned `ERR_CONNECTION_TIMED_OUT` in the in-chat browser while Vite reported
  that it was listening.
- **Impact:** actual layout, focus, overflow and visual hierarchy could not be
  accepted at the four required viewport sizes.
- **Action:** no application workaround was added. The browser/network boundary
  must be resolved or the local acceptance procedure must be executed in a
  browser that can reach the host.

### E1-ENV-002 — checked-in backend virtual environment cannot run pytest

- **Classification:** verification blocker.
- **Evidence:** the safe read-only AI command failed before collection with
  `No module named pytest.__main__`.
- **Impact:** E1 did not add a new backend compatibility result.
- **Action:** retain the existing D1–D3 backend evidence; rebuild an isolated
  test virtual environment before running new backend checks. No environment or
  dependency mutation was made in this pass.

## Product defects

No product visual or interaction defect was reproduced during E1. The full
frontend suite passed, including contracts for:

- responsive shell, sidebar, cards, tables, workflow workspace and mobile issue
  presentation;
- search suggestion keyboard focus and stale-response cancellation;
- Knowledge Base loading, empty, error, timeout and retry states;
- report list/detail empty, historical and persisted-evidence states;
- workflow stage truthfulness, activity wrapping, diff identity and publication
  approval controls;
- visible focus, announcements, focus traps and reduced motion.

Accordingly, no component or CSS file was modified. A successful build alone was
not used to justify a design change, and no screenshot-based claim was made.

## Existing behavior preserved

- Plan approval and publication approval remain separate.
- Exact source, task, proposal and run identities remain unchanged.
- No page visit triggers AI, GitHub synchronization, workflow execution, report
  generation or publication.
- Private Knowledge Base ingestion/reuse remains disabled pending policy
  approval.
- Account, session and protected-route behavior was not altered.

## Deferred visual checks

The following require the authenticated rendered-browser pass:

1. typography, spacing and card hierarchy at each required viewport;
2. sidebar drawer and sticky-header focus visibility;
3. long path and unified-diff horizontal scrolling;
4. dark native/custom select rendering in the actual target browser;
5. offline/reconnecting/session-expired full-page states;
6. publication dialog focus restoration with mocked responses;
7. screenshot comparison for Knowledge Base, Reports and workflow states.

Batch E1 must remain **PARTIAL** until these checks are executed.


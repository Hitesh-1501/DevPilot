# Day 15 Batch C Acceptance Matrix

Date: 2026-11-05

| Requirement | Evidence | Verdict |
|---|---|---|
| One authoritative transition contract | Shared `transition_stage` used by graph and workflow service | PASS |
| Invalid and terminal transitions rejected | Deterministic transition tests | PASS |
| Restart/replay safety | Idempotent terminal transitions plus Batch B.2 request/attempt ownership | PASS |
| Retry after blocked/failed | Blocked/failed → running → completed contract tested | PASS |
| Current blocked/cancelled outcomes persisted | Coordinator, coding rejection/failure and cancellation paths use explicit states | PASS |
| Failure/retry history preserved | Events remain append-only; current stage reflects latest outcome | PASS |
| Immutable plan decision evidence | Unique plan decision with actor/time/rationale/digest/source | PASS |
| Foreign/stale approval rejected | Owned API boundary, current-plan lock and decision actor/digest checks | PASS |
| Historical plan compatibility | Missing decision row is recorded as legacy; no fabricated backfill | PASS |
| Publication review/approval events | Sanitized keyed activity events persisted | PASS |
| Expiry/reconciliation/PR events | State-specific idempotent events persisted | PASS |
| Publication event deduplication | Same review replay produces one keyed event | PASS |
| Publication records remain authoritative | Existing normalized models and approval digest unchanged | PASS |
| Mixed-task/local branch compatibility (D15-A-010/B.1) | Existing workflow and publication regressions passed | PASS |
| Public/private GitHub safeguards | Mocked public/private publication matrix passed | PASS |
| Frontend build/lint | Production build and ESLint passed | PASS |
| Live provider/remote writes | Prohibited | NOT RUN |

Defect disposition:

- D15-A-005: **RESOLVED** for deterministic/persisted scope.
- D15-A-008: **RESOLVED** for new decisions with explicit legacy compatibility.
- D15-A-009: **RESOLVED** for current stage outcomes and append-only history.
- D15-A-011: **RESOLVED** for publication review through verified PR activity.
- D15-A-010: **COMPATIBILITY VERIFIED**; not reimplemented.

Batch verdict: **PASS**.


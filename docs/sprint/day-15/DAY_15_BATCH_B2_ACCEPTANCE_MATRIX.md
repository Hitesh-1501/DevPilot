# Day 15 Batch B.2 Acceptance Matrix

Date: 2026-11-04

| Requirement | Evidence | Verdict |
|---|---|---|
| Coding completion is not overall completion | API returns `coding_complete`, `completed_at=null`, and a coding timestamp | PASS |
| Downstream pending/failure/success are distinct | `coding_complete` → `validation_failed` or `awaiting_publication`; retry keeps failed event history | PASS |
| Approval pending differs from PR published | publication milestone remains pending/approved until saved `pr_created`; only then overall `completed` | PASS |
| Success/duration use full terminal evidence | Reports exclude coding/pending publication from terminal denominator and omit early legacy coding duration | PASS |
| Legacy records remain readable | read-time lifecycle mapper derives coding/downstream/publication state without data rewrite | PASS |
| Attempt claim is durable before external work | claim + running state are committed before GitHub/provider/runner work | PASS |
| No long workflow row lock during external work | row lock is released after claim commit and reacquired for compare-and-save | PASS |
| Duplicate/multi-worker execution is bounded | active-key unique constraint, 409 busy result, request UUID replay | PASS |
| Cancellation owns over late results | deterministic blocked-provider test: cancellation persisted; late result returned 409; no proposal saved | PASS |
| Expired lease recovery | expired attempt remains history; replacement completes; statuses are `expired`, `completed` | PASS |
| Process interruption recovery | persisted running attempt becomes recoverable after bounded lease expiry | PASS (deterministic lease fixture) |
| Immutable source/task/proposal binding | attempt digest binds run/task/source/task snapshot or proposal set; existing source/proposal validation remains | PASS |
| Public/private publication regressions | mocked public/private publication group green | PASS |
| Separate human approval / `PUBLISH` | existing review, digest approval, confirmation and permission gates unchanged | PASS |
| Live provider/GitHub execution | prohibited by batch | NOT RUN |
| Authenticated responsive browser acceptance | no authenticated browser fixture required for this backend-centric batch | PENDING |

## Defect disposition

- **D15-A-003: RESOLVED** for deterministic/persisted and frontend contract scope.
- **D15-A-004: RESOLVED** for request-driven persisted lease execution; no queue
  framework was introduced.
- **D15-A-013: RESOLVED** for complete-terminal success and duration metrics.

Batch verdict: **PASS**. No P1 finding from Batch A remains open.


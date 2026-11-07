# Final Stabilization Batch D2 - Data Integrity Matrix

| Data boundary | Persistence/integrity control | Verification | Verdict |
| --- | --- | --- | --- |
| GitHub account ownership | Repository FK to account; account FK to user; API ownership guard | Cross-account repository/API tests | PASS |
| Repository identity | Unique `(github_account_id, github_id)` | Same GitHub ID across accounts and sync tests | PASS |
| Nullable GitHub metadata | Omitted/update sentinel; explicit GitHub null clears column | New create-then-clear persisted regression | PASS - FIXED |
| Repository availability | Complete authoritative sync marks only unseen account rows unavailable | Complete/partial reconciliation tests | PASS |
| Issue ownership | Issue FK to repository plus account-scoped API lookup | Foreign-user API tests | PASS |
| Issue analysis | FK to issue; append-only validated outcome; source and authorization provenance | Analysis API/repository regressions | PASS |
| Engineering plan | FKs to issue/analysis; versioned plan; source identity | Planning and regeneration regressions | PASS |
| Plan decision | Unique plan decision; actor RESTRICT FK; exact digest/source binding | Approval/stale/foreign tests | PASS |
| Workflow run | FKs to repository/issue/plan; immutable task/source snapshot | Start/read/refresh/history tests | PASS |
| Duplicate workflow start | Plan-row lock plus open-run/request lookup | Concurrent-start regression | PASS |
| Active execution | Unique active attempt and unique request ID | Concurrent claim/request replay tests | PASS |
| Lease recovery | Expired attempt archived; task/stage made retryable | Expired-lease recovery test | PASS |
| Cancellation/late result | Attempt owner and run status compare-and-save | Cancellation-versus-provider test | PASS |
| Event history | Unique run sequence and event key | Retry/publication event idempotency tests | PASS |
| Proposal evidence | Trusted original, source/task binding and validated patch digest | Coding/workflow regressions | PASS |
| Post-change evidence | Persisted impact/test/review/documentation with failure history | Post-change retry tests | PASS |
| Publication record | One publication per run; proposal/approval digest and evidence binding | Concurrent/expiry/stale tests | PASS |
| Remote partial progress | Verified commit/branch evidence retained separately from PR | PR-only retry/reconciliation tests | PASS |
| Report artifact | Unique workflow/evidence and workflow/version constraints | Idempotent/versioned report tests | PASS |
| Knowledge record | Unique repository/report; ownership and evidence digest | Duplicate/stale/foreign tests | PASS |
| Legacy migrations | Nullable additions/defaults plus downgrade/re-upgrade preservation | Three migration round-trip tests | PASS |
| Current schema head | One Alembic head | `e8f9a0b1c2d3 (head)` | PASS |

## Transaction boundary assessment

- Workflow execution claims and running state commit before external AI/GitHub/
  runner work. Results reacquire ownership and compare before save.
- Publication commits `publishing` before remote mutation, records verified commit
  before PR creation, and preserves uncertain outcomes for reconciliation.
- Repository synchronization commits only after its bounded page operation; on a
  GitHub failure it retains prior rows and persists only a safe failure category.
- Analysis and plan generation currently keep their request transaction until
  provider completion. A process crash rolls it back rather than committing a
  contradictory partial record. Durable resume for these pre-workflow calls was
  not introduced because no corrupt state was reproduced and doing so would be
  an architecture expansion beyond D2.

## Overall data verdict

**PASS after D2-001.** The corrected repository row now mirrors explicit GitHub
null metadata; all other executed integrity and migration contracts passed.

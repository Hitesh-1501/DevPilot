# Day 14 Private Publication Security Matrix

Date: 2026-10-31

| Scenario | Required control | Executed evidence | Result |
|---|---|---|---|
| Foreign user requests another user's publication | Deny before GitHub client construction | Same private GitHub ID persisted for two users; foreign run request returned ownership denial and client mock was untouched | PASS |
| Private repository missing `repo` scope | Reject before client/write | Private review/publication mutation returned `PRIVATE_REPOSITORY_SCOPE_REQUIRED` | PASS |
| Authorization revoked after approval | Recheck current account before write | Execute denied before client construction | PASS |
| Authorization revoked after commit | Preserve commit and deny PR retry | `changes_committed` and exact SHA survived; no new client/write | PASS |
| Read-only private repository | Read must not imply write | PR-only resume re-read metadata, returned `GITHUB_REPOSITORY_WRITE_DENIED`, and made no PR request | PASS |
| Pinned base changed | Fail closed; require new workflow/review | Publisher returns `PUBLICATION_SOURCE_CHANGED` before mutation | PASS |
| Saved head no longer matches commit | Require reconciliation, do not create PR | Exact branch SHA mismatch returns `PUBLICATION_BRANCH_MISMATCH` | PASS |
| Publication branch protected | Do not update or create PR | Protection check fails before mutation | PASS |
| Commit succeeds, PR fails | Preserve commit, avoid duplicate commit | Existing API regression and new private retry coverage retain `changes_committed` | PASS |
| Retry after known PR failure | Recheck access, base, branch and commit | `verify_pr_readiness` runs before every PR stage, including resume | PASS |
| Ambiguous remote outcome | Reconcile; never blindly replay | Existing uncertain commit/PR and reconciliation tests pass | PASS |
| Duplicate execution | Serialized/idempotent saved state | Existing concurrency and existing-PR lookup tests pass | PASS |
| Expired/invalid approval | Reject and preserve evidence | Existing expiry, mismatch and renewal regressions pass | PASS |
| Proposal/review/documentation binding changes | Invalidate approval | Existing digest/review mutation tests pass | PASS |
| Rate limit/timeout/auth/permission errors | Stable safe code; no private detail | Parametrized sanitizer tests reject synthetic sentinels | PASS |
| Existing public publication | No private-scope regression | Existing public publication API suite passes | PASS |
| Live private organization policy | Separately authorized fixture only | Not executed; deterministic message remains intentionally non-assertive | PENDING |
| Live branch/commit/PR | Second explicit authorization required | Prohibited in Batch D | NOT RUN |

## Remote mutation policy

The only permitted sequence remains: saved review and documentation → prepare
against exact source/destination → explicit human approval → type `PUBLISH` →
confirmation dialog → backend revalidation → commit → PR. A known committed SHA
may resume at PR creation only after a fresh readiness check. An uncertain
commit or PR response may only enter reconciliation; it is never automatically
replayed.

## Error disclosure policy

Backend errors expose stable categories and recovery actions, not provider
payloads, credentials, private source, or hidden repository details. The
frontend displays only an allowlisted set of publication error codes and falls
back to shared generic handling for unknown responses.

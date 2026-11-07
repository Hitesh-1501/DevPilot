# Final Stabilization Batch D2 - GitHub Recovery Matrix

| Scenario | Required behavior | Executed evidence | Verdict |
| --- | --- | --- | --- |
| Missing account | No client construction; actionable reconnect state | API tests | PASS |
| Legacy plaintext credential | Fail closed unless explicit migration mode; no permanent fallback | Credential integration tests | PASS |
| Missing/wrong encryption key | Sanitized migration/reconnect category | Cipher/client tests | PASS |
| Revoked token / 401 | Reauthorization required; saved rows retained | Mock GitHub/API tests | PASS |
| Insufficient read permission / 403 | Deny repository/source operation | Private workflow tests | PASS |
| Missing private `repo` scope | Private access/publication denied | Private repository/publication tests | PASS |
| Organization restriction | Permission/authorization-attention state without unsupported diagnosis | Error mapping tests | PASS for deterministic mapping; live org policy NOT RUN |
| Rate limit / 403 remaining=0 or 429 | Separate bounded retry-later response | Client/handler tests | PASS |
| Timeout/network failure | `GITHUB_UNAVAILABLE`; no stored rows erased | Client/sync tests | PASS |
| GitHub 5xx | Sanitized provider failure | Client/handler tests | PASS |
| Partial paginated sync | Preserve unseen rows; save partial status/next page | Repository sync API tests | PASS |
| Complete sync | Mark only this account's unseen rows unavailable | Account-scoped reconciliation tests | PASS |
| Removed nullable metadata | Clear saved description/language | New persisted regression | PASS - FIXED |
| Source branch/SHA changed | Fail before coding/publication | Source-binding tests | PASS |
| Repository unavailable after approval | Deny publication before write | Private publication tests | PASS |
| Read-only repository | Coding read may proceed; publication denied | Workflow/publication tests | PASS |
| Protected target branch | Reject remote write | Publication tests | PASS |
| Existing publication branch | Reject preparation/commit collision | Branch/publication tests | PASS |
| Duplicate execute | One remote writer; later request blocked/idempotent | Concurrent publication test | PASS |
| Commit succeeded, PR failed | Preserve verified commit; retry PR only | Publication recovery tests | PASS |
| Lost remote response | Save `needs_reconciliation`; do not auto-retry | Uncertain-outcome tests | PASS |
| Reconciliation mismatch | Reject wrong parent/message/files/content/PR | GitHub publication tests | PASS |
| Exact existing PR | Persist verified PR identity idempotently | Reconciliation API test | PASS |
| Foreign workflow publication | Deny before GitHub client/write | Ownership tests | PASS |

## Retry policy

- Read-only UI queries may use the existing bounded transient retry policy.
- Repository synchronization remains an explicit user mutation and is not replayed
  automatically after an uncertain failure.
- Workflow execution uses request IDs and durable ownership; a duplicate mutation
  cannot create a second authoritative result.
- Publication mutations are never automatically retried. Uncertain outcomes require
  explicit reconciliation; verified commit progress is never silently repeated.
- OAuth scope is never silently broadened.

## Live status

The matrix is accepted for mocked-provider and persisted behavior. Live OAuth,
organization policy, private discovery, rate-limit timing and remote publication
remain NOT RUN by design.

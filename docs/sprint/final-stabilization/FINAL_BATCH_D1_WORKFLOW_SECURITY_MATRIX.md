# Final Stabilization Batch D1 - Workflow Security Matrix

## Security verdict

**PASS for deterministic authorization, integrity and mutation-safety coverage.**
No safety gate was weakened and no live remote mutation occurred.

| Boundary | Enforced control | Failure behavior | Verdict |
| --- | --- | --- | --- |
| Account and repository ownership | API/service ownership checks precede repository/workflow access | Foreign resource denied without exposing private details | PASS |
| GitHub credential use | Existing encrypted account credential and current authorization checks | Missing/revoked/migration-required access fails closed | PASS |
| Source identity | Approved branch plus exact commit SHA pinned through analysis, plan, run and publication | Missing, stale or changed identity rejected | PASS |
| Plan approval | Separate immutable human decision bound to plan/source/task digest | Foreign, stale, rejected or superseded decision cannot start coding | PASS |
| Workflow snapshot | Run stores exact approved plan/task/source snapshot | Later plan/configuration changes do not rewrite history | PASS |
| Task eligibility | Persisted dependencies, task status, clarification and evidence gates | Blocked/ineligible tasks cannot execute | PASS |
| Execution idempotency | Persisted attempt identity, owner, lease and compare-and-save | Duplicate claim rejected; stale/late/cancelled result cannot win | PASS |
| Repository paths | Normalization, exact/unique resolution and repository evidence | Missing/ambiguous/unverified path fails closed | PASS |
| Protected files | `.git`, `.env*`, `.ssh`, `.aws`, `.github` and sensitive configuration safeguards | Model inference cannot authorize protected scope | PASS |
| Coding context | Bounded source context, trusted originals and exact authorized files | Oversized, missing or foreign context rejected | PASS |
| Proposal integrity | Structured schema, substantive change, syntax/content and unified-patch validation | Comment-only, inconsistent, invalid or unauthorized proposal rejected | PASS |
| Inspection evidence | Reviewed finding identity/digest bound into mixed-workflow snapshot | Changed, stale, unreviewed or foreign finding rejected | PASS |
| Test execution | Explicit action, supported profile and isolated allowlisted runner | No host execution; unavailable runner recorded as not run | PASS |
| Post-change transitions | Persisted deterministic transition contract and attempt ownership | Invalid/replayed/cancelled transition rejected | PASS |
| Publication review | Separate human review/draft and current proposal/source/testing digest | Stale evidence expires/rejects approval | PASS |
| Publication confirmation | Explicit backend approval plus frontend exact `PUBLISH` confirmation | Page navigation/workflow completion cannot publish | PASS |
| Remote write uncertainty | Idempotency and reconciliation before retry | Ambiguous commit/PR result is not blindly repeated | PASS |
| Publication permissions | Current repository/write/branch protection rechecked at write boundary | Read access never implies write access | PASS |
| Reports | Ownership, evidence digest, version and current artifact selection | Foreign/stale report reuse rejected | PASS |
| Knowledge Base | Account/repository scope, terminal reviewed public evidence, bounded retrieval | Cross-account/stale/revoked/policy-blocked record excluded | PASS |
| Private knowledge | Explicit retention-policy prerequisite | Ingestion/reuse denied with `PRIVATE_KNOWLEDGE_POLICY_REQUIRED` | PASS (blocked by design) |
| Logs and errors | Sanitized provider/GitHub/application errors | Tokens, source bodies and hidden repository details not exposed | PASS |

## Approval and publication invariants

The following invariants were preserved:

1. Plan approval and publication approval are separate human actions.
2. UI controls are never treated as the authorization boundary.
3. Coding creates local proposals and performs no GitHub branch/commit/PR write.
4. Publication requires a current validated proposal with at least one code file.
5. Mixed workflows publish only validated code; reviewed inspection evidence is
   digest-bound but never emitted as a source file.
6. Failed or not-run tests remain visible and require the existing acknowledgement
   where publication policy permits proceeding.
7. No workflow stage automatically triggers publication.
8. A remote ambiguity requires reconciliation instead of mutation replay.

## Test security coverage

The 756-test backend run (excluding explicitly marked Docker/live-GitHub tests),
381-test deterministic AI run, 144-test focused persisted run and 197-test
frontend run covered ownership, source binding, approval, proposal validation,
attempt idempotency, cancellation, publication state, reporting and knowledge
contracts. Mocked results are not counted as live GitHub/Gemini acceptance.

## Unverified external boundaries

- Live GitHub permission/protection/rate-limit/reconciliation behavior: NOT RUN.
- Live Gemini authentication/quota/model/error behavior: NOT RUN.
- Real heavy Docker language runner isolation: DEFERRED/BLOCKED.
- Authenticated browser confirmation of focus/responsive states: NOT RUN.

These restrictions prevent an unconditional live security acceptance claim but
do not expose a failing deterministic control in Batch D1.

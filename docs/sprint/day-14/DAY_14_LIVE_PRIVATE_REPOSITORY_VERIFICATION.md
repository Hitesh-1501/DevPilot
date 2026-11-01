# Day 14 Live Private Repository Verification

Date: 2026-10-31  
Live result: **BLOCKED / NOT RUN**

## Authorization gate

No exact disposable private GitHub repository, authorized test account or
explicit live read-only approval was provided for Batch E. DevPilot therefore
made no live GitHub request and did not substitute a personal, production or
unrelated repository.

| Live acceptance item | Result |
|---|---|
| Identity-only GitHub sign-in | NOT RUN |
| Explicit classic `repo` consent and granted-scope confirmation | NOT RUN |
| Private repository discovery/search/selection | NOT RUN |
| Branch/tree/bounded source reads | NOT RUN |
| Private issue/detail/comment reads | NOT RUN |
| Missing permission/reconnect/org policy/rate-limit behavior | NOT RUN |
| Real private branch, commit or pull request | NOT RUN — separately prohibited without a second write authorization |

## Fixture-backed evidence (not live GitHub evidence)

The authenticated in-chat browser used synthetic persisted rows and the normal
DevPilot session handoff. It displayed one private repository, repository search,
one private issue/detail, and the external-provider disclosure gate. Its
synthetic, non-decryptable GitHub credential produced the expected sanitized
unavailable state for comments, so comment retrieval is not claimed. The browser
did not authorize the disclosure action, call Gemini or issue GitHub writes.

This confirms the frontend/backend persisted contract only. It does not prove
GitHub consent, token scope, organization policy or live private content access.

## Safe live-read runbook

Before a future live pass, record outside retained reports:

1. the exact disposable account and `owner/repository` identity;
2. confirmation that it contains no personal/production secrets;
3. explicit user approval for read-only live acceptance;
4. the expected default/configured branch and a disposable private issue;
5. confirmation that branch, commit, PR and issue mutations are forbidden.

Then use the normal OAuth UI, inspect the returned granted scopes, perform only
the read operations in the Batch E checklist, sanitize evidence, and revoke the
test credential afterward. A write exercise needs a second explicit approval
that names each allowed operation.

## Proposed private-artifact retention/deletion policy

This is a proposal only; no destructive behavior was implemented.

- Revocation immediately blocks new remote reads, AI submissions, workflow
  mutations and publication, while retaining minimal ownership, approval digest,
  timestamp and outcome metadata needed for audit.
- Raw private issue bodies/comments, source excerpts, trusted originals,
  proposed contents and unified diffs should have a configurable bounded
  retention period (proposed default: 30 days after access loss), followed by an
  owner-visible deletion workflow.
- Destructive deletion should require explicit confirmation, be account-scoped,
  cascade only through owned artifacts, preserve non-sensitive tombstones and
  never expose deleted content in logs or cross-account responses.
- Legal/organizational retention overrides must be explicit and visible. Export
  and deletion status should be auditable without retaining the private payload.

The retention duration and legal-policy controls require separate product,
privacy and migration approval.

# Day 15 Knowledge Retention Policy Proposal

Status: **AWAITING EXPLICIT USER APPROVAL**  
Date: 2026-11-05

## Current enforced behavior

- Public repository knowledge may be explicitly ingested only from a human-reviewed,
  PR-published terminal workflow.
- Private repository knowledge ingestion is disabled.
- No private source, patch, prompt or provider context is stored as knowledge.
- No knowledge deletion API or private-retention timer has been implemented.
- Retrieval requires the same repository/account scope and current repository
  availability and is always labelled untrusted supplemental context.

## Proposed private policy

Approval is requested for the following conservative policy:

1. Private ingestion is **opt-in per repository** and off by default.
2. Eligible input remains only human-reviewed, terminal report evidence.
3. Stored private knowledge is a redacted summary plus evidence IDs/digests; raw source,
   diffs, secrets, prompts and provider request bodies are prohibited.
4. Data remains account/repository scoped and encrypted using the application's normal
   database/storage controls. Retrieval stops immediately when repository authorization
   is revoked or unavailable.
5. Retention defaults to **90 days after last verified repository access**. Expiry marks
   records pending deletion; deletion is performed by an audited bounded maintenance
   operation, not during a user read request.
6. Repository disconnect offers an explicit choice: delete eligible knowledge now or
   retain it until the 90-day expiry. Account deletion cascades all account knowledge.
7. Reconnection does not silently re-enable ingestion; repository opt-in is required
   again.
8. Every ingestion/deletion action records actor, repository, artifact digest, reason
   and timestamp, without source content.
9. Retrieved content can inform prompts only as quoted untrusted context with citations;
   it cannot expand task scope, file authorization, approval or publication authority.

## Decisions required

- Approve or change the 90-day duration.
- Approve opt-in at repository level.
- Approve the disconnect choice and account-deletion cascade.
- Decide whether a private report summary may survive temporary authorization loss while
  remaining completely non-retrievable.

Until these decisions are explicitly approved, DevPilot continues returning
`PRIVATE_KNOWLEDGE_POLICY_REQUIRED` and stores no private knowledge.

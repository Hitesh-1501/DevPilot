# Days 16–18 Unified Knowledge Implementation Plan

Date: 2026-11-05  
Single branch: `codex/knowledge-base-solution-reuse`

## Guardrails for all three days

- Continue only on the named unified branch; do not create day-specific branches.
- Reuse `SolutionKnowledge`, `WorkflowReportArtifact`, reporting services,
  authorization guards and existing APIs.
- Knowledge is untrusted supplemental context. It never grants repository access,
  expands file/task scope, approves a plan or authorizes publication.
- Keep all query/result/context bounds explicit and deterministic.
- Do not ingest private repository knowledge until the retention policy receives
  explicit approval. Preserve `PRIVATE_KNOWLEDGE_POLICY_REQUIRED` meanwhile.
- Use isolated PostgreSQL/Redis, mocked providers and no live GitHub writes or paid AI
  calls.

## Day 16 — Foundation (completed in Batch A)

Status: **implemented and deterministically verified**.

- Added the minimum issue → approved solution → lesson schema.
- Bound new knowledge to current report, review, documentation, publication and source
  provenance.
- Added legacy-safe migration behavior and stale retrieval exclusion.
- Preserved bounded repository/account search and public-only ingestion.

Exit evidence is recorded in the Day 16 audit and schema acceptance documents.

## Day 17 — Similar issue detection and controlled reuse (completed)

Status: **implemented and deterministically verified**.

- Added lexical scoring from normalized title, labels and reviewed keywords plus current
  evidence, recency and available source alignment.
- Added bounded candidate and explicit no-AI selection endpoints with stable ordering,
  score explanations and exact provenance.
- Excluded stale, unavailable, foreign-account, current-issue, legacy/incomplete and
  private-policy-blocked knowledge.
- Persisted explicitly selected bounded context on append-only issue analyses and passed
  it to analysis/planning as cited untrusted data.
- Preserved repository-tree scope validation, human plan approval and separate publication
  approval.
- Verified matching, no-match, ties, duplicate/invalid selection, isolation, revocation,
  prompt injection containment, source changes, bounds and migration safety.

Exit evidence is recorded in the three Day 17 audit/security/acceptance documents.

## Day 18 — Frontend integration and final acceptance (completed)

Status: **implemented and deterministically verified; final acceptance partial**.

- Added a minimal protected Knowledge Base route using the stored repository list and
  bounded repository/account-scoped search.
- Added solution detail with reviewed summary, lessons, report/issue/source provenance,
  evidence digest and visible untrusted-context boundaries.
- Integrated explicit `Find Similar Solutions` and maximum-three selection into AI
  Analysis. Lookup and selection run no AI; only a later explicit Analyze action receives
  validated IDs.
- Added duplicate protection, late-response suppression, policy/unavailable/no-match/error
  states, accessible native controls, long-content rules and responsive/reduced-motion CSS.
- Added a backend public-repository predicate so private knowledge cannot be retrieved by
  bypassing the frontend.
- Verified 187 frontend tests, 755 deterministic backend tests, focused AI/persisted suites,
  build, lint, compileall, migrations and diff whitespace.
- Authenticated browser viewport evidence remains blocked because the in-chat browser could
  not reach the local Vite server. Private knowledge remains policy-blocked by design.

Detailed evidence is recorded in `docs/sprint/day-18/`.

## Deferred decisions

The Day 15 private knowledge retention proposal still requires explicit decisions on
opt-in, duration, disconnect/deletion behavior and temporary authorization loss. Days
17–18 must not infer approval from continued development. Private ingestion and
retrieval remain out of scope until the user explicitly approves a policy.


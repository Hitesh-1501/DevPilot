# Day 15 Fix Plan

Date: 2026-11-02

Source: Day 15 Batch A audit and gap matrix.

Rule: each batch starts only after explicit user authorization.

## Recommended order

### Batch B — Core workflow integrity and durable execution (P1)

Batch B is split to keep the authorized change cohesive:

- **Batch B.1 completed 2026-11-02:** D15-A-001 and D15-A-002 are resolved for
  deterministic and isolated persisted scope. The necessary local-versus-remote
  UI contract correction also resolves D15-A-010.
- **Batch B.2 completed 2026-11-04:** D15-A-003, D15-A-013 and D15-A-004 are
  resolved for deterministic/persisted scope with lifecycle milestones, terminal
  report semantics and durable request-owned execution leases.

Scope:

1. **Completed in B.1:** Decouple coding proposal generation from GitHub write
   permission and future remote branch existence (D15-A-001).
2. **Completed in B.1:** Make mixed code + reviewed-inspection workflows
   publishable without turning findings into repository files; bind findings into
   approval evidence (D15-A-002).
3. **Completed in B.2:** Introduce truthful coding/downstream/publication lifecycle milestones and
   timestamps; repair report semantics and legacy mapping (D15-A-003, A-013).
4. **Completed in B.2:** Add persisted execution attempts/leases and short transaction boundaries for
   coding/post-change cancellation, restart and duplicate safety (D15-A-004).

Dependencies: schema design and backward-compatible Alembic migration; no new queue
framework unless the current service/repository architecture cannot support a small
lease-based worker boundary.

Required gates:

- Read-only repository proposal test and zero GitHub POST assertion.
- Mixed-task publication end-to-end persisted test.
- Migration upgrade/downgrade/re-upgrade in a dedicated `_test` database.
- Worker interruption, cancellation, stale lease and late-response tests.
- Existing plan/source/task/proposal/publication approval tests remain green.

Exit criterion met: no P1 row remains open; human approval and GitHub write
safeguards are unchanged or stronger. Live-provider/browser acceptance remains a
later integration gate rather than a product-fix blocker.

### Batch C — Orchestration and evidence consistency (P2)

**Completed 2026-11-05 for deterministic/persisted scope.** D15-A-005,
D15-A-008, D15-A-009 and D15-A-011 are resolved. D15-A-010 compatibility was
verified through the existing Batch B.1 workflow/publication regressions.

Scope:

1. Make one deterministic transition service authoritative and reconcile the
   LangGraph/service split (D15-A-005).
2. Persist explicit blocked/cancelled stage outcomes and reasons (D15-A-009).
3. Correct proposed/local versus verified remote branch contracts and UI
   (D15-A-010).
4. Append idempotent sanitized publication lifecycle events to workflow history
   (D15-A-011).
5. Add immutable plan approval/rejection decision evidence (D15-A-008).

Dependencies: Batch B lifecycle/attempt schema.

Required gates: full transition table, historical row compatibility, refresh/back
navigation, retry then success, cancellation at each phase, publication event
deduplication, ownership and migration tests.

Exit criterion met: API, events and current stage state use one persisted
transition contract while preserving historical attempts; publication activity is
idempotent and plan decisions are evidence-bound. Authenticated browser rendering
remains a later integration gate.

### Batch D — Reporting and Knowledge Base final-scope features (P2)

**Implemented 2026-11-05 for deterministic public-repository scope.** D15-A-006
and D15-A-012 pass their deterministic/persisted gates. D15-A-007 passes for
explicitly ingested public, human-reviewed published evidence; private ingestion and
private retention/deletion remain blocked pending explicit approval of
`DAY_15_KNOWLEDGE_RETENTION_POLICY_PROPOSAL.md`.

Scope:

1. Implement the Reporting Agent as an evidence-linked, versioned artifact producer
   without fabricated metrics (D15-A-006).
2. Implement the minimum approved repository/account-scoped Knowledge Base and
   retrieval lifecycle (D15-A-007).
3. Incrementally add deterministic impact parsers for manifests already supported by
   testing runtimes (D15-A-012).

Dependencies: product approval of Knowledge Base retention/deletion, ingestion
eligibility, retrieval boundaries and whether private artifacts survive revocation.

Required gates: cross-account isolation, revocation/retention, prompt-injection and
scope tests, report provenance, duplicate ingestion, bounded retrieval, truthful
unsupported-manifest behavior.

Exit criterion: terminal reviewed work produces a traceable report and only approved
knowledge is reusable within its authorization boundary.

Current verdict: **PARTIAL ACCEPTANCE**. The public boundary meets the exit criterion;
private policy work is intentionally not started. Two pre-existing frontend workflow
state assertions also remain for Batch E reconciliation.

### Batch E — Final integration and acceptance

**Completed 2026-11-05 for deterministic/persisted scope. Final verdict: PARTIAL.**
The two Batch D frontend assertions were corrected to use a `coding_complete` run
rather than a terminal published run. Full frontend (179), bounded AI (375), full
guarded backend (745), migration, build, lint and compilation checks pass.
Architecture and AI documentation now match the implemented orchestration boundary.

Authenticated 1440/1024/768/390 browser acceptance was NOT RUN because no local
frontend/backend service or safe authenticated fixture session was available. Day
13 Java/Kotlin real-Docker acceptance, Day 14 live private GitHub acceptance and
private Knowledge Base policy approval remain carried forward without being called
passes.

Scope:

- Update architecture/source comments and reproducible AI test harness documentation
  (D15-A-014, A-015).
- Run full backend/frontend regressions, migration acceptance, ownership/publication
  security tests and browser state/navigation/accessibility checks.
- Resume, only with appropriate environment/authorization, the deferred Day 13 JVM
  and browser checks and Day 14 live private read checks.
- Do not perform a real GitHub write without a separate named-repository approval.

Required viewports: 1440, 1024, 768 and 390 px with authenticated deterministic
fixtures. Required states: success, provider failure, blocked scope/dependency,
testing not-run/fail, retry, cancellation, publication pending/expired/reconciled,
historical legacy and knowledge unavailable.

Exit criterion: all deterministic P0/P1/P2 acceptance passes; deferred live checks
are either executed under explicit authorization or remain precisely classified.

Exit result: the deterministic criterion passes. Overall project acceptance remains
PARTIAL because the explicitly external browser/live/JVM/policy gates remain open.

## Dependency sequence

```text
Batch B lifecycle + attempt contracts
  -> Batch C state/orchestration/event unification
    -> Batch D reporting + knowledge ingestion/retrieval
      -> Batch E full regression and browser/live acceptance
```

## Safety invariants for every batch

- Plan approval before coding and separate publication approval remain mandatory.
- Repository ownership and private-provider authorization are server-enforced.
- Pinned source, immutable task scope, trusted originals and proposal digests remain
  bound through publication.
- Generated code is never executed on the host; only approved isolated profiles run.
- Navigation never starts an agent; mutations are explicit and duplicate-safe.
- No live provider or GitHub write is inferred from deterministic fixture success.
- No development/production database is used for migrations or tests.

## Batch A stopping point

Only these four audit documents were added. No fix, migration, dependency or product
code change was implemented. Batch B requires a new explicit user instruction.

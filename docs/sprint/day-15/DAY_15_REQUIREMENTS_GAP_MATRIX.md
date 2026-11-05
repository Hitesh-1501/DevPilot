# Day 15 Requirements Gap Matrix

Date: 2026-11-02

Classification: P0 security/data integrity; P1 broken core workflow; P2 important
missing functionality/recovery; P3 documentation/tooling/polish.

## Confirmed findings

Batch C update (2026-11-05): D15-A-005, D15-A-008, D15-A-009 and D15-A-011
are **resolved for deterministic/persisted scope**. D15-A-010 remains resolved
from Batch B.1 and its compatibility regressions passed. See
`DAY_15_BATCH_C_ACCEPTANCE_MATRIX.md` for executed evidence and legacy limits.

Batch D update (2026-11-05): D15-A-006 and D15-A-012 are **resolved for
deterministic/persisted scope**. D15-A-007 is resolved for explicit public,
human-reviewed published evidence; private knowledge remains intentionally blocked
pending approval of `DAY_15_KNOWLEDGE_RETENTION_POLICY_PROPOSAL.md`. See
`DAY_15_BATCH_D_ACCEPTANCE_MATRIX.md`.

Batch E update (2026-11-05): all confirmed P1 findings and the authorized
deterministic/persisted portions of every P2 finding pass the final regression.
D15-A-014 is resolved by correcting the documented LangGraph/service boundary and
active provider/knowledge contracts. D15-A-015 is resolved for the documented
system-Python harness: 375 bounded non-Docker AI tests completed on Windows outside
the managed network sandbox. The sandbox itself blocks the local asyncio socket
pair, so that environment limitation remains documented rather than hidden.
Private Knowledge Base ingestion, authenticated multi-viewport browser acceptance,
live private GitHub checks and Day 13 JVM runtime acceptance remain pending external
approval/environment and are not reclassified as product defects.

| ID | Priority | Requirement / reference | Actual evidence | User impact | Smallest safe fix | Tests required | Acceptance criteria |
|---|---:|---|---|---|---|---|---|
| D15-A-001 | P1 | Coding proposals remain local/reviewable until separately approved publication; read access must not imply or require write access (`Final Requirements` §§13,16; Quality/Safety publication boundary) | `WorkflowService.execute_task` calls `prepare_isolated_branch` before AI generation (`workflow_service.py:541`). That method requires push/maintain/admin and rejects an existing future branch (`github/branches/fetcher.py:116-143`) despite creating no branch. | Read-only collaborators cannot produce proposals; an unrelated remote branch collision blocks coding before publication approval. | During coding verify only current repository read access and pinned source SHA; store clearly local/proposed branch metadata. Move write permission, branch collision/protection and remote head checks to publication prepare/execute. | Read-only repository can create a validated proposal but cannot publish; no GitHub POST during coding; revoked read fails; publication rechecks write permission/branch/source. | Coding succeeds with authorized read access, makes zero remote writes, and publication still fails closed without current write permission. |
| D15-A-002 | P1 | Supported non-code tasks use reviewed findings, while actionable tasks generate code; complete approved task scope must remain publishable (`Final Requirements` §§12–16) | Post-change accepts reviewed findings (`workflow_service.py:774-783`). `PublicationService.proposal_snapshot` requires every task to contain `code_change` (`publication_service.py:161-176`). | A valid mixed code + inspection workflow can complete downstream review but is permanently blocked from publication. | Require every task completed; include only validated code proposals as publish files; bind reviewed inspection artifact identities/digests into the proposal snapshot and approval digest. Require at least one code proposal. | Mixed workflow lifecycle, inspection-only rejection, stale/changed finding invalidates review/approval, code-only compatibility, exact file set. | Mixed runs reach human review/publication without publishing inspection text as a file; any artifact change invalidates prior approval. |
| D15-A-003 | P1 | Distinguish coding complete, downstream complete, approval pending and PR published; metrics must measure real lifecycle (`Final Requirements` §§17,27) | All coding tasks set run `completed` and `completed_at` (`workflow_service.py:674-680`). Post-change runs afterward without changing the top-level terminal meaning. Reports calculate duration from that early timestamp (`application_service.py:110-115`). | Lists/reports can say completed while review fails or publication is pending; average duration excludes downstream work. | Introduce explicit persisted lifecycle phase/outcomes (or nonterminal `coding_complete`) and separate timestamps for coding, downstream and publication. Backfill legacy semantics without rewriting history. | Coding-only, downstream pass/fail/retry, cancelled, historical rows, report success/duration, list/detail consistency and migration round trip. | One authoritative phase/status is consistent across API/UI/reports; duration labels identify the measured interval; no downstream failure appears as overall success. |
| D15-A-004 | P1 | Bounded retries, cancellation and recovery must survive request/process interruption (`AGENTS.md`; Final Requirements reliability/state sections) | Task/post-change operations acquire the workflow row lock before provider/runner execution (`workflow_service.py:446,732`). The API awaits the full operation; cancellation needs the same persisted run. No durable job/lease/heartbeat record exists. | HTTP timeout or worker restart can leave ambiguous running state; cancellation cannot promptly preempt an in-flight locked operation; long transactions increase contention. | Add a persisted execution-attempt claim/lease with idempotency key; commit running state before external work; execute bounded phases outside the row lock; reacquire for compare-and-save; provide safe stale-attempt recovery/cancel signal. Reuse existing service/repository layers. | Process interruption, stale lease, cancel during provider/test, duplicate request, late response, retry, multi-worker claim, no terminal overwrite. | Refresh shows durable current evidence; one attempt owns a task; cancellation/recovery is deterministic; late results cannot overwrite newer state. |
| D15-A-005 | P2 | Architecture-backed multi-agent orchestration and valid transitions (`Architecture README` §4; project vision) | LangGraph registers only Repository Analysis, Task Breakdown and Coordinator (`devpilot_graph.py:240-244`; `state.py:91-95`). Issue/plan/coding/downstream agents execute through separate services. | No single state-machine contract covers the full lifecycle; transitions and recovery are duplicated across graph/service/UI derivation. | After D15-A-004, make the persisted orchestrator/transition service authoritative for all stages; LangGraph may remain the pre-coding engine if architecture docs/contracts are corrected, or add resumable nodes without moving safety checks into prompts. | Full transition table, invalid transitions, replay/idempotency, refresh/restart, manual gates, historical compatibility. | Every agent transition has one persisted rule and can resume without rerunning completed work; documentation matches the chosen architecture. |
| D15-A-006 | P2 | Reporting Agent consolidates execution evidence and decisions (project vision FR-67/reporting sections; architecture agent list) | `ai/reporting/main.py` is only `"""Module stub."""`; reports are direct `WorkflowRun` projections in `ApplicationService`. | Reports exist, but no agent-generated evidence summary/decision log or completion handoff updates future knowledge. | Implement a deterministic-first Reporting Agent/service after final lifecycle semantics; store a versioned report artifact linked to exact run/proposal/testing/review/publication evidence. Never invent metrics. | Artifact schema/version, ownership, idempotent regeneration, failed/not-run truthfulness, historical rendering. | A completed/terminal run yields one evidence-linked report; every claim traces to persisted data and remains account-scoped. |
| D15-A-007 | P2 | Final Knowledge Base: issue → solution → future learning and repository-scoped retrieval (`Final Requirements` §18; project vision FR-75) | No knowledge model, repository, service, API, UI, ingestion or retrieval component exists. | Completed engineering learning cannot be reused; the required final lifecycle ends at reports. | Define an approved minimal schema and retention policy; ingest only human-reviewed/terminal report artifacts; repository/account scope all retrieval; use retrieval as supplemental untrusted context with citations. | Ownership/isolation, revocation/retention, duplicate ingestion, retrieval relevance/bounds, prompt injection, deletion and historical provenance. | Reviewed solution knowledge is searchable within its authorized repository/account and cannot authorize scope or leak across accounts. |
| D15-A-008 | P2 | Significant human decisions are auditable (project vision decision-log and approval principles) | Engineering plans persist only `approval_status`; there is no approver identity, decision timestamp or rationale in `EngineeringPlan`. Publication decisions do persist these fields. | The pre-coding safety gate is enforced but cannot answer who approved/rejected what and when. | Add append-only plan decision evidence (actor, decision, timestamp, optional rationale, exact plan/source/task digest) via migration; preserve current status for compatibility. | Migration round trip, owner-only decision, duplicate/concurrent decision, digest binding, historical plan reads. | Every approval/rejection has immutable actor/time/digest evidence and workflow start binds that decision. |
| D15-A-009 | P2 | Persist truthful Pending/Running/Completed/Blocked/Failed/Cancelled stage states (`Final Requirements` state behavior) | `StageStatus` lacks blocked/cancelled (`state.py:31-37`). Cancelling a run leaves `stage_status` unchanged (`workflow_service.py:401-425`); frontend derives a stopped/cancelled presentation. | Stored stage data can still say running after cancellation; API consumers must reproduce UI heuristics. | Extend the persisted stage contract or add explicit stage outcome/reason; migrate/derive legacy rows; update one shared frontend/backend mapper. | Cancellation at every stage, blocked clarification, failed retry then success, historical legacy rows. | API state alone truthfully represents the latest stage outcome while events preserve history. |
| D15-A-010 | P2 | Proposed/local branch metadata must not be represented as confirmed remote state | Backend saves `status: proposed` (`github/branches/fetcher.py:141`), but `WorkflowBranch` omits that value and `CodeChangeViewer` treats every non-legacy value as verified and labels it “Remote branch”. | Developers may believe a remote branch exists before any approved write; TypeScript contract does not match the API. | Add explicit `proposed_local`/`publication_target_proposed` contract and render “proposed branch name; not created”. Reserve remote labels for verified GitHub evidence. | API type mapping, legacy record, proposed/existing/created states, no-write coding UI. | A proposal-only run never claims a remote branch; confirmed remote states require saved GitHub evidence. |
| D15-A-011 | P2 | Full workflow history should preserve significant publication decisions/results (`Final Requirements` §17) | `WorkflowEvent` is populated through coding/post-change, while `PublicationService` writes separate review/draft/publication rows and no workflow event. | Activity History does not show human publication approval, expiry/reconciliation or PR creation in the same execution timeline. | Append sanitized idempotent workflow events after persisted publication transitions, referencing publication IDs/status only; retain normalized rows as authority. | Approval/reject/expire/reconcile/PR events, duplicate execute, foreign access, chronological history. | Reports/history show the complete lifecycle without private content or duplicate events. |
| D15-A-012 | P2 | Impact analysis should identify dependency/compatibility risk from verified evidence without fabrication (`Final Requirements` §14) | Impact Analyzer parses `package.json` and requirements text but explicitly marks pyproject, Go, Cargo, Maven/Gradle and other manifests unsupported (`impact_analyzer/main.py:90-99`). | Important dependency changes in supported project languages are reported as incomplete and require manual review. | Add deterministic bounded parsers incrementally for manifests already covered by runtime profiles; keep unsupported warnings and never infer dependency graphs. | Valid/invalid manifest diffs, additions/removals, lockfiles, path scope, no fabricated dependency. | Supported manifest changes produce traceable before/after evidence; unsupported formats stay explicit. |
| D15-A-013 | P2 | Success/history metrics use complete terminal evidence (`Final Requirements` §17) | `_is_successful_report_run` is cautious, but terminal counts group top-level coding-complete rows and duration uses early `completed_at`; publication is not part of success semantics. | Success rate denominator and execution time can be misleading even though failed downstream runs are not counted successful. | Resolve with D15-A-003, define measured outcomes (coding/downstream/published), and expose each metric separately with sufficient-data empty states. | Mixed outcomes, cancelled, not-run testing, post-change failure/retry, published and legacy rows. | Metric labels and values match exact persisted milestones and never combine incomparable states. |
| D15-A-014 | P3 | Architecture and implementation documentation must describe the active checkout | Architecture README presents all agents, Knowledge Base/shared memory and a fully LangGraph-orchestrated system as current; source has a partial graph, service orchestration, Reporting stub and no KB. Several comments still say Week 4/5 future work. | Maintainers and reviewers can overestimate what is integrated and choose the wrong extension point. | Update architecture diagrams/text only after architecture decision in D15-A-005; label implemented, service-orchestrated and planned components. Remove stale “not built yet” comments. | Documentation/source link audit. | Every architecture component maps to a source module and status; planned features are visibly planned. |
| D15-A-015 | P3 | Repeatable documented audit tests (`AGENTS.md` verification rules) | Checked-in `backend/.venv` cannot execute `pytest`; standalone AI suite stalls at the Windows async provider-timeout test when database conftest is excluded. The system interpreter can run persisted API tests. | Contributors cannot reliably reproduce the documented read-only AI command from the checked-in environment. | Document/rebuild a reviewed local environment outside source control and add a small AI-test conftest that sets the Windows selector policy without importing database fixtures. Do not track a venv. | Clean-machine command, no DB connection, timeout test completes, Docker tests remain opt-in. | The documented bounded AI command finishes with an exact summary on Windows and performs no database/live-provider access. |

## Counts and interpretation

- P0: **0 confirmed**
- P1: **4 confirmed; all 4 resolved through Batches B.1–B.2**
- P2: **9 confirmed**
- P3: **2 confirmed**

Final deterministic disposition: **0 open P0, 0 open P1, 0 open authorized-scope
P2 defects and 0 open P3 defects**. D15-A-007's private ingestion branch remains
policy-blocked by design; deferred live/browser/runtime acceptance remains outside
the deterministic defect count.

The matrix intentionally does not count deferred Day 13/14 live/browser acceptance
as defects. It also does not treat an implemented class, screen, or historical claim
as integration evidence without a real call path and persisted contract.

## Batch B.1 resolution evidence

- **D15-A-001 — RESOLVED.** Coding verifies readable repository metadata and the
  exact pinned source revision, saves `proposed_local` branch intent and performs
  no remote branch collision check or GitHub write. Publication retains current
  write permission, base SHA and target branch checks. Evidence: 7 branch tests,
  persisted read-only/revoked-access API cases, and the 75-test workflow/publication
  regression pass.
- **D15-A-002 — RESOLVED.** Every completed task must provide either a validated
  code result or an exact reviewed inspection artifact. Only code creates publish
  files; inspection artifacts are scope-validated and digest-bound. Inspection-only,
  changed and foreign evidence is rejected. Evidence: focused persisted mixed-task
  tests plus full public/private publication regressions.
- **D15-A-010 — RESOLVED as a required D15-A-001 contract correction.** The API
  and frontend distinguish `proposed_local` from verified remote states and never
  claim a remote branch exists during coding.

Detailed evidence: `DAY_15_BATCH_B1_CORE_WORKFLOW_FIX_AUDIT.md` and
`DAY_15_BATCH_B1_ACCEPTANCE_MATRIX.md`.

## Batch E closure evidence

- **D15-A-014 — RESOLVED.** `docs/architecture/README.md` and `docs/ai/README.md`
  now describe LangGraph as the bounded pre-coding graph and persisted services as
  the coding/downstream/reporting/publication orchestrator. Stale Week 4/5 source
  comments were removed.
- **D15-A-015 — RESOLVED for the supported local command.** The isolated AI
  `conftest.py` selects the Windows event-loop policy without loading database
  fixtures. The bounded suite passed 375/375 when executed outside the managed
  sandbox; real Docker files remain opt-in and were intentionally excluded.
- Batch D's two frontend failures were stale terminal-run fixtures, not product
  defects. Correct lifecycle fixtures now pass, and the full Node suite is 179/179.
- Empty report and empty Knowledge Base responses, version/stale recovery,
  ownership, revocation and public ingestion were rechecked against isolated
  PostgreSQL/Redis fixtures.

See `DAY_15_BATCH_E_FINAL_ACCEPTANCE_AUDIT.md` and
`DAY_15_FINAL_REQUIREMENTS_ACCEPTANCE_MATRIX.md` for final classifications.

## Batch B.2 resolution evidence

- **D15-A-003 — RESOLVED.** Coding, downstream validation and publication are
  separate persisted milestones. Overall completion and `completed_at` now mean
  terminal publication success (or another true terminal outcome), not coding.
- **D15-A-004 — RESOLVED for the approved request-driven architecture.** Durable
  attempt ownership, idempotency keys and bounded leases are committed before
  external work; cancellation/expired-lease recovery and compare-and-save prevent
  late overwrite without adding a queue framework.
- **D15-A-013 — RESOLVED.** Reports derive legacy lifecycle safely, count only
  true terminal rows in success rate, and use overall terminal timestamps.

Evidence: `DAY_15_BATCH_B2_LIFECYCLE_EXECUTION_AUDIT.md`,
`DAY_15_BATCH_B2_ACCEPTANCE_MATRIX.md`, and
`DAY_15_BATCH_B2_MIGRATION_ACCEPTANCE.md`.

## Requirements presently satisfied

- Human plan approval remains mandatory before coding.
- Publication has a separate human review, exact digest approval and explicit
  confirmation; no automatic merge exists.
- Repository/user ownership and private authorization checks are enforced at API
  and service boundaries.
- Source branch/SHA, plan, task snapshot, authorized paths and proposal digests are
  bound and revalidated.
- LLM output and repository content are treated as untrusted; generated code is
  patch-validated and tests use server-controlled isolated profiles only.
- Failure/retry events are retained, duplicate mutations are guarded, and historical
  runs remain readable.


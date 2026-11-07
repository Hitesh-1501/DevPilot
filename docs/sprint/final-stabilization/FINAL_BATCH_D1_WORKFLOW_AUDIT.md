# Final Stabilization Batch D1 - Workflow Audit

## Verdict

**PASS for the deterministic and persisted Batch D1 scope. Overall live
end-to-end acceptance remains PARTIAL.**

No product defect was reproduced during this checkpoint, so no application,
API, schema, migration, or dependency was changed. The remaining limitations
are verification boundaries: live Gemini and GitHub writes were prohibited,
resource-heavy Docker language runners remain deferred, and an authenticated
multi-viewport browser run was not available in this execution environment.

## Baseline and safety

- Branch: `codex/final-stabilization-release`
- Audited revision: `2bf1d5c`
- Starting working tree: clean
- Providers: deterministic mocks only
- GitHub publication: no live branch, commit, pull request, or other write
- Databases: no development or production database mutation
- Private knowledge ingestion: remains disabled pending explicit retention-policy
  approval

## Actual end-to-end architecture

DevPilot uses a deliberate hybrid orchestration model. It is not one monolithic
LangGraph execution.

| Stage | Actual owner | Persisted/evidence contract |
| --- | --- | --- |
| GitHub issue | Issue API/service and GitHub synchronization layer | Account-owned repository and issue identity |
| Issue analysis | `IssueAnalysisService` and `IssueAnalyzerAgent` | Append-only analysis, source identity, status, structured findings, provider failure |
| Engineering plan | `EngineeringPlanService` and `EngineeringPlannerAgent` | Versioned plan, validated task graph, source identity and approval state |
| Human plan decision | Engineering-plan decision service/model | Actor, timestamp, decision, optional rationale and exact plan/source/task digest |
| Repository understanding | `RepositoryAnalyzerAgent` | Bounded, pinned-revision repository evidence and verified candidate paths |
| Task breakdown | `TaskBreakdownAgent` | Persisted task snapshot, dependencies, authorized scope and readiness |
| Coordination | `CoordinatorAgent` | Current eligible task, handoff, blocked reason and persisted transition state |
| Coding/inspection | `WorkflowService.execute_task`, `CodingAgent` and inspection path | Durable attempt, trusted originals, validated proposal or reviewed finding, diagnostics and unified patch |
| Impact analysis | `ImpactAnalyzerAgent` through `WorkflowService` | Deterministic changed-file/dependency evidence and saved impact result |
| Testing | `TestingAgent` through `WorkflowService` | Explicit execution choice, approved-runner evidence, commands/results or truthful not-run state |
| Review | `ReviewAgent` through `WorkflowService` | Evidence-linked saved review or persisted provider/validation failure |
| Documentation | `DocumentationAgent` through `WorkflowService` | Saved publication preview, testing limitations and known limitations |
| Publication review/approval/write | `PublicationService` and workflow API | Review decision, draft, evidence digest, separate approval, explicit write and reconciliation state |
| Reports | `ReportingService` and `ai/reporting/main.py` | Versioned artifact with evidence digest and terminal/pending truth |
| Knowledge Base | Reporting/knowledge services and `KnowledgeReuseService` | Eligible reviewed public evidence, provenance, idempotent ingestion and account-scoped bounded retrieval |

`ai/graph/devpilot_graph.py` owns the pre-coding graph boundary: approved-plan
gate, repository understanding, task breakdown and coordination. Coding,
post-change agents and publication are service-driven and use persisted workflow
transitions and execution attempts. This matches the active implementation and
prevents an LLM from owning authorization or approval decisions.

## Workflow contract findings

### Analysis and planning

- Analyses and plans are append-only/versioned rather than overwritten.
- Malformed or unavailable provider output is validated and saved as failure;
  it is not converted into success.
- Plan task graphs, dependencies and authorized scope are validated before use.
- Plan approval is a separate persisted human decision bound to the exact plan,
  source and task digest. Foreign, stale or superseded decisions are rejected.

### Repository understanding, tasks and coordination

- Repository reads remain pinned to the approved branch and source SHA.
- Candidate paths are repository-backed; task readiness derives from saved
  dependency and evidence state.
- The coordinator selects only eligible tasks and records a blocked outcome when
  no task is currently permitted.
- Visiting a stage does not execute an agent.

### Coding and engineering evidence

- Proposal generation requires authorized read access and creates local proposal
  metadata only; it performs no GitHub write.
- The exact task, dependency snapshot, source SHA and authorized paths are bound
  to the attempt.
- Trusted originals come from verified repository evidence. Path normalization,
  protected-path checks, size bounds, substantive-change checks, structured
  output validation and patch validation are enforced before persistence.
- Inspection tasks save reviewed findings rather than fabricated code. Mixed
  workflows bind inspection evidence into the publication snapshot while only
  validated code proposals become publishable files.
- Durable attempts provide idempotent claims, bounded leases, cancellation,
  stale-lease recovery and compare-and-save protection against late results.

### Post-change agents

- Impact analysis derives changed paths and manifest relationships from saved
  proposals; unsupported or absent relationships are not invented.
- Testing requires an explicit action and an approved isolated runner. Runner
  unavailability remains `not_run`/skipped evidence, never a successful test.
- Review and documentation results are persisted. Provider or schema failures
  remain failed and block dependent stages; retries retain prior history.
- Coding completion is distinct from downstream validation, approval-pending and
  PR-published milestones. Overall completion is not inferred from a patch.

### Publication, reports and knowledge

- Publication has a separate human review, draft, preparation, approval and
  execution lifecycle.
- The backend revalidates ownership, current source/proposal/testing evidence and
  the approval digest before any write. The frontend additionally requires the
  exact `PUBLISH` confirmation; this UI control is not treated as authorization.
- Ambiguous remote outcomes enter reconciliation instead of replaying a mutation.
- Reports are versioned and evidence-linked and retain failed, pending and not-run
  outcomes without fabricated success metrics.
- Knowledge ingestion requires current, eligible, human-reviewed terminal public
  evidence. Private ingestion/reuse continues to fail closed with
  `PRIVATE_KNOWLEDGE_POLICY_REQUIRED`.

## Confirmed defects and corrections

No contract, state, persistence, ownership or approval defect was reproduced by
the executed deterministic and persisted suites. Consequently, the smallest safe
correction was **no application-code change**. Changing working behavior without
a reproduced failure would have violated the verification-first scope.

One non-failing harness condition remains documented: several GitHub fetcher
tests emit existing `AsyncMockMixin._execute_mock_call was never awaited`
warnings. They did not fail or alter assertions, but should be cleaned up in a
future test-maintenance batch rather than hidden here.

## Verification ledger

| Check | Result | Evidence |
| --- | --- | --- |
| Complete frontend Node suite | PASS | 197 passed, 0 failed, 0 skipped |
| Deterministic AI suite excluding Docker runner marker | PASS | 381 passed, 24 skipped, 10 deselected |
| Focused persisted workflow/API/service suite | PASS | 144 passed |
| Complete backend suite excluding Docker/live GitHub markers | PASS | 756 passed, 24 skipped, 19 deselected |
| Frontend production build | PASS | 2,095 modules transformed; existing chunk-size advisory only |
| ESLint | PASS | 0 errors |
| Python compilation | PASS | `backend/app`, `ai`, `github`, `shared` |
| OpenAPI construction | PASS | 56 paths, 65 routes |
| Alembic head inspection | PASS | One head: `e8f9a0b1c2d3` |
| Live Gemini behavior | NOT RUN | Prohibited by task |
| Live GitHub publication | NOT RUN | Prohibited by task |
| Heavy Docker language runners | BLOCKED/DEFERRED | Day 13 resource constraint retained |
| Authenticated browser at 1440/1024/768/390 | NOT RUN | No reachable authenticated browser fixture in this run |

The backend runs emitted existing Pydantic deprecation warnings and the GitHub
mock warning described above. Neither was counted as a pass/fail assertion.

## Remaining risks and required acceptance

1. A live but bounded Gemini verification still requires separate authorization
   and must not be inferred from mock-provider tests.
2. A safe GitHub sandbox/private test repository is required to accept actual
   remote publication and reconciliation behavior.
3. Java/Kotlin and other deferred real Docker runner checks remain pending under
   the existing Day 13 resource decision.
4. Authenticated browser acceptance for responsive, keyboard, loading, blocked,
   retry and historical workflow states remains pending.
5. Private Knowledge Base ingestion/reuse remains intentionally unavailable until
   the user approves a retention and deletion policy.

These items prevent a claim of full live end-to-end acceptance, but they do not
represent a reproduced D1 product regression.

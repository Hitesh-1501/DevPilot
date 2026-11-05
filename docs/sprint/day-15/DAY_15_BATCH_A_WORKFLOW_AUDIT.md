# Day 15 / Batch A — AI Workflow and Missing Feature Audit

Date: 2026-11-02

Branch: `codex/day-15-workflow-final-audit`

Reviewed baseline: `develop` at `e8eeb0c` (`Merge pull request #88 from Hitesh-1501/codex/day-14-private-repository-support`)

Verdict: **AUDIT COMPLETE — FIXES REQUIRED BEFORE FINAL PROJECT ACCEPTANCE**

## 1. Scope and safety

This was an audit-only batch. The working tree was clean on `develop` before the
authorized audit branch was created. No application source, database migration,
dependency, provider configuration, security control, or runtime image was
changed. No live Gemini request, GitHub write, commit, push, merge, deployment,
or developer-database mutation occurred.

The source of truth was the active checkout, not historical completion prose or
screenshots. The review covered `AGENTS.md`, Day 1 planning documents, the project
vision, final requirements, architecture and quality/safety rules, and the Day
11–14 audit/acceptance records. Day 13 JVM/browser and Day 14 live-private-GitHub
items remain deferred verification; they are not reclassified as product defects.

## 2. Executive result

DevPilot has a substantial, security-conscious engineering workflow. Authentication,
repository/issue ownership, append-only analysis and plan versions, plan approval,
pinned source identity, repository understanding, task dependency checks, bounded
coding context, patch validation, deterministic impact analysis, opt-in isolated
testing, AI review/documentation, and separately approved publication are connected
and covered by persisted API tests.

It is not yet final-complete. Four P1 integration/recovery defects remain:

1. Coding proposal generation incorrectly requires GitHub write permission and a
   vacant future remote branch before publication approval.
2. A supported mixed workflow containing code tasks and reviewed inspection tasks
   can finish post-change validation but can never enter publication review.
3. `WorkflowRun.status = completed` and `completed_at` mean “coding proposals
   complete”, while downstream validation and publication are still pending or may
   fail. Reports therefore measure only a partial lifecycle.
4. Long AI/testing stages run synchronously while holding the workflow row lock and
   HTTP request. There is no durable job/lease boundary for restart-safe cancellation
   or recovery after process/request interruption.

No new P0 authorization, ownership, source-integrity, approval-bypass, or
cross-account disclosure defect was reproduced.

Confirmed gap totals: **P0 0 · P1 4 · P2 9 · P3 2**. The detailed evidence,
fixes, tests, and acceptance criteria are in `DAY_15_REQUIREMENTS_GAP_MATRIX.md`.

## 3. End-to-end workflow trace

| Stage | Actual implementation | Persistence / visible evidence | Audit status |
|---|---|---|---|
| Authentication | GitHub identity OAuth, session/ownership dependencies, encrypted GitHub credentials | User, GitHub account, session and safe recovery UI | Implemented; Day 14 live private OAuth remains deferred |
| Repository | Account-owned repositories, explicit sync, configured source branch, private authorization controls | Repository/configuration rows and UI filters | Implemented |
| Issue | Account-scoped synchronized issues and detail routes | Issue rows, labels/comments where authorized | Implemented; live private issue acceptance deferred |
| AI Analysis | Append-only structured analysis, pinned source identity, provider authorization for private context | `issue_analyses`, history and safe failures | Implemented |
| Engineering Plan | Append-only plan versions, structured task/dependency validation, repository-backed path resolution | `engineering_plans`, task snapshot and plan history | Implemented; approval actor/time evidence is partial |
| Human plan approval | Current valid completed plan only; ownership enforced at API boundary | `approval_status` | Implemented gate; decision audit metadata missing |
| Repository Understanding | Bounded tree/ranking/file reads at the pinned SHA, verified evidence distinguished from inference | Saved under workflow context plus events | Implemented |
| Task Breakdown | Approved plan converted into dependency-ordered executable tasks; unresolved scope fails closed | Immutable task snapshot digest and task records | Implemented |
| Coordinator | Computes ready/waiting/blocked tasks from dependencies and persisted task records | Workflow task state and timeline events | Implemented |
| Coding Agent | Per-task claim, trusted originals, dependency proposal baseline, bounded context, validated unified patches | Task proposal, originals, digest, diagnostics and events | Partial: pre-publication write permission/branch coupling is a P1 defect |
| Impact Analysis | Deterministic changed-file evidence, saved repository relationships, supported dependency diffs, explicit limitations | `context.post_change.impact` and events | Implemented with limited manifest coverage |
| Testing Agent | Explicit opt-in; server-owned nine-language profiles; Docker isolation; truthful not-run/unavailable results | Saved command/image/cleanup evidence | Implemented; JVM and authenticated browser acceptance remain deferred |
| Review Agent | Structured evidence-linked AI review with bounded validated diffs and classified provider failures | `context.post_change.review`, failure/retry events | Implemented; live provider not exercised |
| Documentation Agent | Structured publication preview from proposal/impact/testing/review; not-run tests remain explicit | `context.post_change.documentation` | Implemented |
| Human publication approval | Separate human review, documentation draft, digest-bound approval, expiry and typed `PUBLISH` confirmation | Normalized review/draft/publication rows | Implemented |
| GitHub PR | Permission/protection/source/proposal rechecks, commit/PR idempotency and reconciliation | Publication row and PR evidence | Implemented with mocked GitHub; live write intentionally not run |
| Reports / History | Account-scoped database projections, filters, trends, workflow/task/event detail | Workflow/event/publication rows and report UI | Partial: lifecycle status/duration and publication activity are incomplete |
| Knowledge Base | No model, repository, service, API, UI, ingestion or retrieval path | None | Missing future-final feature |

## 4. State, binding and security assessment

### Verified strengths

- Workflow start binds repository, issue, exact approved plan version, pinned source
  branch/SHA, resolved task scope and a task snapshot digest.
- Coding rechecks ownership, plan/task identity, dependencies, authorized paths,
  trusted originals, dependent proposal baselines and patch applicability.
- Navigation never starts an agent; analysis, coding, testing and publication require
  explicit mutations with duplicate guards.
- Post-change execution consumes persisted validated proposals and reviewed findings;
  testing never executes arbitrary model/repository commands on the host.
- Publication is separately reviewed, documented, digest-bound, time-limited,
  permission-checked and explicitly confirmed. Private/public ownership and retry
  safety have persisted deterministic coverage.
- Historical events are append-only and failed attempts remain visible after a
  successful retry.

### Confirmed integrity/recovery weaknesses

- `WorkflowService.execute_task` calls
  `BranchManager.prepare_isolated_branch` before generation. That read-only-looking
  preflight nevertheless requires `push`/`maintain`/`admin` and rejects an existing
  future branch (`workflow_service.py:541`, `github/branches/fetcher.py:116-143`).
- Post-change explicitly accepts a reviewed inspection artifact instead of a code
  proposal (`workflow_service.py:774-783`), while publication rejects every task
  without `code_change` (`publication_service.py:161-176`).
- Coding completion writes terminal status/time (`workflow_service.py:674-680`),
  then post-change requires that terminal status and leaves it unchanged. Report
  duration is `completed_at - created_at` (`application_service.py:110-115`).
- Workflow start, task generation and post-change agents execute within request-bound
  service calls; task/post-change paths acquire `SELECT ... FOR UPDATE` before
  provider/runner work. Cancellation cannot preempt a request holding the same row.

## 5. Agent/orchestration assessment

The architecture document describes a LangGraph-coordinated multi-agent system, but
the compiled graph contains only approval gate, context load, Repository Analysis,
Task Breakdown and Coordinator nodes (`ai/graph/devpilot_graph.py:240-244`). Coding
and all downstream agents are invoked by `WorkflowService`; Issue Analysis and the
Engineering Planner are separate services. This split currently functions, but it
does not provide one durable, restartable orchestration boundary.

The Context Manager supplies repository/task/coordinator/coding/testing/review
slices, while Impact, Review and Documentation also assemble evidence directly in
the workflow service. Reporting is only an empty module stub
(`ai/reporting/main.py:1`). The Reports screen is a useful deterministic database
projection, not a Reporting Agent output. No Knowledge Base integration exists.

See `DAY_15_AGENT_INTEGRATION_MATRIX.md` for the per-agent contracts and transitions.

## 6. Verification evidence

| Check | Result | Evidence |
|---|---:|---|
| Focused persisted backend API/service suite | PASS | **124 passed**, 7 warnings, 81.70 s; disposable `devpilot_day15_audit_test` PostgreSQL and isolated Redis DB 15 |
| Frontend Node suite | PASS | **178 passed**, 0 failed |
| Frontend production build | PASS | 2,084 modules; existing >500 kB chunk advisory only |
| ESLint | PASS | No lint errors |
| Python compilation | PASS | `backend/app`, `ai`, `github` |
| Alembic heads | PASS | One head: `f3a4b5c6d7e8` |
| Git whitespace/status before documentation | PASS | Clean |
| Standalone AI suite | BLOCKED / INCOMPLETE | Checked-in `backend/.venv` lacks runnable `pytest`; system Python repeatedly stalls at the existing Windows async provider-timeout test after 24 progress markers. It was stopped; no partial pass count is claimed. Docker runner files were not executed. |
| Live AI/GitHub | NOT RUN | Prohibited for this audit |
| Authenticated browser matrix | NOT RUN | Day 13/14 deferred evidence carried forward; no source defect inferred |

The persisted suite covered issue analysis, plans, workflows, post-change results,
publication, private publication ownership, reports and repository contracts. The
two exact disposable containers were removed after the run. No Day 13 language
runner image was built or executed.

## 7. Deferred verification (not product defects)

- Java and Kotlin/JVM real Docker acceptance with approved immutable images.
- Authenticated Testing Agent and complete 1440/1024/768/390 browser acceptance.
- Full real nine-language mixed-workflow aggregation.
- Live private OAuth/repository/issue/source read with a named disposable account.
- Real private branch/commit/PR, only under a separate repository-specific write
  authorization.
- Product/privacy decision for private-artifact retention after access revocation.

## 8. Final Batch A verdict

**PASS for audit execution; FAIL for final product completion.** DevPilot's security
boundaries and most workflow capabilities are implemented and deterministic tests
pass, but the four P1 defects must be resolved before unconditional workflow
acceptance. Reporting/knowledge and the other P2 gaps remain explicit final-scope
work. No Batch B implementation was started.


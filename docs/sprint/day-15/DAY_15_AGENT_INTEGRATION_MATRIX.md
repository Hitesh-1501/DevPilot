# Day 15 Agent Integration Matrix

Date: 2026-11-02

Scope: active-checkout call paths, persisted contracts and user-visible results.

## Orchestration topology

The current system is a hybrid, not one end-to-end LangGraph:

```text
Issue Analysis service -> Engineering Plan service -> human approval
    -> WorkflowService -> LangGraph [repository analysis -> task breakdown -> coordinator]
    -> WorkflowService per-task Coding / Inspection
    -> WorkflowService [impact -> optional isolated testing -> review -> documentation]
    -> PublicationService [human review -> draft -> approval -> GitHub commit/PR]
    -> ApplicationService report projections
    -> (no Knowledge Base)
```

This topology is functional where shown, but transitions are split across graph state,
workflow JSON, normalized publication tables, API handlers and frontend derivation.

## Agent-by-agent audit

| Component | Invocation and inputs | Output / persistence | Transition and recovery | Status |
|---|---|---|---|---|
| Issue Analyzer | Explicit analysis API; issue context; private-provider authorization where required | Append-only `IssueAnalysis`, pinned branch/SHA, model/error evidence | Retry creates/saves a generation record; no workflow graph node | Implemented, service-orchestrated |
| Engineering Planner | Explicit plan generation from latest completed analysis and repository tree/path evidence | Append-only `EngineeringPlan`, tasks, dependencies, review details, source identity | Current/latest validation and human approval gate | Implemented; approval audit evidence partial |
| Repository Understanding Agent | LangGraph node; bounded tree/ranked candidates/file excerpts at pinned SHA | `RepositoryUnderstanding` in workflow context plus events | Fails/degrades explicitly; precedes task breakdown | Implemented and graph-connected |
| Task Breakdown Agent | LangGraph node; exact approved tasks plus repository evidence/scope resolutions | Persisted executable tasks and task snapshot digest | Dependencies/cycles/scope validated; blocked tasks retained | Implemented and graph-connected |
| Coordinator Agent | LangGraph node and later service-derived eligibility | Ready task/current task/handoff plus events | Dependency completion unlocks tasks; duplicate claim uses row lock | Implemented; authority split between graph/service/UI |
| Context Manager | Builds bounded repository, task, coordinator, coding/testing/review slices | JSON-safe workflow snapshot/context | Pure, but not used as one shared boundary by all downstream agents | Partial integration |
| Coding Agent | Explicit per-task API; exact task, trusted originals, approved creates and dependency baselines | Validated `CodeChangeResult`, unified patch, digests, diagnostics, task events | Failed attempts retry; saved proposal prevents duplicate generation | Implemented with P1 premature write-permission/branch preflight |
| Repository Inspection path | Explicit non-code task execution, then explicit developer review | `findings_artifact` with review status/time | Clarification remains blocked; reviewed finding satisfies task/post-change | Implemented; incompatible with publication snapshot |
| Impact Analysis Agent | Explicit post-change handoff; all validated proposals plus saved repository relationships | Deterministic impact, changed files, components, manifests, risk/evidence/warnings | Saved and reused on downstream retry | Implemented with limited manifest parsers |
| Testing Agent | Same explicit handoff; trusted proposed-code workspace and server runtime profile; execution requires opt-in | Per-language plan/command/image/cleanup/result evidence or truthful not-run | Failed tests block publication; unavailable runner remains not-run | Implemented; deferred JVM/browser evidence remains pending |
| Review Agent | Validated diffs plus impact/testing evidence through structured LLM client | Findings/severity/recommendations/model evidence | Classified provider errors; retry preserves prior events | Implemented, service-orchestrated; live provider not tested |
| Documentation Agent | Proposal + impact + testing + review evidence through structured LLM client | Versioned preview payload inside `context.post_change` | Runs only after successful review; not-run tests disclosed | Implemented, service-orchestrated |
| Reporting Agent | No executable call path | `ai/reporting/main.py` is a stub | None | Missing |
| Reports projection | `ApplicationService` queries owned workflow rows | Run lists, status/trend counts and detail evidence | Read-only deterministic projection | Implemented, but not an agent and lifecycle metrics are partial |
| Knowledge retrieval | No component or invocation | None | None | Missing future-final component |
| Publication service (not an AI agent) | Exact run/proposal/source/testing/review/draft + separate approval | Normalized review, draft and publication rows; GitHub evidence | Expiry, idempotency, PR-only resume and reconciliation | Implemented; mixed inspection task incompatibility |

## State contract audit

| Contract | Evidence | Result |
|---|---|---|
| Plan -> run | Exact plan/repository/issue/source and task snapshot | Strong |
| Task -> Coding Agent | Task ID, dependencies, approved scope, trusted originals and proposal baselines | Strong |
| Coding -> downstream | At least one validated proposal; all other tasks must have code or reviewed findings | Strong |
| Impact -> Testing/Review | Saved deterministic evidence is reused | Strong |
| Testing -> Review/Publication | Pass/fail/not-run distinguished; failed blocks; not-run requires acknowledgement | Strong |
| Review -> Documentation | Documentation blocked until review success | Strong |
| Documentation -> publication | Human-edited draft binds proposal digest | Strong |
| Publication approval -> GitHub | Digest, source, permissions, expiry and explicit confirmation rechecked | Strong |
| Mixed inspection -> publication | Post-change accepts; publication rejects | **Broken** |
| Lifecycle terminal state | Coding completion overloads overall completion | **Broken** |
| Durable execution/restart | Request/transaction scoped, no attempt lease | **Missing** |
| Reporting -> Knowledge | No Reporting Agent or KB | **Missing** |

## Transition risks

1. `EXECUTED_STAGES` contains only Repository Analysis, Task Breakdown and
   Coordinator. Adding a class to `ai/agents` does not connect it to the graph.
2. Stage truth is split: backend enum has no blocked/cancelled values, workflow
   events can contain them, and frontend reconstructs the display state.
3. Long task/post-change calls hold a row lock across provider/runner execution.
4. Post-change results live as a versioned JSON blob, while publication state lives
   in normalized tables and does not append to the main activity stream.
5. The proposed branch is metadata only, but the frontend treats it as verified
   remote branch state.

## Recommended integration rule

Do not move authorization, path validation, approval or publication safety into an
LLM graph. Establish one deterministic persisted transition/attempt service as the
authority, then let LangGraph and individual agents execute bounded work under that
contract. Every transition should be idempotent, account-owned, exact-input-bound,
and recoverable after process interruption.


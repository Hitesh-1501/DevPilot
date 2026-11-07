# DevPilot AI Agents and Workflow Guide

## Viva summary

DevPilot uses a **hybrid orchestration model**. LangGraph prepares an approved
workflow through repository understanding, task breakdown, and coordination.
FastAPI services then own task execution, post-change stages, reporting,
knowledge, and publication. LLMs propose structured content; deterministic code
owns authorization, state transitions, validation, and external writes.

## Agent and service inventory

| Component | Type | Input | Output/persistence | Source |
|---|---|---|---|---|
| Issue Analyzer | LLM-driven | issue, optional comments, pinned source identity, selected knowledge | structured analysis row | `ai/agents/issue_analyzer/`, `issue_analysis_service.py` |
| Engineering Planner | LLM-driven + validator | completed analysis, repository paths | versioned plan/tasks | `ai/agents/engineering_planner/` |
| Repository Understanding | bounded AI/heuristic | approved plan, tree, candidate files at SHA | verified files, summary, relationships | `ai/agents/repository_analyzer/` |
| Task Breakdown | deterministic/structured | approved plan and repository evidence | executable tasks | `ai/agents/task_breakdown/` |
| Coordinator | deterministic | task graph/status | ordered ready/waiting/blocked state | `ai/agents/coordinator/` |
| Coding Agent | LLM-driven + strict validator | one eligible task, trusted originals, bounded context | validated proposal/unified patches | `ai/agents/coding_agent/` |
| Inspection path | deterministic review workflow | non-code task and repository evidence | reviewed findings/digest | task breakdown/workflow service |
| Impact Analyzer | deterministic bounded analysis | validated proposals and repository relationships/manifests | affected paths, dependency/risk evidence | `ai/agents/impact_analyzer/` |
| Testing Agent | deterministic runner selection/evidence | proposal workspace and approved runtime profile | commands, exit/output, status or `not_run` | `ai/agents/testing_agent/` |
| Review Agent | LLM-driven, evidence-linked | proposals, impact, testing | findings/severity/recommendations | `ai/agents/review_agent/` |
| Documentation Agent | LLM-driven + validated schema | proposal + impact/test/review evidence | unpublished publication title/body/limitations | `ai/documentation/`, workflow/publication services |
| Reporting | deterministic projection | saved run and downstream/publication evidence | versioned report artifact | `reporting_service.py` |
| Knowledge reuse | deterministic scoring/context | eligible report/issue knowledge | bounded candidates and citations | `knowledge_reuse_service.py` |

## Agent details

### Issue Analyzer

**Trigger:** explicit Analyze action. **Preconditions:** owned synchronized issue,
available repository, pinned branch/SHA, and private AI disclosure when required.
The service builds issue context and optional comments; selected knowledge is
untrusted supplemental text. Pydantic schemas require summary, possible cause,
severity, affected areas, recommendations, and bounded confidence. Results are
persisted append-only. Provider/schema failure is saved and shown; rerun creates
history. Short viva answer: *it converts issue evidence into a structured,
source-bound hypothesis, not a verified root cause.*

### Engineering Planner

**Trigger:** explicit generation/regeneration from a completed analysis. The
planner proposes approach, tasks, dependencies, risks, testing, and rollback.
Validation rejects duplicate IDs, missing/self/cyclic dependencies, invalid
categories, unsafe scope, and unresolved/ambiguous repository paths. Plans are
versioned; ordinary generation is idempotent, explicit regeneration appends.
Approval is a separate human record. Short answer: *the planner prepares a
reviewable contract; it cannot approve or execute its own plan.*

### Repository Understanding

This stage reads a bounded repository tree and candidate files at the pinned SHA.
It distinguishes repository evidence from AI findings. Limits are 5,000 tree
paths, 300 ranked paths, 12 candidate files, 40 KiB per fetched file, 6,000
characters per excerpt, and 40,000 total excerpt characters. Missing, binary,
oversized, or unverified paths cannot silently become authorized scope.

### Task Breakdown and Coordinator

Task Breakdown maps approved plan tasks to executable code or inspection tasks,
preserving dependencies, criteria, priority, category, and authorized files.
Coordinator computes eligibility from persisted statuses. It does not call an LLM
to decide authorization. A task is ready only when prerequisites and evidence are
satisfied. Counts for ready, waiting, blocked, executing, and completed are derived
from the same backend contract shown in the UI.

### Coding Agent

The Coding Agent receives exactly one claimed eligible task, the pinned revision,
trusted originals, dependency baselines, and approved file scope. It may propose
multiple approved files. Validation rejects comment-only/irrelevant changes,
unauthorized or protected paths, mismatched originals, inconsistent create/
modify/delete actions, invalid patches, duplicates, traversal, and unsupported
syntax. The backend reconstructs the unified diff from trusted original and
proposed full content. Local proposal generation requires read access; GitHub
write permission is checked only at publication. No remote branch is created
during coding.

### Inspection path

Requirements or analysis-only tasks do not generate fake source. They produce
findings/clarification evidence, are explicitly reviewed, and contribute their
identity/digest to mixed-workflow publication approval. Inspection-only workflows
cannot publish because publication requires at least one validated code proposal.

### Impact Analyzer

Impact consumes all validated changed files and repository-backed relationships.
It shows changed files separately from cross-file relationships. Supported
manifest comparison produces before/after dependency evidence; malformed or
unsupported manifests are labeled. A zero relationship count is valid when no
verified relationship matches and is not replaced by invented modules.

### Testing Agent

Testing uses approved, allowlisted runtime profiles in disposable containers when
available. It records environment, exact bounded commands, exit status, output,
coverage only when produced, and limitations. It never executes arbitrary
generated commands on the host. Without an approved runner it persists `not_run`
and recommendations; `not_run` is not a failure or pass. Historical seven-language
evidence exists, while Java/Kotlin JVM immutable runner completion is deferred.

### Review Agent

Review consumes saved proposal, impact, and testing evidence. It returns
structured findings linked to files, severity, rationale, and recommendation.
Provider failures are classified; only transient failures receive bounded retry.
Previous failed attempts remain Activity History while the latest saved status
drives the stage. Review failure blocks Documentation; retry does not discard
history.

### Documentation Agent

Documentation produces a publication draft from validated proposals and saved
Impact/Testing/Review evidence. It must state that tests were not run when that is
the truth and must not claim coverage or successful execution without evidence.
It runs only after prerequisites and does not publish.

### Reporting and Knowledge

Reporting is an architecture-backed deterministic service, not a free-form agent.
It creates versioned artifacts linked to run/source/evidence and includes failed,
pending, cancelled, and `not_run` outcomes. Knowledge ingestion accepts only
eligible human-reviewed terminal public evidence. Similarity uses normalized
title, labels, keywords, source/freshness and deterministic scoring; retrieval is
bounded/account-scoped and treated as untrusted. Private ingestion/reuse is
blocked pending policy approval.

## LangGraph boundary

```mermaid
flowchart LR
  AP[Approved plan] --> RU[Repository understanding]
  RU --> TB[Task breakdown]
  TB --> CO[Coordinator]
  CO --> PS[(Persisted run state)]
  PS --> WS[Workflow service]
  WS --> AT[Durable execution attempt]
  AT --> CI[Coding or inspection]
  CI --> PC[Post-change services]
  PC --> PUB[Human-controlled publication]
```

LangGraph is useful for deterministic preparation/state routing and typed shared
state. Direct service execution is used where durable transactions, leases,
idempotency, cancellation, GitHub permission checks, and explicit HTTP actions
matter. This combination avoids pretending a long provider call is one safe
database transaction.

## State and retry contract

Stages persist `pending`, `running`, `completed`, `blocked`, `failed`, or
`cancelled`. Testing additionally has truthful `not_run`. An execution attempt is
claimed and committed before external work, has owner/idempotency/lease metadata,
and is compared again before save. Cancellation or a newer attempt prevents a
late result from overwriting current state. Expired leases can be recovered under
bounded rules. Duplicate clicks receive the existing/current attempt rather than
starting uncontrolled work.

## Human checkpoints

1. Private AI disclosure where external processing applies.
2. Engineering plan approval before workflow execution.
3. Explicit task execution/retry actions; navigation is read-only.
4. Review of proposals/findings and test limitations.
5. Separate publication review and approval bound to current evidence.
6. Typed `PUBLISH` plus confirmation immediately before publication.

## Worked example (recorded project scenario)

The documented issue “Fix negative values in age conversion” used a Kotlin
`MainActivity.kt` proposal plus unit and instrumented test proposals. Repository
path resolution converted a unique basename to a verified full path only through
repository evidence; scope changes required review. Saved patches showed actual
added and removed lines. Impact derived changed-file evidence; testing could be
`not_run` when no disposable environment was configured. Review provider failures
were retained as history and blocked Documentation until a successful retry.

This is a documented workflow scenario, not a claim that Android compilation or
live GitHub publication succeeded.

## Failure explanations for viva

- **Gemini fails:** classify auth/quota/billing/rate/timeout/service errors, persist
  failure, allow safe explicit retry where eligible, never fabricate output.
- **Internet fails:** protected UI becomes noninteractive; session/local input is
  retained; `/auth/me` is revalidated on recovery; mutations are not replayed.
- **GitHub permission is revoked:** new reads/execution/publication fail closed;
  historical saved evidence remains readable to its owner.
- **Duplicate execution:** atomic attempt/idempotency logic rejects or returns the
  current operation.
- **Late result:** compare-and-save rejects cancelled/stale attempt output.
- **Ambiguous publish response:** save reconciliation-required state and inspect
  remote evidence before another write.


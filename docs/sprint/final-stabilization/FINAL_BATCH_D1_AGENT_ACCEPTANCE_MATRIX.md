# Final Stabilization Batch D1 - Agent Acceptance Matrix

## Status definitions

- **PASS**: deterministic contract and persisted behavior executed successfully.
- **PARTIAL**: implementation and deterministic coverage pass, but a required
  external/runtime acceptance remains unavailable or prohibited.
- **BLOCKED**: intentionally unavailable because of policy or environment.
- **FAIL**: a reproduced acceptance defect remains.

## Matrix

| Agent/component | Inputs and validation | Saved output and transitions | Executed verdict | Remaining acceptance |
| --- | --- | --- | --- | --- |
| Issue Analyzer | Account-owned issue, repository identity, provider schema, optional bounded reused knowledge | Versioned analysis; completed or persisted failure | PASS | Live Gemini call not run |
| Engineering Planner | Current analysis, source identity, validated reusable evidence | Versioned task graph; approval required; malformed output rejected | PASS | Live Gemini call not run |
| Repository Understanding | Approved plan, pinned branch/SHA, bounded repository tree and excerpts | Verified files/evidence or explicit missing/ambiguous state | PARTIAL | Live private/public GitHub read not run |
| Task Breakdown | Approved plan tasks, verified paths and dependency graph | Persisted executable/inspection tasks, readiness and blocked reasons | PASS | None for deterministic scope |
| Coordinator | Persisted task statuses, dependencies, cancellation and evidence | Next eligible task/handoff or blocked outcome | PASS | Multi-worker production load not run |
| Coding Agent | Exact approved task, trusted originals, source SHA, authorized files, prior validated proposals | Validated proposal, full proposed content, unified patch, diagnostics or failure | PARTIAL | Live Gemini generation not run |
| Inspection task path | Explicit inspection task and verified evidence | Reviewed finding and digest; no fabricated source file | PASS | None for deterministic scope |
| Impact Analysis | Validated proposal files, patches and repository/manifest evidence | Changed files, verified relationships, risks and unsupported/malformed labels | PASS | Language breadth beyond current parsers remains bounded by design |
| Testing Agent | Explicit execution request, supported profile, allowlisted isolated command and resource limits | Command evidence/results or truthful `not_run`/failed/cancelled state | PARTIAL | Heavy real Docker language runs deferred |
| Review Agent | Saved proposal, impact and testing evidence | Evidence-linked review or persisted provider/schema failure | PARTIAL | Live Gemini call not run |
| Documentation Agent | Proposal, impact, test and review evidence | Saved PR documentation preview with not-run tests/limitations preserved | PARTIAL | Live Gemini call not run |
| Reporting Agent | Saved lifecycle, coding, post-change and publication outcomes | Versioned, evidence-digested report including pending/failure/not-run truth | PASS | Authenticated browser display not run |
| Knowledge ingestion/reuse | Current report, reviewed terminal public outcome, ownership and policy checks | Idempotent provenance record and bounded account-scoped retrieval | PARTIAL | Private ingestion/reuse blocked pending policy approval |
| Publication service | Current snapshot, human review, draft, testing acknowledgement, exact approval digest | Approval/publishing/reconciliation/PR-created state and idempotent events | PARTIAL | Live GitHub write prohibited |

## Transition acceptance

The executed suites verified the following behavior:

- pending, running, completed, blocked, failed and cancelled states remain
  distinct;
- coding completion does not complete downstream validation or publication;
- failures remain in history while the latest saved attempt is authoritative;
- dependency completion unlocks only eligible tasks;
- duplicate and stale attempts cannot overwrite the current result;
- cancelled and late provider results cannot advance the workflow;
- stage navigation is read-only and does not start work;
- legacy lifecycle records remain readable through compatibility derivation;
- publication approval pending and PR published are distinct terminal milestones.

## Evidence quality acceptance

| Evidence rule | Verdict |
| --- | --- |
| AI output validated before persistence/use | PASS |
| Repository paths backed by pinned evidence | PASS |
| Original content trusted and diff recomputed/validated | PASS |
| Comment-only, unauthorized and protected-path changes rejected | PASS |
| Not-run tests never represented as passed | PASS |
| Review/documentation failure blocks dependent stages | PASS |
| Reports do not fabricate execution metrics | PASS |
| Reused knowledge labelled supplemental and bounded | PASS |
| Private knowledge disabled without policy approval | PASS |

## Overall agent verdict

There is no failing deterministic agent contract in this checkpoint. The agent
layer is **accepted for deterministic and persisted operation** and remains
**PARTIAL for live/provider/runtime acceptance** for the reasons recorded above.

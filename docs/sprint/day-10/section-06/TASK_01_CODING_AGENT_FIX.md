# Section 06, Task 1 — Coding Agent functional repair

Date: 15 October 2026 (Asia/Calcutta). Branch: `codex/day-10-ui-redesign`.
The working tree was clean at the start. This task changes execution, validation,
diagnostics and status mapping. No screen styling, Section 07 work, live provider
request, GitHub mutation, commit, push, merge or deployment was performed.

## Confirmed causes and saved evidence

Read-only PostgreSQL inspection found run `b9ccedc4-3a9f-4acc-8e92-850dbc44e7a6`
with overall `ready_for_execution`, Coding `pending`, T1 `completed`, and T2
`ready`. The previous Section 06.1 fix deliberately persisted Coding as pending
whenever any task remained; the stage rail displayed that enum directly. Code
Changes separately marked itself completed whenever any proposal existed.

T1 is **Clarify modern UI redesign requirements and wireframes**. Its saved
description requests clarification of what “modern” means, explicit acceptance
criteria and wireframes **before application changes**. Its synthetic expected
outcome is “Documentation updated to match the change.” The saved MainActivity.kt
patch adds 17 lines and removes 2. A local token comparison after excluding
comments found only a very small source-token difference (an import keyword),
not evidence of UI implementation. The stored task, rather than a missing Kotlin
capability alone, explains why source edits were the wrong output for this work.

The task-breakdown agent assigned every approved task to `coding_agent`, including
inspection and requirements gathering. Its old response schema required at
least one changed file. The prompt lacked a clarification outcome and explicit
requirement-to-change assessment. Completion depended on a structurally valid
patch, not an implementation adequacy check. The workflow API's own old success
fixture appended only a comment; that fixture now uses a real source change.

Historical run `0da60279-7821-4654-a652-9de8f0854d46` remains cancelled, with
zero saved errors and no saved Coding Agent proposal. Its original failed HTTP
response is still unavailable. The red banner described in the earlier report
was transient frontend mutation state; no exact provider or preflight cause can
be reconstructed from that record.

Historical run `4f1f2b87-d5b1-42f8-bace-2dd79cb05bd2` retains four errors,
including a provider 503 and earlier branch `Not Found` errors. It also retains
T1 `in_progress` under a failed Coding stage and `ready_for_execution` run.
That is a legacy inconsistent snapshot, not an actively running provider call.
The GitHub error alone does not establish whether access, repository identity,
or revision caused the historical 404. Current code prepares branch metadata
without creating a remote branch. No historical run was retried or rewritten.

## State transitions and frontend mapping

No new workflow, stage or task enum was introduced.

| Situation | Persisted/backend representation | Frontend meaning |
| --- | --- | --- |
| No task completed; an eligible task exists | Coding `pending`, run `ready_for_execution` | Ready |
| One of two tasks completed; another awaits dispatch | Coding `running`, run `ready_for_execution` | In Progress (1/2), with no active-request spinner or polling |
| A request is executing | Run `running`, task `in_progress` | Active Coding Agent request |
| Every required task produced an accepted proposal | Coding and run `completed` | Completed; proposal generation only |
| Actual execution/proposal rejection | Task and Coding `failed`, run `ready_for_execution` | Failed; retry only when the saved diagnostic allows it |
| Clarification/non-code work | Task `pending` plus a blocking diagnostic; no proposal | Clarification or repair required; revise the approved plan |
| Cancelled workflow | Run `cancelled`; saved task history retained | Cancelled takes precedence over historical errors and progress |

API reads normalize legacy aggregate Coding status from the saved tasks without
mutating historical records. An intermediate Coding stage has no finish time.
Code Changes shows **Proposals available (1/2)** while required work remains.
Completed/cancelled records suppress stale request errors. Polling follows actual
run execution rather than the aggregate “in progress” stage. Run eligibility
requires dependencies and the complete verified/approved file scope; one approved
create path cannot authorize unrelated unverified existing paths.

## Generation and acceptance changes

The approved task title/description are the acceptance basis; the planner has no
per-task structured acceptance-criteria field. New runtime expected outcomes
retain the approved description instead of inventing “tests passing” or a generic
success statement. The bounded reported issue body, pinned SHA, testing strategy
and verified source contents reach the Coding Agent prompt.

The backward-compatible structured result adds:

- `outcome`: `proposal` or `clarification_required`.
- `clarification_reason`: a bounded category, required for clarification.
- `requirement_evidence`: quoted approved task text, changed paths and an AI
  explanation. It is displayed as **awaiting human review**.

Clarification cannot contain file changes. New proposals must map every changed
path to approved task text. Clearly identified inspection/requirements-gathering
tasks, including tasks mislabeled as documentation, stop before GitHub/provider
requests. Obvious generic “Improve the UI” descriptions also stop for
specifications. For other ambiguity the model can return clarification. The
workflow does not yet have a non-code findings/completion contract: inspection
findings must be recorded and the approved plan revised into specific
implementation or documentation work. Blocking tasks remain incomplete and do
not unlock their dependencies.

Functional proposals cannot qualify through whitespace, comments, Python
docstrings or documentation-only files. The guard compares source structure or
tokens while preserving string literals and excluding supported comment forms.
Task intent, approved requirement references and actual source deltas are used
together; an extension alone is not proof of implementation. Explicit
documentation tasks can legitimately change comments or Markdown. Unsupported
content cannot silently qualify as verified functional work. Generated summaries
and assessments that claim tests passed before test execution are rejected.

These are minimum adequacy checks, **not semantic proof**. A model can still
produce incorrect or incomplete substantive code or a misleading assessment.
The existing human review and separate publication approval remain required.
Historical proposals without these new fields remain readable and are not
retroactively marked verified or invalidated.

## Failure persistence and patch integrity

Handled failures now save an allowlisted diagnostic on the exact task and event:
code, phase, retryability, blocking flag, and a safe numeric provider HTTP status
when available. Timeout, malformed structured output, provider busy/rate-limit/
authentication failures, baseline/task/patch mismatches, scope and repository
verification are distinguishable. Raw exception bodies, credentials and prompts
are not stored in these diagnostics. Selected pre-claim rejections (stale plan,
unverified scope, missing pinned SHA) are committed before the API returns its
error. Duplicate, ownership and terminal-run rejections cannot overwrite a
successful/cancelled task. Client-cleanup errors cannot erase a handled outcome.

Future handled diagnostics do not reconstruct missing historical responses.
Process termination before the transaction commits still requires operational
request/worker logs; no crash-recovery scheduler was added.

Trusted original contents, pinned SHA, file actions, scope and patch validation
remain enforced. Actual Git application in disposable fixture directories found
that old Delete patches emptied the file rather than deleting it. New Delete
patches use `+++ /dev/null` and Git removes the fixture file. For backward
compatibility the validator accepts only the exact old deletion-header form
derived from the same trusted original; tampered removals are rejected. New
generation rejects inconsistent AI patches and always emits the corrected form.
The earlier missing-final-newline fix remains intact. Created, modified, deleted,
multiple-hunk, context and newline patches are checked without executing contents.
Frontend parsing tests retain accurate old/new numbers and addition/removal counts.

## Files changed

| Area | Files |
| --- | --- |
| Coding contract and guards | `ai/agents/coding_agent/{main,schemas,validator,acceptance}.py` |
| Task/context/prompt | `ai/agents/task_breakdown/main.py`, `ai/memory/context_manager.py`, `ai/prompts/coding_agent.py` |
| Shared progress and safe provider failures | `ai/graph/state.py`, `ai/llm/{base,structured,gemini_client}.py` |
| Persistence/API | `backend/app/services/{workflow_service,coding_diagnostics}.py`, `backend/app/api/v1/workflows.py`, `backend/app/schemas/workflow.py` |
| Frontend functional mapping | `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`, `hooks/useWorkflows.ts`, `api/workflowApi.ts`, `pages/WorkflowPage.tsx`, `components/{WorkflowWorkspace,WorkflowCodeReview}.tsx` |
| Regression coverage | AI Coding Agent/context/validator/Git-round-trip tests; LLM structured/provider tests; workflow/publication API fixtures and tests; frontend state tests |
| Report | This file |

No dependency versions, database columns, migrations, routes or publication gates
changed. `httpx` was already an existing dependency. Optional contract fields use
the existing task/proposal JSON persistence. Tests use the previously repaired
ignored `backend/.venv-section-06-1` environment; no packages were installed here.

## Verification

| Check | Actual result |
| --- | --- |
| Full isolated AI suite | 193 passed, 4 skipped; includes five real Git patch-application cases |
| Workflow + publication API suite | 45 passed; deterministic providers/GitHub; guarded `_test` PostgreSQL and separate test Redis |
| Frontend state/diff tests | 16 passed |
| Frontend production build | Passed; existing Vite chunk-size advisory remains |
| ESLint | Passed |
| `git diff --check` | Passed; only working-copy LF/CRLF notices |

Initial sandbox attempts stalled async tests or failed to create pytest temp
directories. The same tests were rerun outside the sandbox; those setup failures
are not counted as passing tests. Four optional Docker integration cases remain
skipped in the isolated AI suite. No generated code was executed.

## Remaining limitations and next step

The exact failed request response for the cancelled historical run is absent.
Requirement ambiguity detection and source-delta checks are conservative guards,
not universal natural-language reasoning or a compiler for every language.
The existing post-coding review evaluates bounded model evidence and cannot
substitute for actual test execution and human acceptance review.

An explicitly authorized live Gemini run is still needed to establish actual
generated-code quality for a concrete, approved implementation task with usable
specifications. This repair did not spend credits or retry historical workflows.
Task 1 stops here; Task 2 and Section 07 have not begun.

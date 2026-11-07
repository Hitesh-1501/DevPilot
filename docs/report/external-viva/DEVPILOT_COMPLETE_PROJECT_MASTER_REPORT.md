# DevPilot Complete Project Master Report

## Document control

| Item | Value |
|---|---|
| Project | DevPilot - AI Engineering Execution Platform |
| Snapshot branch | `codex/external-viva-report` |
| Source commit | `28892899c5eedb2c48e02ebf0175593a854c00ae` |
| Snapshot date | 7 November 2026 (Asia/Calcutta) |
| Evidence priority | current source/tests, then authoritative architecture and acceptance records |
| Live external writes | not performed |

## 1. Executive summary

DevPilot is a final-year engineering project that coordinates repository-aware AI
assistance around a persisted software-engineering workflow. It is not a chatbot
that immediately writes code. It connects an authorized GitHub repository and
issue to structured analysis, a versioned engineering plan, human approval,
bounded repository understanding, dependency-aware tasks, reviewable code
proposals or inspection findings, post-change evidence, documentation, reporting,
and separately approved publication.

The central idea is **plan before code, validate before trust, and require a human
decision before external change**. Authorization, ownership, source revision,
task scope, approval digests, and publication decisions are enforced by backend
services rather than delegated to an LLM.

## 2. Problem, motivation, and vision

### Problem statement

Many AI coding tools optimize the moment of code generation but leave developers
to manually assemble repository context, evaluate issue evidence, plan dependent
work, validate proposed files, interpret tests, document decisions, and control
publication. Context becomes fragmented and plausible output can be mistaken for
verified engineering evidence.

### Proposed solution

DevPilot consolidates these activities into one account-scoped, evidence-linked
workflow. Specialized agents produce structured proposals; deterministic services
validate paths, state transitions, permissions, and evidence; PostgreSQL persists
the authoritative history; Redis supports short-lived coordination such as OAuth;
and the React UI exposes current, failed, blocked, cancelled, and historical
states without starting work merely because a screen was opened.

### Objectives and intended users

- Assist developers, student teams, and small engineering teams with repeatable
  issue-to-change workflows.
- Preserve traceability from issue and source SHA to plan, task, proposal, review,
  report, and eligible knowledge.
- Keep generated content reviewable and bounded to approved files.
- Preserve separate human plan and publication decisions.
- Demonstrate responsible multi-agent engineering in an academic project.

### Vision versus implementation

The original vision describes a complete engineering execution platform. The
current repository implements the major deterministic and persisted workflow,
but some acceptance remains outside the verified boundary: live Gemini calls,
live GitHub publication, full authenticated browser coverage, two heavy JVM
runner profiles, private knowledge retention, and production deployment.

## 3. Scope and differentiators

DevPilot's differentiators are repository evidence, pinned source identity,
versioned plans, bounded contexts, durable execution attempts, explicit human
approvals, truthful test states, and reconciliation of uncertain remote writes.
It does not auto-merge, auto-publish on completion, execute arbitrary generated
host commands, or treat model suggestions as repository facts.

Practical use cases include analyzing synchronized issues, preparing an
engineering plan, reviewing a scoped Kotlin/TypeScript/Python proposal, recording
that tests were unavailable rather than claiming success, generating a report,
and retrieving reviewed public-repository solution knowledge as optional,
untrusted context.

## 4. Implemented feature matrix

| Capability | Frontend | Backend/AI | Persistence | Status / limitation |
|---|---|---|---|---|
| GitHub authentication | login, callback, protected shell | auth/session/OAuth services | users, sessions, GitHub accounts | IMPLEMENTED; final live OAuth acceptance not rerun |
| Repository discovery | search/list/detail/configuration | GitHub router, sync/config services | repositories, configuration | VERIFIED AUTOMATED; live private/org behavior pending |
| Issues | list/detail/comments/sync | issue router/services | issues | VERIFIED AUTOMATED; comments are live best-effort context |
| Issue analysis | analysis history and evidence UI | Issue Analyzer + service | issue analyses | VERIFIED AUTOMATED with mock provider; live Gemini NOT RUN |
| Engineering plan | versions, review, approve/reject | Planner + validation + decision service | plans and immutable decisions | VERIFIED AUTOMATED |
| Workflow preparation | workspace/timeline | LangGraph repository/task/coordinator boundary | run context/events | VERIFIED AUTOMATED |
| Coding/inspection | task actions and diff browser | Coding Agent, inspection review, validators | task outcomes in run context | VERIFIED AUTOMATED; generated code not host-executed |
| Post-change | impact/testing/review/docs panels | deterministic/agent services | post-change evidence | VERIFIED AUTOMATED; unavailable runner remains `not_run` |
| Publication | review, documentation, PUBLISH confirmation | publication service and GitHub boundary | review, draft, publication records | VERIFIED AUTOMATED with mocks; live write NOT RUN |
| Reports | list/detail/artifact generation | reporting service | versioned report artifacts | VERIFIED AUTOMATED |
| Knowledge Base | search/detail/similar solution selection | bounded deterministic reuse | solution knowledge | public reviewed evidence only; private policy BLOCKED |
| Application states | offline/session/error/loading UI | typed API errors and session checks | account caches cleared on identity change | source/automated PASS; final rendered browser matrix BLOCKED |

## 5. End-to-end workflow

1. **Authenticate:** GitHub OAuth establishes a DevPilot session; private access is
   an explicit separate authorization.
2. **Select repository and issue:** owned synchronized records are chosen; source
   identity is resolved from the configured branch.
3. **Analyze:** the user explicitly starts Issue Analyzer. The result is structured,
   source-pinned, persisted, and may use up to three selected reviewed solutions.
4. **Plan:** Engineering Planner creates an append-only plan version. Validation
   rejects invalid task graphs and unsafe or unresolved scope.
5. **Approve plan:** a human decision binds actor, plan/source/task digest, time,
   and optional rationale. An unapproved or stale plan cannot start coding.
6. **Prepare workflow:** LangGraph performs repository understanding, task
   breakdown, and coordination. Visiting the workspace does not execute an agent.
7. **Execute tasks:** eligible tasks are claimed using durable attempts and leases.
   Coding uses trusted originals and authorized paths; inspection tasks save
   findings. Dependencies and cancellation are enforced.
8. **Validate changes:** the backend reconstructs unified diffs from trusted
   baselines and proposed contents. Invalid, irrelevant, protected, or inconsistent
   changes fail closed.
9. **Post-change:** impact, controlled testing, review, and documentation consume
   persisted proposal evidence. Missing execution capability is saved as `not_run`.
10. **Approve publication:** a separate human review binds the current evidence.
    The user must type `PUBLISH` and confirm. Permissions and source/proposal
    identity are rechecked before any remote mutation.
11. **Publish/reconcile:** mocked tests cover commit/PR idempotency and uncertain
    outcome reconciliation. No live PR was created for this documentation task.
12. **Report and knowledge:** versioned reports reflect terminal evidence. Only
    eligible human-reviewed public evidence can enter the Knowledge Base.

## 6. Architecture summary

```mermaid
flowchart LR
  U[React user interface] --> A[FastAPI routers]
  A --> S[Services and authorization]
  S --> R[Repositories / SQLAlchemy]
  R --> P[(PostgreSQL)]
  S --> D[(Redis)]
  S --> G[LangGraph preparation]
  G --> RA[Repository understanding]
  RA --> TB[Task breakdown]
  TB --> C[Coordinator]
  S --> E[Durable task attempts]
  E --> CA[Coding or inspection]
  CA --> PC[Impact / testing / review / docs]
  S --> GH[GitHub client]
  S --> L[LLM client / Gemini or deterministic mock]
```

The system is hybrid: LangGraph prepares the pre-coding state; FastAPI services
own coding, post-change execution, reports, knowledge, and publication. This is
important in a viva because describing the entire application as one LangGraph
pipeline would be inaccurate.

## 7. Frontend architecture

`frontend/src/app/App.tsx` defines public, onboarding, and protected routes. Pages
are lazy-loaded. One `ProtectedAppShell` owns the application layout, session and
connectivity gate, preventing repeated full-page validation during navigation.
React Router handles URLs; TanStack Query owns server state; Zustand stores
authentication and local account state; Axios clients classify offline, timeout,
401, 403, 402, 429, and server failures. Shared design tokens implement the dark
theme, focus visibility, responsive layout, and reduced motion.

The source defines **26 route patterns backed by 23 unique page components** when
the three repository-detail variants are counted separately. Workflow stages
such as testing and review are views inside the workflow route, not independent
top-level routes.

## 8. Backend architecture

The backend follows API Router -> Service -> Repository -> SQLAlchemy ->
PostgreSQL. FastAPI dependencies provide the authenticated user and database
session. Services own domain rules and transactions; repositories own bounded
queries. Pydantic schemas validate request/response contracts. Application errors
carry safe codes and messages, while provider/private content is sanitized.

Recorded OpenAPI evidence at the final D1 audit reported 56 paths and 65 route
operations. Important groups are `/auth`, `/github`, repository issues/analysis/
plans, `/workflows`, publication lifecycle, `/reports`, `/knowledge`,
notifications, settings, dashboard, profile analytics, and health.

## 9. AI and deterministic components

LLM-driven components include Issue Analyzer, Engineering Planner, Coding Agent,
Review Agent, and documentation generation where configured. Repository
understanding, task eligibility, impact manifest comparison, patch validation,
workflow lifecycle, report provenance, and similarity scoring include
deterministic logic. Automated tests use deterministic provider fixtures.

Every LLM result is treated as untrusted: structured schemas, semantic
validators, path normalization, task identity, source evidence, protected-path
rules, and trusted diff reconstruction apply before persistence or publication.

## 10. Persistence design

Major entities are users, user sessions, GitHub accounts, repositories, project
configurations, issues, private AI authorizations, issue analyses, engineering
plans and decisions, workflow runs/attempts/events, workflow review decisions,
documentation drafts, publications, report artifacts, solution knowledge,
notifications, and profile analytics snapshots.

PostgreSQL provides relational ownership, transactions, JSONB evidence, indexes,
and migration history. Redis stores short-lived OAuth/handoff and coordination
data; it is not the authoritative workflow database. Twenty-three Alembic revision
files are present; the recorded final head is `e8f9a0b1c2d3`.

## 11. Security and responsible AI

- API authorization checks ownership; hiding UI controls is not authorization.
- GitHub credentials use AES-GCM key-ring encryption and explicit scope paths.
- Source branch and SHA are pinned across analysis, plan, run, and publication.
- Approved file scope, normalized paths, protected names, and trusted originals
  constrain coding.
- Plan approval and publication approval are distinct immutable decisions.
- Publication requires current evidence, permission revalidation, typed
  `PUBLISH`, confirmation, idempotency, and remote-outcome reconciliation.
- Execution attempts prevent duplicate workers and late-result overwrite.
- Private repository data requires disclosure authorization for external AI.
- Private Knowledge Base ingestion/reuse remains disabled until policy approval.
- Generated commands are allowed only through defined controlled runners; they
  are never executed arbitrarily on the host.

## 12. UI and error states

The application models loading, empty, success, running, completed, failed,
blocked, cancelled, timeout, offline, reconnecting, unauthorized, forbidden,
provider-unavailable, rate-limit, and uncertain-publication states. Safe GETs may
be retried explicitly or according to bounded query policy. Workflow, AI,
GitHub-write, and publication mutations are not automatically replayed after an
ambiguous network result.

The connectivity gate combines browser signals with backend reachability. On
reconnection it revalidates `/auth/me` before restoring protected interaction,
while retaining temporary authentication and unsaved local state.

## 13. Major engineering decisions and fixes

| Problem | Root cause and correction | Evidence status |
|---|---|---|
| Knowledge page skeleton never ended | shared timeout/interceptor interference and stale-response lifecycle; independent abort/timeout and explicit empty/error/timeout states | automated PASS; final browser matrix pending |
| Repeated connection loading | every leaf route mounted a protected shell; replaced with one nested protected shell and in-shell lazy fallback | hotfix: 15 focused and 201 full frontend tests PASS |
| Dashboard cold-load styling corruption | duplicate/global lazy route CSS ownership; styles isolated and duplicate definition removed | hotfix automated PASS |
| Offline gate false behavior | navigator signal alone was insufficient; backend reachability and `/auth/me` recovery were integrated | automated evidence; authenticated live browser pending |
| Unsafe mutation replay | generic retry behavior could duplicate uncertain writes; mutations require explicit recovery/reconciliation | persisted regression PASS |
| Repository search | unbounded/stale and inconsistent focus behavior; shared bounded suggestions, cancellation, keyboard controls and dark focus styles | automated PASS; final rendered review pending |
| Report correctness | coding completion was previously conflated with workflow success; lifecycle milestones and report projections were separated | persisted/reporting tests PASS |
| Coding permission boundary | local proposals incorrectly depended on remote write capability; read access now permits local proposal while publication rechecks write permission | persisted security tests PASS |
| Mixed task publication | inspection tasks blocked otherwise valid code publication; reviewed finding digests now bind approval while only code files publish | automated PASS |
| Production configuration | unsafe defaults/test-only credential assumptions; fail-closed production validation and documented key configuration | 9 focused tests PASS |
| Initial bundle | eager page imports; route-level lazy loading reduced recorded initial JS to 353.80 kB | measured build evidence |

## 14. Performance and quality

Measured D3 build evidence reports 2,096 transformed modules and a 353.80 kB
initial JavaScript chunk after route-level splitting. Repository suggestions are
bounded and stale requests are cancelled. Lists use pagination/bounds. Repository
understanding enforces 5,000 tree paths, 300 ranked paths, 12 candidate files,
40 KiB per file, 6,000 characters per excerpt, and 40,000 excerpt characters.
Execution leases and polling avoid long database locks during providers/runners.

These are measured build/test or source-enforced bounds, not production latency
benchmarks. No production load test is claimed.

## 15. Testing and verification ledger

Do not add overlapping suite counts. The following are separate recorded runs:

| Evidence | Result |
|---|---|
| Latest UI regression hotfix focused tests | PASS - 15 |
| Latest UI regression hotfix full frontend suite | PASS - 201, 0 failed |
| Hotfix production build | PASS - 10.62 s |
| Hotfix ESLint | PASS - 0 errors |
| D3 deterministic backend/API/AI suite | PASS - 766, 24 skipped, 19 deselected |
| D3 frontend suite | PASS - 198 |
| D3 production build | PASS - 2,096 modules, initial JS 353.80 kB |
| D3 Python compilation | PASS |
| D3 Alembic heads | PASS - one head `e8f9a0b1c2d3` |
| Days 16-18 focused persisted knowledge suite | PASS - 25 |
| Live Gemini | NOT RUN |
| Live GitHub publication | NOT RUN |
| Authenticated 1440/1024/768/390 acceptance | BLOCKED in final audit |
| Seven-language Docker evidence | historical PASS |
| Java/Kotlin JVM immutable runner acceptance | DEFERRED |
| Python advisory scan | BLOCKED - `pip-audit` unavailable |

## 16. Current limitations and future scope

**Unverified implementation:** live OAuth/private organization policies, live
Gemini, live GitHub publication/reconciliation, authenticated multi-viewport and
assistive-technology browser acceptance, and production deployment.

**Intentional restrictions:** private knowledge ingestion/reuse, automatic
publication, arbitrary host execution, and permission escalation.

**Deferred infrastructure:** Java/Kotlin JVM immutable images and a full mixed
nine-language runner workflow on the 8 GB development machine.

**Incomplete operational capability:** `/api/v1/health` is liveness only and does
not prove PostgreSQL/Redis readiness; the Python vulnerability database scan is
not available.

## 17. Academic significance

The project demonstrates layered web architecture, relational persistence,
asynchronous integration, multi-agent orchestration, responsible AI, secure OAuth,
human-in-the-loop controls, concurrency/idempotency, evidence provenance, UI state
design, and disciplined verification. Its educational value is the integration
of these concerns into one auditable system, including the honest treatment of
what remains unverified.

## 18. Key source map

| Area | Primary source |
|---|---|
| Routes and shell | `frontend/src/app/App.tsx`, `frontend/src/routes/ProtectedRoute.tsx` |
| Workflow UI | `frontend/src/features/workflow/` |
| API composition | `backend/app/api/router.py`, `backend/app/api/v1/` |
| Workflow service | `backend/app/services/workflow_service.py`, `workflow_lifecycle.py` |
| Publication | `backend/app/services/publication_service.py` |
| Reports/knowledge | `backend/app/services/reporting_service.py`, `knowledge_reuse_service.py` |
| AI agents | `ai/agents/` |
| State graph | `ai/graph/devpilot_graph.py`, `ai/graph/state.py` |
| Models/migrations | `backend/app/models/`, `backend/alembic/versions/` |
| GitHub clients | `github/`, `backend/app/services/github_account_client_service.py` |
| Current screenshots | `docs/assets/screenshots/current/` |


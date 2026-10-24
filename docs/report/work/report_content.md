# 1 Introduction

DevPilot is an AI Engineering Execution Platform that connects a developer's GitHub issue to analysis, an engineering plan, controlled task execution and reviewable code proposals. The project concentrates on the transitions between these activities. A generated answer becomes useful engineering work only when its repository context, intended scope, review status and publication destination can be established. DevPilot therefore persists intermediate records and keeps human decisions separate from model suggestions.

The implemented system is a React and TypeScript application backed by FastAPI, PostgreSQL and Redis. LangGraph coordinates repository understanding, task breakdown and handoff, while specialized agents use a provider-independent LLMClient. Gemini is the configured real-provider integration; deterministic substitutes support development and tests. Later services validate code proposals, record impact/testing/review/documentation results and enforce a distinct GitHub publication approval.

## 1.1 Background and Motivation

Issue-driven software maintenance requires more than writing a function. A developer first interprets a problem, locates affected files, chooses an approach, orders dependent tasks and establishes acceptance conditions. Implementation must then be reviewed against the original repository state. Testing results and publication decisions must refer to that same proposal. These steps are often scattered across issue trackers, editors, chats and pull requests, making the evidence behind a change difficult to reconstruct.

Large language models can assist with explanation and source transformation, but an attractive explanation does not establish correctness. Repository-scale issue resolution is sufficiently difficult to motivate dedicated evaluations such as SWE-bench [1]. A practical academic project must therefore address authorization, file provenance and failure states alongside the AI interaction. DevPilot's motivation is to make these boundaries visible and enforceable rather than to replace developer accountability.

The system is intended for student developers, individual maintainers and small development teams that work through GitHub issues. It supports a developer-centered workflow: inspect the issue, review the plan, choose eligible task actions, inspect the patch and decide whether to publish. It does not require the user to treat an AI self-assessment as measured confidence or an unexecuted test recommendation as a passing result.

## 1.2 Problem Definition

The project addresses the absence of a single controlled record connecting issue interpretation, approved planning, repository evidence, proposed source changes and publication authorization. Without this connection, an AI tool may work from stale files, modify unrelated paths, claim success after generating comments, or publish a different proposal from the one a developer reviewed. A network interruption can also leave uncertainty about whether a remote commit or pull request was created.

DevPilot formulates the problem as an engineering lifecycle with explicit preconditions and persisted outcomes. Every protected operation must belong to the authenticated account's repository. Coding requires a current completed and approved plan, satisfied dependencies, an authorized file scope and a pinned source revision. Publication requires a later human decision bound to the proposal digest and documentation version. Failure and cancellation preserve evidence rather than erasing the history of an attempted action.

The desired outcome is a demonstrable issue-to-proposal and guarded issue-to-PR path. It is not a claim that arbitrary issues can be solved autonomously. In particular, incomplete requirements, unsupported testing environments and insufficient repository evidence are legitimate blocking outcomes. A platform that honestly requests clarification is more useful than one that generates an unrelated nonempty patch to appear successful.

## 1.3 Scope and Objective

The primary objective is to maintain traceability from a synchronized GitHub issue through approved tasks and persisted proposals. Supporting objectives are reliable authentication, normal repository navigation independent of onboarding, structured AI responses, dependency-aware dispatch, trusted baseline comparison, reviewable diffs, durable history and separate publication control. These objectives are evaluated using source inspection, deterministic automated tests, saved application behavior and a documented limited live-publication demonstration.

@TABLE Scope and implementation boundaries
Area | Included in the current project | Boundary
Identity and repositories | GitHub OAuth, sessions, ownership, sync and configuration | Access depends on actual account permissions
Analysis and planning | Structured saved versions, task dependencies and plan decisions | Suggestions do not establish repository facts
Task preparation | Pinned evidence, inspection findings, coding proposals and diffs | Missing specifications block implementation
Validation and publication | Impact, test recommendations, review, drafts, final approval and PR service | No automatic merge or deployment
Future capability | Knowledge retention and broader autonomous execution | Not presented as implemented
@END

The scope in Table 1.1 excludes training a new foundation model, implementing a new version-control system or supplying an unrestricted remote execution platform. The project integrates existing services through a controlled application architecture. It also excludes a proven general Kotlin/Android test runner and measured productivity or accuracy improvements. These limitations are revisited in the results and conclusion chapters.

## 1.4 Organization of Report

Chapter 2 reviews research on repository-level code assistance, reasoning/action systems and multi-agent software development. Chapter 3 documents feasibility, risk, scheduling and resource estimation. Chapter 4 specifies requirements and presents architecture, data flows, UML and database design. Chapter 5 explains actual algorithms and implementation modules. Chapter 6 distinguishes automated evidence from manual observations and unexecuted tests. Chapter 7 discusses screenshots and the recorded publication demonstration. Chapter 8 concludes with achieved capabilities and remaining work.

## 1.5 Selection of Life Cycle Model

An iterative, incremental model was selected because DevPilot extends an existing application and combines ordinary application behavior with uncertain AI output. Each increment introduces a coherent vertical flow, preserves earlier working behavior and adds tests for the relevant authorization and failure conditions. The completion sprint includes auditing, repository navigation, planning correction, workflow integration, publication reliability and visual refinement. Its numbered days are work slots, not an unconditional promise that every target requirement can fit into ten calendar days.

The development model also separates implementation from acceptance. Build and type checks establish that the frontend can compile; they do not prove that an authenticated screen matches the target design. Structured-response validation establishes response shape; it does not prove a correct implementation. Explicit review gates and evidence records reduce the chance that one kind of success is incorrectly substituted for another.

## 1.6 Summary

DevPilot's contribution is the integration of AI assistance with durable engineering state and developer control. Its quality depends on the consistency of approvals, scope, source revisions and publication records. The remaining chapters explain how those controls are implemented and which outcomes have actually been verified.

# 2 Literature Review

The literature review examines methods relevant to DevPilot's engineering lifecycle rather than treating all AI coding systems as equivalent. The selected papers provide primary accounts of evaluation, interaction and agent collaboration. Official framework and GitHub documentation explain the platform interfaces used by the implementation. No performance result from these publications is attributed to DevPilot.

## 2.1 Repository Level Software Engineering Evaluation

Jimenez et al. introduce SWE-bench, an evaluation based on real GitHub issues paired with repository changes [1]. Its central relevance is that resolving an issue requires reasoning about an existing codebase and coordinating edits, not merely completing an isolated code fragment. DevPilot adopts that distinction when it pins source revisions and derives patches from fetched originals. The project has not been evaluated on SWE-bench and does not report a benchmark success rate.

This distinction affects acceptance design. A generated file may be syntactically plausible yet fail to address the reported behavior. DevPilot therefore records structural validation and implementation acceptance separately. The academic value of the system lies in making the evidence and decision process explicit; a future benchmark study would require a controlled task set, reproducible environments and independently assessed outcomes.

## 2.2 Agent Computer Interfaces

Yang et al. describe SWE-agent and examine the interface through which an agent explores repositories, edits files and interacts with an execution environment [2]. The work motivates careful tool boundaries and the quality of contextual feedback. DevPilot implements a more constrained interaction pattern: bounded source reads, structured proposals, application-controlled validators and human-triggered actions. It does not expose an unrestricted terminal to generated instructions.

The comparison highlights an important design trade-off. Rich interaction can help an agent investigate unfamiliar code, but it also increases the consequences of unsafe tool use. DevPilot limits the material supplied to the model and performs GitHub operations through backend services. General interactive program execution remains outside the verified demonstration scope.

## 2.3 Reasoning and Acting

ReAct interleaves reasoning and task-specific actions so that an agent can gather additional information and revise its approach [3]. Its relevance to DevPilot is the separation between an inference and an observation obtained through a tool. DevPilot's reported issue text, saved AI analysis and fetched repository content are different evidence classes. A path named by the planner is not treated as proof that the file exists.

DevPilot does not claim to reproduce the ReAct experimental setup. Its orchestration uses explicit graph state and typed service contracts. The transferable principle is that actions should produce inspectable evidence and that subsequent decisions should remain constrained by what was actually observed.

## 2.4 Multi Agent Software Development

MetaGPT assigns specialized roles and organizes collaboration through standardized procedures and intermediate artifacts [4]. ChatDev investigates communication among specialized agents across software-development activities [5]. Both support the idea that software engineering assistance can be divided into planning, implementation and review responsibilities. DevPilot similarly defines specialized agents but adds application-enforced ownership, persisted plan decisions and a separate publication intent.

Agent separation alone does not prevent cascading errors. One agent may repeat an unsupported assumption from an earlier stage. DevPilot addresses this by validating schemas, keeping file suggestions unverified until repository inspection and requiring human review for ambiguous inspection findings. AI review remains advisory; it is not a substitute for a security scanner or executable test evidence.

@TABLE Comparison of relevant approaches
Approach | Main emphasis | Relevance and DevPilot distinction
SWE-bench [1] | Repository-level issue evaluation | Motivates real baselines; DevPilot has no benchmark score
SWE-agent [2] | Agent-computer interaction | DevPilot uses bounded application-controlled tools
ReAct [3] | Reasoning interleaved with actions | Motivates distinguishing inference from fetched evidence
MetaGPT [4] | Role procedures and intermediate artifacts | DevPilot persists task/approval/publication state
ChatDev [5] | Communication among development agents | DevPilot adds backend authorization and explicit gates
@END

## 2.5 Framework and Platform Foundations

GitHub's OAuth documentation describes the authorization-code flow used to obtain account authorization [6]. DevPilot applies it through expiring state, a validated callback, server-side exchange and a one-time frontend handoff. GitHub's Git database API provides the objects used for controlled publication [7]. DevPilot checks the pinned base, isolated branch and authorized contents before creating those objects.

FastAPI supplies request routing and typed request/response integration [8]. LangGraph provides a graph-oriented orchestration foundation [9]. SQLAlchemy maps durable entities and relationships [10], while PostgreSQL JSON support is suited to versioned structured artifacts that accompany normalized ownership records [11]. Redis supports expiring temporary authentication data [12]. These technologies are integration foundations, not evidence that every feature in their documentation is used by DevPilot.

## 2.6 Identified Technical Gap

The reviewed approaches show strong interest in generation, agent interaction and collaboration. DevPilot focuses on a narrower application gap: maintaining an accountable boundary between a model's suggestion and an authorized repository mutation. This includes resolving whether a task is actually an implementation task, preserving the exact approved plan, keeping tests honestly marked not run, and binding the final publication action to the reviewed content.

The project does not claim that this gap is absent from every commercial product or research prototype. Instead, it defines an explicit engineering problem and demonstrates an implementation within a final-year project. A valid evaluation asks whether the supported lifecycle enforces its own contracts, including negative cases, rather than whether the interface merely displays the expected agent names.

## 2.7 Summary

The literature supports repository-aware assistance, useful intermediate artifacts and careful interaction design. DevPilot applies those ideas through structured state, bounded context and approval gates. Its evaluation remains distinct from the external papers' datasets and measured results.

# 3 Project Planning and Management

Planning was organized around the existing application's actual state. The initial sprint audit found functioning authentication, repository configuration, issue synchronization, analysis and planning, while later coding work required integration and safety review. This baseline prevented the team from treating every historical completion document as proof of current checkout functionality. The final implementation was extended incrementally and checked against explicit scope and evidence.

## 3.1 Feasibility Study and Risk analysis

Technical feasibility rests on well-defined integration points. React communicates with FastAPI through authenticated REST calls; application services delegate persistence to repositories; SQLAlchemy and Alembic maintain PostgreSQL records. LangGraph and LLMClient isolate orchestration from provider SDK behavior. GitHub APIs provide identity, repository contents and publication operations. The principal difficulty is keeping these independently failing systems consistent, not designing a new database or model-training pipeline.

Operational feasibility is conditional on developer oversight. The user must review the generated plan, choose task actions and inspect the proposal before publication. The interface must explain errors and blocked states without forcing the developer to interpret raw provider responses. A cancelled workflow remains an inspectable record. Reusing saved history avoids unnecessary provider calls and helps a demonstrator explain how a result was obtained.

Economic feasibility is assessed qualitatively because expenditure records and contracted API budgets were not supplied. Local development uses the established machine and software stack; provider and hosting expenses depend on usage and deployment choices. The report therefore does not invent a monetary total or claim a measured return on investment. Any future costing exercise should record request volumes, model pricing at the time of use and the resources required by isolated execution.

@TABLE Risk register and mitigation
Risk | Effect | Implemented mitigation or remaining action
Stale repository revision | Proposal differs from reviewed source | Pin SHA; reject inconsistent baseline and stale publication
Hallucinated file or requirement | Unrelated or unsafe edits | Scope validation, protected paths, clarification and human review
Duplicate mutation | Multiple runs or remote writers | Start request ID, row locks, digest-bound lifecycle
Provider timeout or invalid output | Incomplete task state | Bounded generation, safe diagnostic and eligible retry
Private repository permissions | Contents or publication unavailable | Recheck actual account access and OAuth scope
Unsafe generated-code execution | Host or credential compromise | No unrestricted host execution; fail-closed isolated runner
Remote success with local uncertainty | Unknown commit/PR outcome | Persist reconciliation state; exact read-back before recovery
Incorrect UI success indicator | Misleads review | Separate proposal, patch, acceptance, tests and human review
@END

## 3.2 Project Scheduling

The documented schedule is an ordered set of work slots. It establishes dependencies between security, navigation, planning, proposal safety and publication. It is not used to fabricate exact individual completion dates. Historical sprint reports identify delivered increments and the tests run at each point. Table 3.2 summarizes that sequence; later visual corrections extend Day 10 rather than erasing earlier limitations.

@TABLE Documented development schedule
Work slot | Focus | Evidence and dependency
Day 1 | Active-checkout audit and baseline reconciliation | Feature matrix and approved implementation scope
Days 2–3 | Security, application navigation and repository flows | Authentication/ownership precede AI mutations
Days 4–6 | Structured analysis/planning and controlled coding | Current approved plan and verified file evidence
Day 7 | Full-stack later-agent integration | Persisted proposals feed explicit post-change work
Day 8 | Review, documentation and final publication lifecycle | Separate human authorization after plan approval
Day 9 and 9.1 | Reliability, reconciliation and bounded live publication | Exact remote read-back and not-run acknowledgment
Day 10 | Shell, onboarding, issue/plan/workflow UI correction | Build/lint, screenshots and focused regressions
@END

The development sequence treats safety work as a prerequisite to visual completion. For example, a code-change viewer is insufficient if it compares proposed content with an invented original. Likewise, a publication button is incomplete if a network timeout can cause blind replay. Scheduling these dependencies reduced the risk of building an attractive demonstration around unsupported behavior.

## 3.3 Effort Allocation and Cost Estimation

The Day 1 planning document describes workday slots and explicitly labels effort ranges as estimates. No student-by-student timesheet or verified work-distribution record was provided. Accordingly, the report identifies the project group but does not assign invented responsibilities or percentages to its members. Work products are organized by subsystem so that future allocation can be made against actual tasks and availability.

@TABLE Resource and effort estimation basis
Resource | Planning basis | Status
Development effort | Incremental work slots; verification and integration included | Estimates, not measured student hours
AI provider usage | Bounded requests; saved-history reads avoid regeneration | No financial total available
Database and Redis | Existing local services and guarded test infrastructure | Confirmed architectural dependencies
GitHub access | Existing account authorization and repository permissions | Variable by repository and scope
Isolated test execution | Docker capability, immutable image and fixed command allowlist | Runtime availability remains a deployment prerequisite
Printing and binding | College-required hard binding and duplicate copies | Procurement cost not supplied
@END

Effort should be evaluated against risk and acceptance criteria, not the number of lines generated. A short transaction fix can be essential to prevent duplicate publication, while a large model response may add no functional value. The project reports separate implementation, automated verification, browser evidence and live-service evidence to avoid conflating effort with completion.

## 3.4 Development Resources and Configuration Management

The project uses an existing Windows development environment, a browser, Node tooling, a Python environment and local PostgreSQL/Redis services. The application source declares its dependency versions. There is no evidence for a mandatory high-end GPU because inference is supplied by the configured external provider. Broader server sizing and throughput requirements remain workload-dependent and have not been established by load testing.

Git branches isolate implementation work and preserve the development baseline. Migrations describe schema evolution; tests must select a dedicated database whose name ends in _test. Secrets and virtual environments are excluded from commits. Scheduling follows acceptance criteria, and higher-risk operations require explicit prerequisites. Financial totals and individual allocation are not documented.

# 4 System Analysis and Design

System analysis converts the intended issue-to-PR lifecycle into requirements and enforceable boundaries. The architecture consists of one web frontend, a layered backend, an AI orchestration package and external GitHub/provider integrations. It does not assume deployed microservices, a production message queue or a vector database. Installed dependencies are not treated as proof that their capabilities are active in the application.

## 4.1 Requirement Collection and Identification

Requirements were derived from the project vision, final requirements, quality/safety rules, UI-state specifications and actual implementation reports [13]. The codebase was inspected to distinguish supported behavior from planned scope. Requirements include both positive flows and negative outcomes: unauthorized access, stale approval, missing scope, invalid structured output, cancellation, unsupported testing and ambiguous remote publication are part of the system contract.

@TABLE Functional requirements
ID | Requirement | Current status
FR01 | Authenticate with GitHub and restore/revoke sessions | Implemented
FR02 | Synchronize authorized repositories and validate configuration | Implemented; permission dependent
FR03 | Synchronize, filter and inspect issues and comments | Implemented
FR04 | Save structured analysis and engineering-plan versions | Implemented
FR05 | Approve/reject the current valid plan before execution | Implemented
FR06 | Pin repository source and order dependent tasks | Implemented
FR07 | Prepare inspection findings or bounded code proposals | Implemented with clarification states
FR08 | Display saved unified diffs with original/new line numbers | Implemented; historical baseline limits remain
FR09 | Persist impact, test state, review and documentation | Implemented; executable test support partial
FR10 | Require separate approval before GitHub commit and PR | Implemented; limited live smoke documented
FR11 | Recover uncertain publication by verified read-back | Implemented; deterministic recovery evidence
FR12 | Retain reports, history, notifications and settings | Implemented projections/preferences
FR13 | Reuse a persistent cross-issue knowledge base | Planned; no implemented knowledge store claimed
@END

@TABLE Non-functional requirements
ID | Requirement | Design response
NFR01 | Authorization at every protected boundary | Session validation and owner-scoped repository lookup
NFR02 | Traceability and integrity | Saved versions, pinned SHA, proposal/approval digests
NFR03 | Bounded cost and context | Explicit repository/file limits and provider timeouts
NFR04 | Reliable mutation behavior | Locks, idempotent start IDs, reconciliation states
NFR05 | Honest status presentation | Distinct blocked, failed, cancelled, review-required and not-run states
NFR06 | Maintainability | Existing router/service/repository and agent/client abstractions
NFR07 | Usability | Shared dark shell, readable states and responsive layouts
NFR08 | Safe execution | No arbitrary generated commands on the host
@END

The developer is the supported application actor. Ownership links a user to GitHub accounts, repositories and downstream issue/workflow records. A separate administrator role, organization billing role or autonomous publishing identity is not invented for the design. Backend authorization remains necessary even when a frontend action is hidden or disabled.

## 4.2 Hardware and Software Requirement

Table 4.3 lists confirmed software components and their role. Hardware requirements are expressed as capabilities rather than fabricated benchmark-derived minima. The browser and development tools must run on a compatible machine with adequate memory/storage for the chosen services. Docker execution additionally requires a working container engine and approved runner image. An internet connection is necessary for live GitHub and provider requests, but saved records can still explain previous outcomes when new external work is unavailable.

@TABLE Technology and environment requirements
Component | Confirmed technology | Purpose
Frontend | React, TypeScript, Vite, React Router | Browser UI and navigation
Client state | TanStack Query, Zustand, Axios | Server cache, session/UI state and authenticated requests
Backend | FastAPI 0.115.12; Pydantic 2.10.6 | Routing and validated contracts
Persistence | SQLAlchemy 2.0.38; Alembic 1.14.1; PostgreSQL | Durable entities and migrations
Temporary state | Redis client 5.2.1 | Expiring OAuth state and one-time handoff
AI orchestration | LangGraph 0.3.34; LLMClient; google-genai 1.20.0 | Agent sequencing and configured Gemini integration
Version control | Git and GitHub REST integration | Source evidence and guarded publication
Verification | pytest, TypeScript, ESLint, Node test runner | Deterministic application checks
Optional execution | Restricted Docker runner | Explicit server-selected Python checks
@END

The exact application package declarations are the reproducibility source. This table does not imply that every dependency in requirements.txt is used as infrastructure. In particular, Celery/RQ installation does not establish a separate task queue. The present workflow is coordinated by LangGraph and application services, with results persisted in PostgreSQL.

## 4.3 System Architecture

Figure 4.1 shows the layered application. The browser sends authenticated requests to FastAPI. Routers establish ownership and parse requests; services enforce transitions; repositories perform SQLAlchemy operations. PostgreSQL holds durable records. Redis is used for short-lived authentication transactions. GitHub supplies identity, repository contents and publication operations. The AI provider receives bounded context through LLMClient rather than direct frontend calls.

@FIG system_architecture | Overall implemented system architecture

The architecture is logically modular but not described as a deployed microservice system. This choice avoids unnecessary distributed coordination within the application. External dependencies still introduce distributed failure: a database transaction cannot roll back an already-created GitHub commit. Publication therefore records uncertainty and reconciles exact remote state instead of pretending all systems share one atomic transaction.

@FIG module_architecture | DevPilot module responsibilities and handoffs

Figure 4.2 divides responsibilities by application module. Authentication precedes repository access; issue analysis feeds planning; approved planning feeds workflow preparation; review/publication operates on persisted proposals. Reporting and notifications read or summarize the durable state. Module separation supports focused tests and prevents the provider SDK from becoming an authorization or persistence layer.

### 4.3.1 Data and Evidence Boundaries

Synchronized issue text is reported context. Planner file paths are AI suggestions. Repository contents fetched at a pinned revision establish a source baseline. An AI explanation of those contents remains an inference. A generated patch is a proposal. A successful structural validator establishes only the checks it performed. Executed tests, human review and confirmed remote publication have their own records. These distinctions are preserved in the UI and response contracts.

Repository understanding limits are explicit: up to 5,000 tree paths, 300 ranked paths, 12 candidate files, 40 KiB per fetched file, 6,000 characters per excerpt and 40,000 excerpt characters in total. Coding context is also bounded and restricted to verified existing files or exact human-approved create paths. The limits reduce uncontrolled context growth; they do not guarantee that every relevant repository file has been examined.

## 4.4 Data Flow Diagram

The context DFD in Figure 4.3 identifies the developer, DevPilot, GitHub and configured model provider. The developer supplies selections and approvals; GitHub supplies repository evidence and accepts separately authorized publication; the provider returns structured analysis or proposals. Data crossing the provider boundary is untrusted on return and must be validated before use.

@FIG dfd_context | Context data flow for developer and external services

Figure 4.4 expands the internal processes and stores. Durable identity, issue, plan, workflow and publication records belong in PostgreSQL. Expiring OAuth state/handoff belongs in Redis. The diagram does not add a queue or knowledge store. Although these stores are shown at a logical level, API authorization is applied before a user can read or mutate their repository-specific records.

@FIG dfd_level1 | Level one processes and actual persistent stores

## 4.5 UML Diagrams

The use-case diagram in Figure 4.5 captures supported developer actions. Plan approval and publication approval are separate actions because they authorize different effects. Viewing a plan, reading a workflow history or opening a coding screen is not an execution action. The system must not infer permission to run the Coding Agent merely from navigation.

@FIG use_cases | Supported authenticated developer use cases

Figure 4.6 presents authentication and repository onboarding. Expiring state binds the callback transaction; the code exchange and identity handling occur on the backend. A one-time handoff lets the frontend complete sign-in without treating an OAuth callback as a normal application page. Initial onboarding is separate from ordinary repository navigation.

@FIG oauth_onboarding | GitHub OAuth and repository onboarding flow

Figure 4.7 shows saved issue analysis and engineering planning. Each generated result is validated and persisted. Selecting history reads existing versions without another model call. Approval applies to the current valid plan; materially changed execution scope requires a new revision and a new human decision.

@FIG analysis_planning | Issue analysis planning history and approval flow

Figure 4.8 connects repository understanding, task breakdown and supported task methods. Dependencies form an acyclic graph. The coordinator chooses eligible work; it does not invent requirements or decide that inspection should alter source code. Inspection produces reviewable findings from saved evidence, while missing specifications lead to clarification. Coding produces a patch proposal for later review.

@FIG agent_dependency | Agent handoff and dependency controlled task methods

## 4.6 Database Design

The inspected SQLAlchemy model set contains fourteen entities. Identity and ownership are normalized, while evolving task/proposal/findings structures are stored in workflow JSONB. This design preserves a stable relational ownership path while avoiding a fabricated task or file-change table. Alembic migrations add and evolve the schema; schema presence alone is not treated as proof that a workflow succeeded.

@FIG er_identity | Identity repository issue and notification entity relationships

@FIG er_workflow | Planning workflow and publication entity relationships

@TABLE Actual database entities and relationships
Entity | Key relationships | Stored responsibility
users | PK id | Application identity
github_accounts | FK user_id | Connected account authorization
user_sessions | FK user_id | Durable refresh/session records
repositories | FK github_account_id | Repository metadata and ownership
project_configurations | FK repository_id | Validated repository preferences
issues | FK repository_id | Synchronized GitHub issues
issue_analyses | FK issue_id | Structured analysis history
engineering_plans | FK issue_id, analysis_id | Plan versions and decisions
workflow_runs | FK repository_id, issue_id, plan_id | State, tasks/proposals/context JSONB
workflow_events | FK run_id | Ordered persisted timeline
workflow_review_decisions | FK workflow_id, reviewer_user_id | Current human decision bound to digest
workflow_documentation_drafts | FK workflow/repository/issue/plan | Versioned publication documentation
workflow_publications | FK workflow_id and user identities | Approved intent and remote result
notifications | FK user_id | Persisted meaningful user events
@END

The ER views split identity/project and workflow/publication relations for readability. Foreign-key targets outside a view are listed in Table 4.4. Review, documentation and publication each have a unique workflow constraint. Workflow events have a unique run/sequence pair. A simple one-to-many arrow represents a general reference; it does not override these explicit one-per-workflow constraints. JSONB task entries retain exact task identity and the associated plan/revision evidence.

## 4.7 API Interaction and Security Design

The route inventory contains 48 operations under /api/v1. Table 4.5 groups the main APIs. Public GitHub OAuth entry/callback behavior is distinguished from protected application resources. The backend derives ownership through persisted account/repository relations; a supplied repository or run ID is not sufficient authorization.

@TABLE Principal API operation groups
Group | Representative actual route | Responsibility
Identity | GET /auth/me; POST /auth/refresh | Session and user identity
GitHub OAuth | GET /auth/github; callback; POST exchange | Authorized sign-in handoff
Repositories | GET /github/repositories; POST sync | Authorized metadata navigation
Configuration | POST /github/repositories/{id}/configuration | Validated repository settings
Issues | GET /github/issues; repository issue sync | Synchronized issue browsing
Analysis | POST issue /analyze; GET /analyses | Generate and read analysis history
Planning | POST issue /engineering-plan; approve/reject | Save and decide plan versions
Workflow | POST /workflows; task execute/review-findings | Prepare run and explicit task actions
Post-change | POST /workflows/{id}/post-change | Impact/testing/review/documentation pipeline
Publication | prepare/approve/execute/reconcile endpoints | Separate bound remote mutation lifecycle
Application | /dashboard; /reports; /notifications; /settings | Owner-specific views and preferences
@END

Routes in Table 4.5 are abbreviated below the common /api/v1 prefix where useful. The complete extracted inventory is retained as a supporting artifact. Inputs such as file paths, task IDs, dependencies and structured model output are validated independently of UI controls. Protected paths include Git metadata, credentials and sensitive configuration boundaries. Provider errors are mapped to safe diagnostics rather than exposing private response bodies.

## 4.8 Summary

The design connects authenticated modules, persisted evidence and separate approval boundaries. Chapter 5 explains the implementation of these contracts.

# 5 Coding and Implementation

Implementation follows the existing Router → Service → Repository → SQLAlchemy → PostgreSQL pattern. The AI package follows LangGraph → DevPilotState → Agents → LLMClient → Provider. These paths keep API authorization, application policy, model behavior and persistence separate. A provider response cannot directly update the repository or grant itself permission to publish.

## 5.1 Algorithms/ Step

The workflow-start algorithm first validates that repository, issue, analysis and current approved plan agree. It serializes start requests using a plan lock and checks a caller request ID and existing open run. A new run pins a repository revision, performs bounded repository understanding, converts the plan into ordered tasks and prepares a supported handoff. The saved result is returned to the frontend, which navigates to the actual run ID. Opening the Start screen alone performs no coding action.

Task ordering validates unique IDs, known dependencies and acyclicity. Ready tasks have no incomplete prerequisites; ties are ordered deterministically by priority and original plan position. Inspection and requirement-gathering intent is classified before coding. A repository inspection can reuse saved, scoped evidence to produce an artifact; human acknowledgement is required before its dependent work unlocks. Clarification does not silently become implementation.

@CODE Dependency ordering extract from TaskBreakdownAgent
while remaining:
    ready = [t for t in remaining.values()
             if set(t.dependencies) <= done]
    if not ready:
        raise ValueError("Task dependencies cannot be ordered.")
    ready.sort(key=lambda t:
               (PRIORITY_RANK[t.priority.value], position[t.id]))
    chosen = ready[0]
    ordered.append(chosen)
    done.add(chosen.id)
    del remaining[chosen.id]
@END

The extract shows dependency-respecting selection, not an authorization mechanism. Before execution, the service independently rechecks the run, owner, task identity, dependencies, supported method and current plan. This separation is necessary because a valid task graph does not by itself prove that a later request is still eligible.

### 5.1.1 Coding Proposal Algorithm

For an implementation task, the service locks and claims the eligible task, verifies the source revision and retrieves the exact scoped originals. Earlier validated proposals form the in-memory baseline for later tasks where applicable. The provider receives the assigned objective, expected behavior, approved scope, relevant contents, language/convention context and prerequisites. It returns a structured proposal or a clarification outcome. The application derives the unified patch itself.

@FIG coding_lifecycle | Coding task claim validation and proposal lifecycle

Validation rejects unsafe paths, unsupported content, duplicate changes, missing originals, inconsistent patches, wrong task identity and insufficient implementation evidence. Functional tasks cannot be satisfied by comments, whitespace, documentation substitutes or package/import churn alone. Requirement citations must refer to approved task text and changed files. These are bounded adequacy checks; they do not prove that a behavioral change is semantically correct.

### 5.1.2 Unified Diff Generation

The generated patch compares trusted original lines with proposed lines and includes context. Deletions target /dev/null, and missing-final-newline notices are preserved. The viewer parses hunk ranges to maintain separate old/new line numbers. It displays green additions, red removals and unchanged context from the stored patch; proposed full content is not substituted for a missing diff.

@CODE Trusted diff generation extract
difflib.unified_diff(
    (original_content or "").splitlines(keepends=True),
    (new_content or "").splitlines(keepends=True),
    fromfile=f"a/{path}",
    tofile="/dev/null"
        if new_content is None and original_content is not None
        else f"b/{path}",
)
@END

Historical additions-only patches are preserved as history but do not establish a recoverable old baseline. The updated viewer avoids claiming that baseline validation was recorded when its metadata is absent. A renderer cannot invent deleted source lines that were never saved. New proposal generation instead fails closed when a required trusted original is missing.

## 5.2 Modules in Project

The frontend organizes feature pages around authentication, onboarding, repository/issue browsing, analysis/planning and workflow review. Shared layout and theme tokens provide one application shell. TanStack Query caches server records and invalidates relevant queries after mutations; Zustand holds established client state. The UI preserves saved history and disables duplicate actions while requests are pending.

The backend's API routers parse typed request bodies and resolve authenticated ownership. Services enforce current-plan, task, proposal and publication policy. Repositories encapsulate queries, locking and persistence. This organization allows deterministic tests to substitute GitHub/provider dependencies while exercising the actual service and database path. It also prevents an AI agent from bypassing repository ownership by calling persistence code directly through generated output.

@TABLE Implementation modules and principal source areas
Module | Principal source area | Implemented responsibility
Authentication | backend/app/api/v1/auth.py; auth/session/OAuth services | OAuth, one-time handoff and session lifecycle
Repository and issues | api/v1/github.py, issues.py; github package | Sync, access, configuration and issue records
Analysis and plans | ai/agents/issue_analyzer, engineering_planner | Validated generation and saved history
Orchestration | ai/graph; ai/memory; task_breakdown/coordinator | Bounded context and supported task handoff
Coding and validation | ai/agents/coding_agent; workflow_service.py | Trusted proposals and safe diagnostics
Post-change | impact/testing/review/documentation agents | Persisted advisory results and test truthfulness
Publication | publication_service.py; github/publication.py | Bound approval, Git objects, PR and reconciliation
Application views | application service/repository/API; frontend features | Reports, notifications, dashboard and settings
@END

### 5.2.1 Authentication and Repository Configuration

OAuth state is expiring and consumed atomically through Redis-backed operations. The callback and handoff are separate from normal application routes. Durable users, GitHub accounts and refresh sessions are stored in PostgreSQL. Protected APIs validate session/account identity before resolving repository ownership. Session failure is an authentication error, not an empty success result.

Repository configuration uses validated settings, including a base branch and enforced workflow-notification preference. Initial selection/onboarding does not replace normal repository detail navigation. Repository overview, branch, issue and settings sections read actual metadata. A repository update timestamp reflects GitHub data when available; missing data is presented honestly rather than inferred from local UI activity.

### 5.2.2 Issue Analysis and Engineering Planning

Issue synchronization stores GitHub issue identity, text, labels, timestamps and related metadata. Analysis uses structured output and persists versions with model/source status. Engineering planning produces task IDs, descriptions, types, priorities, dependencies, effort guidance and a testing strategy. Review details may include proposed files with optional create/modify/delete actions; an action is displayed only when the saved structured plan contains it.

Required files remain AI-proposed and unverified during planning. Empty scope is a valid outcome when repository evidence is unavailable. Task-level file suggestions are associated with the saved plan. Switching historical plans updates those suggestions from persistence without calling Gemini. Only later repository inspection can establish existence/content at a pinned revision, and approved create intent must be explicit rather than inferred from a filename.

### 5.2.3 Repository Understanding and Task Handling

Repository understanding reads bounded tree and file content through the GitHub client abstraction. It distinguishes model-assisted analysis from metadata/heuristic fallback. Relevant-file observations, task mappings and supported relationships are saved with the run. The context manager passes each agent only the information necessary for its stage or assigned task.

Non-code inspection artifacts bind a task ID, plan ID and source SHA to saved observations. Their provenance is saved AI inference; the UI explains that content was fetched at the pinned revision but the behavioral interpretation is not independently proven. Review is an authenticated explicit operation. Missing specifications remain a blocked clarification outcome requiring a revised plan, preventing repeated generation attempts from consuming credits without improving requirements.

### 5.2.4 Verification and Post-change Agents

Each new coding proposal has separate verification fields: generated proposal, validated patch, review-required implementation acceptance, tests not run and human review pending. The existing completed task status indicates finished proposal preparation, not verified feature correctness. This compatibility distinction matters when reports count prepared tasks or when the UI displays stage progress.

Impact analysis uses validated changes, supported dependency-manifest differences and verified repository relationships. Its risk and regression suggestions remain assessments, not measured production impact. The Review Agent returns structured security/performance/maintainability observations. Documentation generation prepares a PR title/body, changelog, implementation notes, testing summary and limitations. A human can save versioned drafts; stale updates conflict rather than silently replacing a newer version.

### 5.2.5 Testing Agent and Controlled Execution

The current source includes a fail-closed Docker runner, an improvement beyond earlier reports that recorded no runner. It permits fixed server-selected Python syntax or selected pytest commands, with bounded artifacts and output. The defined limits include 30 seconds, 256 MiB memory, 0.50 CPU, 64 processes, no network, read-only root filesystem and an unprivileged user. The runner does not accept arbitrary shell text from the model.

Source presence is not runtime verification. Optional Docker cases were skipped in the latest focused AI suite, and no verified Kotlin/Android runtime test result is available. Unsupported or unavailable execution remains not_run with no invented coverage. Tests must be explicitly requested in the controlled environment; otherwise the agent supplies recommendations and preserves the distinction between proposed and executed checks.

### 5.2.6 Human Review and Publication

Publication begins with a saved proposal and completed required post-change records. The human review decision is bound to the proposal digest. Documentation has an optimistic version. Publication preparation records repository, approved content, base branch/SHA, isolated head branch, commit message and documentation version. Final approval is separate from engineering-plan approval and expires after fifteen minutes.

@FIG publication_sequence | Complete human approval and GitHub publication sequence

Figure 5.2 shows both approvals and the remote boundary. Before mutation, the publisher checks identity, permissions, branch protection, exact base and approval binding. It creates authorized Git blobs, a tree, commit, isolated reference and pull request. It never merges the target branch automatically. Failed tests block publication; a not_run result requires explicit acknowledgment rather than being rewritten as passing.

An interrupted remote operation may be uncertain even if local persistence reports an error. Reconciliation reads the remote branch/commit/PR and verifies the exact parent, message, file set, contents and destination. It does not blindly create another commit. Some ambiguity cannot be resolved safely; the lifecycle then retains needs_reconciliation and requires intervention.

## 5.3 Workflow State and Recovery

The workflow model supports pending, running, ready_for_execution, completed, failed and cancelled. Task and publication states are more detailed. A task failure need not erase a run; it can leave saved evidence and an eligible retry. A blocked clarification is not an active execution. Cancellation is authoritative in the UI even when old failed events remain in the history.

@FIG workflow_states | Workflow state transitions cancellation and recovery boundaries

Stage progress is aggregated from the task set so that one completed proposal does not imply all coding tasks are done. Polling follows actual active execution rather than a historical running marker. Start request IDs and database locks prevent duplicate preparation, while later publication has independent binding and concurrency checks. A new run requires a new explicit action; page reloads only read persistence.

## 5.4 Reports Notifications and Settings

Dashboard and reports use owner-specific queries and application-defined completion predicates. These projections summarize preparation and recorded outcomes, not measured code correctness or deployment success. Inspection-only review is distinct from code-success reporting. Notifications persist deduplicated workflow events and read state under repository preferences. Settings expose supported configuration. Cross-project learning and vector storage remain future scope.

# 6 Testing

Testing evaluates both expected behavior and safety failures. The principal evidence consists of deterministic AI contracts, database-backed API integration, frontend utility tests, type/build/lint checks, saved browser observations and the documented bounded live GitHub smoke. These are different evidence classes. A mocked provider test does not prove current Gemini availability, and a passing application test suite does not prove that generated Kotlin code has passed runtime tests.

## 6.1 Black Box, White Box Testing

Black-box API tests submit authenticated and unauthorized requests and check responses, persistence and effects. Cases include current-plan approval, wrong-owner rejection, duplicate mutation, missing source scope, failed generation, inspection review, cancellation and publication gates. White-box tests exercise graph ordering, context bounds, schema validation, substantive-change checks and patch consistency. Together they test the lifecycle's contracts rather than only the visible happy path.

Patch integrity tests derive changes from trusted fixture originals and use Git apply --check followed by actual application in disposable files. Cases cover creation, modification, deletion, absent final newline, multiple hunks and meaningful Kotlin line replacement/removal. Fixture contents are not executed. A database-backed test additionally checks persisted multi-file Kotlin proposal content, /dev/null deletion and verification metadata after API read-back.

@TABLE Representative functional and safety test cases
ID | Input or condition | Expected outcome | Recorded result
TC01 | Unauthenticated workflow start | Reject without execution | Passed API regression
TC02 | Wrong owner reads/reviews a run | Forbidden response | Passed API regression
TC03 | Unapproved or stale plan | No task execution | Passed approval/authorization tests
TC04 | Concurrent start requests | One saved open run | Passed database-backed regression
TC05 | Repeated start request ID after failure | Same saved result; no repeated provider call | Passed API regression
TC06 | Repository inspection task | Findings saved; dependent remains blocked | Passed API regression
TC07 | Human confirms matching findings | Complete inspection and unlock dependency | Passed API regression
TC08 | Artifact SHA changed or run cancelled | Reject findings review | Passed API regression
TC09 | Comment/format/import-only functional edit | Reject as non-implementation | Passed AI regressions
TC10 | Kotlin conversion replacement/deletion | Correct trusted patch and persisted read-back | Passed deterministic Git/API tests
TC11 | Cancelled run with old failure | Show cancellation, no active retry | Passed frontend state tests
TC12 | Changed publication digest/version | Reject stale final approval | Passed publication regressions
TC13 | Tests not run | Preserve not_run; require acknowledgment | Passed publication/agent regressions
TC14 | Arbitrary generated command | Reject outside allowed runner policy | Passed deterministic runner contract tests
@END

The results in Table 6.1 are application-test outcomes. TC10 verifies patch and persistence behavior using meaningful Kotlin text, not compilation or Android execution. TC14 verifies the runner policy without asserting that optional container-engine tests ran successfully on this machine.

## 6.2 Automated / Manual Testing

The latest Section 06 Task 2 evidence records 201 passed AI tests with four optional Docker skips, fifty workflow/publication API tests and eighteen frontend utility tests. Build and ESLint passed. These focused counts cover overlapping subsystems and must not be added to historical broad-suite counts as if they were distinct test populations. The Day 9 report's broad backend result is retained as earlier evidence at that baseline, not as a fresh complete-suite run of every later change.

@TABLE Recorded verification runs and interpretation
Evidence | Actual recorded result | Interpretation
Section 06 Task 2 AI suite | 201 passed; 4 skipped | Deterministic contracts; optional Docker cases skipped
Section 06 Task 2 API suites | 50 passed | Workflow and publication integration on guarded test database
Section 06 frontend utilities | 18 passed | Diff parsing, state and task eligibility
Section 06 build and lint | Passed | Type/build and static style checks
Day 9 full backend suite | 403 passed; 9 skipped | Historical earlier baseline; opt-in live GitHub skips
Section 05 planning API | 33 passed | Historical focused plan persistence/decision regression
Section 05 planner contracts | 31 passed | File candidate/schema/scope contracts
Day 9.1 live publication | One Markdown-file PR recorded | Limited real GitHub outcome; tests acknowledged not_run
@END

Database tests use a guarded name ending in _test and an isolated test Redis database. Migration-aware setup rejects unsafe or unknown unversioned data rather than silently cleaning a development database. No test suite was rerun merely to author this report, and no database was modified by report generation. The counts are attributed to the preserved implementation reports and corroborated by current test files.

Manual/browser evidence includes saved approved/awaiting/stale plan views, history reads, cancellation and failure presentation, actual diff inspection and responsive layout checks. The latest Start view was checked at 390 pixels with equal document/content widths and keyboard navigation between its actions. Some onboarding screenshots came from deterministic local API fixtures and are labeled accordingly in the results chapter.

## 6.3 Testing and Review Process

Figure 6.1 separates recommendations from actual execution and human review. If the defined isolated environment is unavailable, DevPilot records not_run. If a command actually executes, its exit/timeout state and bounded output are recorded. An AI review does not convert recommended tests into executed ones, and a final publication approval must preserve the actual testing state.

@FIG testing_review | Testing review and truthful publication quality gates

The latest runner contract is limited to allowlisted Python checks. Kotlin/Android build verification would require a deliberately provisioned environment, dependency/artifact controls and resource isolation. The project does not substitute an unsafe host subprocess when container execution is unavailable. This is a functional limitation and a safety decision, not a passing test result.

## 6.4 Known Failures and Regression Corrections

Earlier screens sometimes showed a single completed task as a completed Coding stage or kept polling an old failed in-progress task. Aggregate progress and active-execution selection were corrected and tested. Non-code tasks previously reached the Coding Agent and returned NON_CODE_TASK_UNSUPPORTED; supported repository inspection now produces findings, while requirement gathering remains clarification. A package/import-only Kotlin edit is rejected as insufficient implementation.

Historical diff records can contain additions-only modify patches because trustworthy removed content was not recorded. New proposal contracts reject missing baselines and inconsistent patches. The viewer preserves historical data and qualifies its validation status. These corrections show why testing persisted read-back and negative transitions matters as much as testing the model's response shape.

## 6.5 Limitations of the Evaluation

No measured coverage percentage, end-to-end latency benchmark, user study or comparative productivity result is available. Provider confidence values are model self-assessments, not calibrated probabilities. The limited live publication smoke demonstrates controlled delivery of one harmless Markdown marker; it does not verify an arbitrary functional Kotlin feature. Private-repository access remains dependent on real OAuth scope and permissions, and live service behavior may change after a historical demonstration.

Automated tests establish bounded invariants but cannot prove that every requirement is semantically satisfied. A structured rationale tied to a task can still be wrong. Human review and, where applicable, controlled runtime acceptance are necessary before an implementation is represented as verified. This limitation informs the discussion and future scope rather than being hidden behind a generic success status.

## 6.6 Summary

The verification evidence supports the controlled application lifecycle and its important failure gates. Runtime testing of generated Kotlin and broader live-provider effectiveness remain unverified. Accurate separation of these outcomes is part of the project's evaluation result.

# 7 Results and Discussion

Results are presented through actual application captures and recorded service outcomes. The figures below are saved screenshots from the implementation repository; target-design images are not used as proof of functionality. Where a screenshot uses a deterministic local fixture or depicts a historical cancelled run, that context is stated explicitly. Visual availability and functional verification are treated separately.

## 7.1 Application Entry and Repository Context

The landing and sign-in screens establish the project identity and GitHub entry point. The repository-selection and configuration flow uses authorized repository metadata and supported settings. These screens illustrate the implemented interface, but a static capture cannot prove that a current account has access to every private repository or that a callback transaction will succeed under all network conditions.

@SCREEN docs/sprint/day-10/visuals/landing-desktop.png | Actual implemented landing page capture

@SCREEN docs/sprint/day-10/visuals/login-desktop.png | Actual GitHub sign in interface capture

@SCREEN docs/sprint/day-10/section-03/visuals/repository-selection.png | Repository selection interface with deterministic local API fixture

@SCREEN C:/Users/Asus/Documents/DevPilotAI_resouces/04_Repositories_Issues/current_design/issue_details.png | Earlier actual issue detail showing the publication smoke test scope

The fixture-qualified repository-selection capture demonstrates its layout without asserting live GitHub data. The retained earlier issue-detail screen shows the bounded smoke-test request. The available configuration capture was blank and is not used as evidence. Normal repository and issue navigation is separately implemented in the current API/React source. A new current screenshot for every dashboard, repository, reports and notification state was not available in the retained artifact set; those missing visuals are not replaced by target mockups.

## 7.2 Analysis Planning and Human Approval

The analysis view separates reported issue context from AI inference. The plan view presents the saved implementation approach, objectives, risks and file candidates. Task breakdown exposes dependencies and proposed work without representing planning as completed coding. Approval applies to a saved current plan and leaves execution as a later explicit action.

@SCREEN docs/sprint/day-10/section-05/visuals/ai-analysis.png | Saved issue context and AI analysis findings in the real application

@SCREEN docs/sprint/day-10/section-05/visuals/engineering-plan.png | Saved engineering plan overview with current approval status

@SCREEN docs/sprint/day-10/section-05/visuals/task-breakdown.png | Saved engineering plan task breakdown and dependencies

@SCREEN docs/sprint/day-10/section-05/visuals/plan-approved.png | Persisted plan approval with explicit workflow handoff

The captures were obtained by reading existing records, not by spending provider credits to construct a report example. An empty file-candidate list can be a valid outcome for a saved version when repository evidence is unavailable; it does not by itself establish a rendering defect. The current contract can retain optional file actions and displays them only when the actual plan records those actions. Newer plan versions and the exact saved candidate list must remain associated.

## 7.3 Workflow Preparation and Evidence

The latest Start AI Workflow screen replaces an oversized empty card with a compact plan summary, approved task count, stage preview, task snapshot and execution rules. It reads the actual issue/repository/current plan. The preview marks automatic preparation separately from human task execution and later publication. Its enabled Start action is not itself evidence that a run or code proposal has been generated.

@SCREEN docs/sprint/day-10/section-06/screenshots/task-02-start-desktop.png | Latest Start AI Workflow screen with a saved three task approved plan

@SCREEN docs/sprint/day-10/section-06/screenshots/repository-context.png | Actual saved repository understanding view with bounded file evidence

Repository understanding supplies relevant-file observations at the pinned revision. The current task-handling correction can reuse those observations for a repository-review task instead of generating an arbitrary Kotlin edit. Its output is a review-required findings artifact. The remaining specification gap is visible: a task asking to define a new UI design cannot be completed by assuming features that were never supplied.

## 7.4 Code Proposals and Failure Presentation

The diff viewer displays the saved patch and old/new line positions. Multiple changed files can be selected independently. Existing screenshot artifacts illustrate the real application view; they are not a live verification of the proposed program's behavior. Historical records without recorded requirement assessment or baseline-validation metadata must retain that limitation.

@SCREEN docs/sprint/day-10/section-06/screenshots/code-diff-desktop-full.png | Actual saved unified diff for the Markdown marker proposal

@SCREEN docs/sprint/day-10/section-06/screenshots/persisted-workflow-failure.png | Actual persisted workflow failure state available for inspection

A useful result is the refusal to misrepresent failure as success. Cancelled runs retain their saved tasks and timeline. Safe diagnostics identify timeout, invalid output, scope or acceptance problems. The latest verification contracts distinguish generated proposals, structurally validated patches, acceptance requiring review, unexecuted tests and pending human review. This makes the system's limits explainable during a demonstration.

## 7.5 Recorded GitHub Publication Outcome

The Day 9.1 implementation report records a successful authorized publication for CalculateAgeInMinutes issue #1. DevPilot created an isolated branch and a commit containing exactly one harmless Markdown smoke-marker file, then opened pull request #2 targeting master. Independent read-back at that time checked the branch commit, parent SHA, exact content and PR destination, while master remained unchanged. The tests were truthfully acknowledged as not_run [14].

@TABLE Recorded bounded live publication evidence
Item | Recorded outcome
Repository | Hitesh-1501/CalculateAgeInMinutes
Issue scope | Issue #1; one Markdown publication smoke marker
Head branch | devpilot/issue-1-publication
Target branch | master
Commit | 95927ce947112eab1a88028c9abcd344032b15bb
Pull request | https://github.com/Hitesh-1501/CalculateAgeInMinutes/pull/2
Persisted publication state | pr_created
Testing qualification | not_run acknowledged; PR not merged by the demonstration
@END

This is historical evidence, not a new live verification of the current PR status. No publication was executed while writing the report. A current PR screenshot was not available, so the report provides the recorded URL and identifiers rather than fabricating a GitHub image. The result demonstrates the approval/publication mechanism for a narrow artifact and must not be generalized into a verified Kotlin redesign.

## 7.6 Discussion of Achieved Objectives

The implementation supports a coherent progression from identity and repository selection to issue analysis, plan decisions, task preparation and guarded publication. Persistence enables history views and distinguishes intermediate artifacts. The integration tests support owner isolation, dependency checks, proposal integrity, review and final approval binding. The screenshots support the implemented UI presentation at the captured states and widths.

@TABLE Implemented capabilities and remaining limits
Capability | Result supported by evidence | Remaining limit
Analysis and planning | Saved structured versions and current-plan approval | AI interpretation may be incomplete or wrong
Task handling | Supported inspection/coding methods and clarification | Ambiguous requirements need human revision
Code proposals | Trusted new baselines, patch checks and saved diffs | Semantic acceptance is not established automatically
Testing and review | Recommendations, honest states and constrained runner source | Docker runtime skips; no verified Kotlin execution
Publication | Separate approval and recorded one-file live PR | Broader live/private repository coverage needed
Interface and history | Real saved screens and responsive Start verification | Some current screen evidence and visual acceptance pending
Knowledge reuse | Intended future lifecycle | No implemented cross-issue knowledge store
@END

The principal achievement is traceable controlled assistance, not a measured claim of autonomous developer replacement. No experimental accuracy, response-time, productivity or cost improvement is claimed. Further evaluation should compare task outcomes with independently defined acceptance criteria and record real executed checks in reproducible environments.

## 7.7 Summary

The results support controlled assistance and bounded publication; broader runtime acceptance and visual evidence remain qualified.

# 8 Conclusion and Future Scope

DevPilot demonstrates how AI assistance can be integrated into an issue-driven engineering platform while preserving developer control. The implemented application connects GitHub identity and repository records, structured analysis, saved engineering plans, dependency-aware task preparation, repository evidence, code proposals and review/publication records. The separation between a model suggestion and a remote mutation is enforced through application contracts rather than UI wording alone.

## 8.1 Conclusion

The primary objectives of traceability, controlled scope and distinct approvals are supported by current source and deterministic tests. Repository understanding pins evidence; planners retain versioned suggestions; the coordinator selects supported task methods; the Coding Agent produces proposals derived from trusted originals. Inspection findings are reviewed explicitly, while missing specifications remain clarification. The diff viewer provides the information needed to inspect additions, removals and context when the saved baseline supports them.

The project also demonstrates the importance of honest incomplete outcomes. A structurally valid patch can remain review-required. A recommendation can remain not_run. A remote response can require reconciliation. These states preserve decision quality and reduce the temptation to present every operation as a completed feature. The documented one-file PR shows that the guarded publication path can operate in a bounded live demonstration; it does not establish general functional correctness.

## 8.2 Limitations

AI analysis and relevance judgments can be incorrect, and bounded file selection may omit important context. The current acceptance checks reject several trivial substitutes but are not a semantic verifier. The Testing Agent has constrained Python execution support in source, while optional Docker runtime checks and Kotlin/Android execution remain unverified in the latest evidence. Private repository behavior depends on actual authorization, and broad live-provider effectiveness has not been experimentally measured.

Some historical proposal records cannot reconstruct removed source lines, and their validation status must remain qualified. Current screenshots do not cover every application state. Reporting predicates summarize recorded workflow preparation and cannot be read as deployment or business-impact measurements. General autonomous execution, persistent cross-issue learning and automatic merge/deployment are outside the demonstrated scope.

## 8.3 Future Scope

The next priority is a reproducible acceptance environment for supported repositories, with immutable images, dependency controls, no secrets, bounded resources and explicit task-specific tests. Kotlin/Android projects require an appropriate isolated toolchain and evidence that the actual approved behavior works. Runtime results should feed the same proposal digest and review record rather than a disconnected success badge.

Further work can improve context retrieval, clarify task classification and record richer acceptance criteria without inventing requirements. A persistent knowledge feature would need repository/account isolation, source/version provenance and stale-information handling. Private-repository demonstrations should explicitly verify scope and protection behavior. A controlled evaluation could measure independently judged task success, correction effort and cost, with published methodology and no fabricated aggregate.

Interface completion should include the remaining approved target screens and current evidence for dashboard, reports, notifications and publication/reconciliation states. Visual acceptance should follow real rendered screenshots. Publication should continue to require separate approval, preserve reconciliation safeguards and avoid automatic merging. These improvements extend the existing layered architecture rather than replacing it with unverified infrastructure.

## 8.4 Final Remarks

DevPilot provides a foundation for accountable AI-assisted engineering by distinguishing source evidence, proposed changes and human decisions. Future work should expand verified capability while preserving these boundaries.

# References

[1] C. E. Jimenez et al., “SWE-bench: Can Language Models Resolve Real-World GitHub Issues?”, arXiv:2310.06770, 2023; ICLR 2024. https://arxiv.org/abs/2310.06770

[2] J. Yang et al., “SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering”, arXiv:2405.15793, 2024. https://arxiv.org/abs/2405.15793

[3] S. Yao et al., “ReAct: Synergizing Reasoning and Acting in Language Models”, arXiv:2210.03629, 2022; ICLR 2023 version. https://arxiv.org/abs/2210.03629

[4] S. Hong et al., “MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework”, arXiv:2308.00352, 2023, revised 2024. https://arxiv.org/abs/2308.00352

[5] C. Qian et al., “ChatDev: Communicative Agents for Software Development”, arXiv:2307.07924, 2023; ACL 2024. https://arxiv.org/abs/2307.07924

[6] GitHub, “Authorizing OAuth apps”, official documentation, accessed 15 October 2026. https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps

[7] GitHub, “REST API endpoints for Git database”, official documentation, accessed 15 October 2026. https://docs.github.com/en/rest/git

[8] FastAPI, “FastAPI”, official documentation, accessed 15 October 2026. https://fastapi.tiangolo.com/

[9] LangChain, “LangGraph overview”, official documentation, accessed 15 October 2026. https://docs.langchain.com/oss/python/langgraph/overview

[10] SQLAlchemy authors, “ORM Quick Start”, SQLAlchemy 2.0 documentation, accessed 15 October 2026. https://docs.sqlalchemy.org/en/20/orm/quickstart.html

[11] PostgreSQL Global Development Group, “JSON Types”, PostgreSQL documentation, accessed 15 October 2026. https://www.postgresql.org/docs/current/datatype-json.html

[12] Redis, “Redis Strings”, official documentation, accessed 15 October 2026. https://redis.io/docs/latest/develop/data-types/strings/

[13] DevPilot project group, “Final Requirements; Current Status; Quality and Safety Rules; Week 1–5 Completion Records”, internal project resources, retained project materials, 2026.

[14] DevPilot development repository, “Day 9.1 Successful live GitHub publication” and “Day 10 Section 06 Task 2 Start and Task Handling”, implementation and verification reports, docs/sprint/day-9-1/README.md and docs/sprint/day-10/section-06/TASK_02_START_AND_TASK_HANDLING.md, 2026.

# Publications and Certifications

No project publication or external certification evidence was supplied. The institutional certificate at the beginning of this report remains unsigned for college processing. The following original-style entry slots are intentionally blank for any later approved evidence.

1. ______________________________________________________________

2. ______________________________________________________________

3. ______________________________________________________________

# Appendices

## A Evidence and Reproducibility

The report describes the active DevPilot checkout inspected on 15 October 2026. Its supporting content matrix maps report subjects to current source and retained sprint evidence. Historical test counts are attributed to their original scopes; they are not new measurements made during report generation. The application source and database were not modified for document authoring.

@AUTO SOURCE_INVENTORY

## B API Route Inventory

The following compact inventory is extracted from the current FastAPI router decorators. All paths include the actual /api/v1 prefix. Route presence establishes implementation structure, while authorization and behavior are discussed in the implementation and testing chapters.

@AUTO API_INVENTORY

## C Screenshot and Diagram Evidence

Fourteen source-derived diagrams and twelve original application captures accompany this report. Editable SVG sources are retained. Fixture-qualified onboarding screens do not prove live GitHub behavior; the PR outcome uses the preserved Day 9.1 record. Sequence/activity views are consolidated into publication, dependency and proposal lifecycle figures. A calendar Gantt lacks an agreed dated allocation. Current dashboard, reports, notifications and live Kotlin acceptance captures remain missing evidence.

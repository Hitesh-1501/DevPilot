# Verified feature-status matrix

Baseline: `develop` / `8c14181`, audited on `codex/day-1-audit`, 8 October 2026.
Reference: `DevPilot_Final_Requirements (1).md`, sections 4-30. All 82 named features are mapped below.

Status is for the active checkout: **Complete** requires integrated behavior and important failures verified; **Partial** means some implementation exists but gaps or end-to-end verification remain; **Missing** means no usable active implementation; **Broken** means an observed contradictory/failing behavior. No full feature is promoted to Complete solely from isolated tests.

Each section's **Source**, **API**, and **Tests** apply to every feature row in that section and are part of its evidence record. Paths are repo-relative. Candidate-only paths are explicitly labeled and do not count as active implementation. Test presence is separated from execution.

Risk is implementation/security risk. Requirement priority is retained verbatim. Sprint priority maps Critical -> P0 for core/security and conditional P1 for unimplemented extensions, High -> P1, Medium -> P2, subject to dependency order in SPRINT_PLAN.md. Conditional days are scope proposals, not promised completion. Effort is remaining focused engineering hours; shared/package work overlaps and must not be summed row by row.


## 4. Authentication

**Source:** backend/app/api/v1/auth.py; backend/app/services/auth_service.py; backend/app/services/session_service.py; backend/app/services/oauth_state_service.py; backend/app/services/oauth_handoff_service.py; frontend/src/features/auth/api/authenticatedClient.ts; frontend/src/features/auth/store/authStore.ts; frontend/src/features/auth/pages/GitHubCallbackPage.tsx; frontend/src/routes/ProtectedRoute.tsx

**API / contract:** Auth contract A in ROUTES.md

**Existing tests / verification:** backend/app/tests/api/test_auth.py; backend/app/tests/api/test_github_oauth.py; backend/app/tests/api/test_github_oauth_exchange.py; backend/app/tests/services/test_oauth_handoff_service.py; backend/app/tests/core/test_security.py (present; not run in isolated AI batch)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F01 GitHub OAuth | Partial | Atomic browser-bound state and handoff are verified locally; a live provider round-trip remains unverified. | Medium | Critical | 0.5-1 h live smoke | D9 | Valid login succeeds; replay, expiry and wrong-browser callbacks rejected. |
| F02 Session / Token Management | Partial | Cache cleanup, bounded requests, transient refresh handling and logout precedence are implemented; no frontend concurrency harness exists. | Medium | Critical | 1-2 h test harness | D8-D9 | Bounded recovery, logout wins over refresh, no account cache crossover. |

## 5. Repository Management

**Source:** backend/app/api/v1/github.py; backend/app/services/repository_sync_service.py; backend/app/repositories/repository_repository.py; github/repositories/fetcher.py; frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx; frontend/src/features/onboarding/api/githubApi.ts; frontend/src/app/App.tsx

**API / contract:** Repository contract B; detail contract absent

**Existing tests / verification:** backend/app/tests/api/test_github_repositories.py; backend/app/tests/services/test_repository_sync_service.py; backend/app/tests/repositories/test_project_configuration_repository.py (present/unrun); tests/unit/test_repository_repository.py (7 passed)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F03 Repository List | Partial | Database list and onboarding selector exist; normal /repositories is a placeholder. | High | Critical | 3-5 h | D3 | Authenticated paginated normal list with loading/empty/retry and ownership checks. |
| F04 Repository Search | Partial | Backend name search and onboarding client filter exist; normal repository search absent. | Medium | High | 1-2 h | D3 | Search across all pages; clear empty results; long names remain readable. |
| F05 Repository Details | Missing | Metadata exists in list API; no dedicated detail screen/route or detail API. | Medium | High | 2-4 h | D3 | Reviewed detail route shows correct repository and branches/issues/config navigation. |
| F06 Branches | Partial | Read-only list/default metadata exist; coding isolation only on unmerged branch. | High | Critical | 3-5 h | D3,D5 | Exact selected ref works; default/protected write targets rejected; remote state truthful. |

## 6. Issue Management

**Source:** backend/app/api/v1/issues.py; backend/app/services/issue_service.py; backend/app/services/issue_sync_service.py; backend/app/repositories/issue_repository.py; backend/app/models/issue.py; frontend/src/features/issues/pages/IssuesListPage.tsx; frontend/src/features/issues/pages/IssueDetailPage.tsx

**API / contract:** Issue contract C

**Existing tests / verification:** backend/app/tests/api/test_issues.py; backend/app/tests/github/issues/test_fetcher.py; backend/app/tests/repositories/test_issue_repository.py; backend/app/tests/services/test_issue_sync_service.py (present/unrun)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F07 Open Issues | Partial | Sync/list and UI exist; large cross-repo pagination and failure handling need verification. | High | Critical | 1-3 h | D3 | Open/closed/all, sync, pagination and issue navigation retain repository identity. |
| F08 Labels | Partial | Persisted labels and detail chips exist; list primarily shows derived priority. | Low | Medium | 0.5-1 h | D3 | Available labels understandable in list and detail; missing labels safe. |
| F09 Filters | Partial | State/search/repository filters exist; priority filtering is client-side on loaded rows. | Medium | Medium | 1-2 h | D3 | Pagination and totals agree with active filters; no-results differs from error. |
| F10 Issue Details | Partial | Body/metadata/comments and analysis entry exist; comment fetch errors become empty comments. | Medium | Critical | 1-2 h | D3 | Correct issue identity; comment failures visible without blocking issue; retry works. |

## 7. AI Issue Analysis

**Source:** ai/agents/issue_analyzer/main.py; ai/agents/issue_analyzer/schemas.py; ai/context/issue_context.py; backend/app/services/issue_analysis_service.py; backend/app/models/issue_analysis.py; frontend/src/features/issues/pages/AIAnalysisPage.tsx

**API / contract:** Analysis contract D: problem_summary, possible_cause, severity, affected_areas, recommendations, confidence

**Existing tests / verification:** backend/app/tests/ai/agents/issue_analyzer/test_main.py; backend/app/tests/ai/context/test_issue_context.py; backend/app/tests/ai/prompts/test_issue_analysis.py (passed in 108); backend/app/tests/api/test_issue_analysis.py; backend/app/tests/services/test_issue_analysis_service.py (unrun)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F11 Root Cause Analysis | Partial | Structured possible_cause exists; context uses issue metadata/comments, not verified source evidence. | High | Critical | 1-3 h | D4 | Clearly label possible cause as inference; cite verified evidence when available. |
| F12 Issue Summary | Partial | Structured problem_summary generated/persisted and shown; live integrated flow unverified. | Medium | Critical | 0.5-1 h | D4 | Summary belongs to selected issue; regenerate/failure history remains readable. |
| F13 Affected Files | Partial | affected_areas are free model text; no verified affected-file contract at analysis stage. | High | Critical | 2-4 h | D4 | Observed paths/evidence separated from guesses; nonexistent paths never shown as verified. |
| F14 Confidence Score | Partial | Backend contract stores bounded confidence; analysis page does not display it. | Medium | High | 0.5-1 h | D4 | Display confidence including zero/null and provenance without claiming calibrated accuracy. |

## 8. AI Engineering Plan

**Source:** ai/agents/engineering_planner/schemas.py; ai/agents/engineering_planner/validation.py; backend/app/services/engineering_plan_service.py; backend/app/repositories/engineering_plan_repository.py; backend/app/models/engineering_plan.py; frontend/src/features/issues/pages/EngineeringPlanPage.tsx; frontend/src/features/issues/utils/effort.ts

**API / contract:** Plan contract E; absent fields explicitly identified in rows

**Existing tests / verification:** backend/app/tests/ai/agents/engineering_planner/test_main.py; backend/app/tests/ai/agents/engineering_planner/test_validation.py; backend/app/tests/ai/context/test_engineering_plan_context.py (passed); backend/app/tests/api/test_engineering_plan.py; backend/app/tests/services/test_engineering_plan_service.py (unrun)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F15 Business Impact | Missing | No business-impact field in planner contract, DB model or UI. | Medium | High | 1-2 h | D4 | Structured impact stored and rendered; older plans remain readable. |
| F16 Estimated Complexity | Partial | Task qualitative complexity exists; no explicit plan-level assessment. | Medium | High | 0.5-1 h | D4 | Consistent task/plan complexity interpretation and unknown handling. |
| F17 Risk Level | Missing | No structured plan risk field; issue severity is not implementation risk. | High | Critical | 1-2 h | D4 | Persist risk/rationale and highlight high-risk work before approval. |
| F18 Estimated Development Time | Partial | Frontend maps qualitative complexity to rough hours/days; no server estimate contract. | Low | Medium | 0.5-1 h | D4 | Explicitly label heuristic guidance and assumptions; no guaranteed delivery claim. |
| F19 Required Files | Missing | Planner has no required-file field; verified task files arrive later in workflow. | High | Critical | 2-4 h | D4-D5 | Plan/file evidence is validated and carried into authorized task scope. |
| F20 Dependencies | Partial | Duplicate/unknown/self/cyclic dependencies rejected by tested validator; full flow unverified. | High | Critical | 0.5-1 h | D4 | Invalid dependency graphs fail with actionable errors; valid order survives persistence. |
| F21 Implementation Strategy | Partial | Approach and task descriptions exist; missing file evidence limits implementation readiness. | Medium | Critical | 0.5-1 h | D4 | Actionable bounded tasks linked to approved strategy; no broad uncontrolled task. |
| F22 Testing Strategy | Partial | testing_strategy list exists; it is planned verification, not execution evidence. | Medium | High | 0.5-1 h | D4 | Specific tests/regressions visible and preserved separately from executed results. |
| F23 Rollback Plan | Missing | No rollback field in plan schema, persistence or screen. | High | High | 1-2 h | D4 | Reviewable recovery guidance persists and appears before approval. |
| F24 Human Plan Approval | Partial | Approval/rejection persists; graph/service gate exists; concurrent decisions need verification. | High | Critical | 1-2 h | D4 | Rejected/unapproved/stale plan cannot execute; concurrent decisions resolve atomically. |

## 9. Repository Understanding

**Source:** ai/agents/repository_analyzer/main.py; ai/agents/repository_analyzer/limits.py; ai/agents/repository_analyzer/candidates.py; ai/tools/code_parser.py; ai/tools/content_budget.py; backend/app/services/github_repository_reader.py; frontend/src/features/workflow/components/RepositoryUnderstandingCard.tsx

**API / contract:** Workflow contract F: repository_understanding snapshot

**Existing tests / verification:** backend/app/tests/ai/workflow/test_repository_analyzer.py; backend/app/tests/ai/workflow/test_repository_tools.py; backend/app/tests/ai/workflow/test_context_manager.py (passed); backend/app/tests/github/repositories/test_repository_content.py (present/unrun)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F25 Architecture Summary | Partial | AI/heuristic summary and UI exist; pure analyzer tests pass; live path unverified. | Medium | Critical | 1-2 h | D5 | Summary cites observed structure and labels fallback instead of inventing components. |
| F26 Folder Structure | Partial | Bounded tree/source paths exist; UI emphasizes files rather than navigable structure. | Low | High | 0.5-1 h | D5 | Relevant folders displayed accurately with truncation/limit cues. |
| F27 Related Modules | Partial | Import-verified relationships exist; JS/TS parser is deliberately limited. | Medium | Critical | 1-2 h | D5 | Show verified relationships and unsupported/unknown cases honestly. |
| F28 Important Files | Partial | Workflow startup records only files read at the pinned SHA; executable tasks retain only repository-verified paths and coding refetches them at that SHA. Missing/binary/oversized labeling is still limited. | Medium | Critical | 0.5-1 h | D5-D6 | Every verified file was read at the pinned ref; missing/binary/oversized files labeled. |
| F29 Bounded Repository Inspection | Complete | Tree, candidate, file-size, per-excerpt, file-count and total coding-context limits are enforced in the analyzer, reader and executor with deterministic tests. | Medium | Critical | — | D5 | Limits hold through GitHub reader and coding context, including oversized/failure cases. |

## 10. AI Task Breakdown

**Source:** ai/agents/task_breakdown/main.py; ai/agents/coordinator/main.py; ai/graph/state.py; ai/graph/devpilot_graph.py; frontend/src/features/workflow/components/WorkflowTasks.tsx

**API / contract:** Workflow contract F: tasks, current_task_id, stages

**Existing tests / verification:** backend/app/tests/ai/workflow/test_agents.py; backend/app/tests/ai/workflow/test_devpilot_graph.py; backend/app/tests/ai/workflow/test_state.py (passed); backend/app/tests/api/test_workflows_api.py (present/unrun)

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F30 Task Decomposition | Partial | Plan tasks converted to ExecutableTask; pure breakdown tests pass. | Medium | Critical | 0.5-1 h | D5 | Multiple actionable tasks with scope/outcomes persist correctly and reach executor. |
| F31 Task Dependencies | Complete | Planner validation rejects invalid graphs and the execution API returns conflict until every prerequisite is completed. | Medium | Critical | — | D5 | Unknown/cyclic dependencies rejected; API refuses task until prerequisites complete. |
| F32 Task Execution Order | Complete | Tasks remain deterministically ordered; the backend atomically claims eligible tasks and overlays earlier validated proposals onto later task baselines. | Medium | Critical | — | D5 | Execution follows dependency order and uses prior validated changes as next baseline. |

## 11. Coding Agent

**Source:** backend/app/services/workflow_service.py; backend/app/api/v1/workflows.py; ai/agents/coding_agent/main.py; ai/agents/coding_agent/schemas.py; ai/agents/coding_agent/validator.py; github/branches/fetcher.py; frontend/src/features/workflow/components/CodeChangeViewer.tsx

**API / contract:** POST /api/v1/workflows/{run_id}/tasks/{task_id}/execute; WorkflowRunResponse embeds per-task branch and code_change records.

**Existing tests / verification:** backend/app/tests/ai/workflow/test_coding_agent_contracts.py; test_coding_context_and_prompts.py; test_git_branch_isolation.py; test_patch_validator.py; backend/app/tests/api/test_workflows_api.py (all pass in the isolated backend suite).

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F33 Code Patch | Complete | The configured LLMClient generates one structured proposal for an approved, eligible task using bounded verified source context; successful results persist in the run. | Medium | Critical | — | D5 | Approved eligible task receives verified bounded source context and returns persisted scoped change. |
| F34 Git Diff | Complete | Unified diffs are reconstructed server-side from trusted originals and validated proposed content, then displayed without claiming a commit. | Medium | Critical | — | D5 | Diff reconstructed from trusted baseline and proposed content; actions/content/headers agree. |
| F35 Code Explanation | Complete | Persisted summaries, per-file explanations and risk notes appear in the expandable code-change viewer. | Low | High | — | D5 | Viewer explains verified changes and risks for each changed file. |
| F36 Safe Patch Validation | Complete | Fail-closed validation covers normalized scope, protected paths, create/modify/delete rules, duplicates, trusted originals, derived diffs and supported syntax. | Medium | Critical | — | D5 | Hostile paths, nested secrets, unapproved creates and malformed/inconsistent patches fail closed. |
| F37 Isolated Branch | Complete | Execution creates or verifies a namespaced remote branch at the pinned SHA after checking current default branch, permissions and protection; truthful status is persisted/displayed. | Medium | Critical | — | D5 | Actual branch SHA/status/permissions persisted; protected target denied; preview distinguished. |

## 12. Impact Analysis

**Source:** ai/graph/state.py and ai/agents/repository_analyzer/schemas.py provide pre-change context only; candidate CodingAgent schema has files/risk_notes/dependencies_added. No impact module.

**API / contract:** Day 7 adds persisted `post_change.impact` data to the workflow contract and a post-change execution endpoint.

**Existing tests / verification:** Day 7 unit/API tests cover validated paths, verified relationships, manifest comparison, persistence, authorization and retry behavior.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F38 Modified Modules | Complete | Day 8 retains validated-path derivation and adds persisted risk, compatibility, regression and provenance fields. | Medium | High | 1-2 h | D7 | Modified modules derived from validated changed paths, linked to run/task. |
| F39 Affected Components | Complete | Day 8 records relationship evidence provenance and continues to report uncertainty when repository evidence is absent. | Medium | High | 2-3 h | D7 | Affected components tied to observed relationships and patch; uncertainty explicit. |
| F40 Dependency Changes | Partial | Trusted `package.json` and `requirements*.txt` diffs are supported; Day 8 explicitly lists unsupported manifest formats, so full ecosystem coverage remains incomplete. | High | High | 2-3 h | D7 | Manifest additions/removals/versions derived from diff and require developer review. |

## 13. Testing Agent

**Source:** Day 7 adds `ai/agents/testing_agent/main.py` and persists its result in the existing workflow context JSON.

**API / contract:** The workflow post-change contract includes structured test status, commands, coverage, regression status, environment and limitations.

**Existing tests / verification:** Unit/API/browser fixtures verify fail-closed `not_run` behavior and that coverage is never fabricated. No controlled disposable executor exists yet.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F41 Testing Agent | Partial | Day 9.1 adds explicit opt-in execution of server-allowlisted Python syntax/tests in disposable Docker containers with non-root execution, no network/socket/secrets, read-only inputs/root, bounded tmpfs/CPU/memory/PIDs/time/output, cleanup, persisted command evidence, and UI rendering. Unsupported file types and syntax-only checks remain truthfully `not_run`; broader repository test discovery is not implemented. | High | Critical | 4-8 package h | D7+ conditional | Approved tests execute in bounded isolated environment; structured provenance/results persisted. |
| F42 Test Summary | Partial | Structured persisted summaries distinguish recommended commands from commands actually executed and expose explicit not-run reasons. | Medium | High | 1-2 within package h | D7+ conditional | Summary reports actual executed cases, exit status, failures and not-run cases. |
| F43 Coverage | Partial | Contract and UI expose measured coverage only; Day 7 correctly reports unavailable because no test command ran. | Medium | High | 1-2 within package h | D7+ conditional | Only measured coverage shown with tool/run provenance; unavailable remains unavailable. |
| F44 Regression Check | Partial | Contract and UI expose regression status and recommendations; controlled execution remains unavailable, so status is `not_run`. | High | Critical | 2-4 within package h | D7+ conditional | Existing approved regression suite checked against controlled patch; failures block success. |

## 14. Review Agent

**Source:** Day 7 adds `ai/agents/review_agent/main.py` and persists its structured result in workflow context.

**API / contract:** The workflow post-change contract includes review mode/model, evidence-linked findings, security/performance/maintainability summaries, score and limitations.

**Existing tests / verification:** Deterministic provider unit/API/browser fixtures verify schema validation, changed-path restrictions, persistence and provider-failure retry. Live-provider behavior is unverified.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F45 Security Review | Partial | Provider-backed structured assessment is restricted to changed-path evidence and explicitly labeled as AI review, not a security scanner. | High | Critical | 3-5 within review h | D7+ conditional | Actionable evidence-linked findings, explicit limitations and approval gate. |
| F46 Performance Review | Partial | Provider-backed assessment can report evidence-linked risks; it explicitly does not claim measured benchmarks. | Medium | High | 1-2 within review h | D7+ conditional | Potential regression findings tied to changed code; no fabricated benchmarks. |
| F47 Maintainability Score | Partial | Day 7 exposes a bounded AI assessment with rationale, model and limitations; it is not presented as measured quality. | Low | Medium | 1-2 within review h | D7+ conditional | Documented rubric; result clearly AI assessment, not measured quality guarantee. |

## 15. Documentation Agent

**Source:** Day 7 implements `ai/documentation/main.py` and an editable preview in `PostChangePanel.tsx`.

**API / contract:** The post-change contract persists generated PR title, description and changelog preview from verified workflow evidence.

**Existing tests / verification:** Deterministic provider unit/API/browser fixtures verify generated preview content and persistence. Local UI edits are intentionally not persisted yet.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F48 PR Title | Complete | Day 8 saves bounded editable titles in a versioned workflow/repository/issue/plan/proposal-bound draft. | Medium | High | 1 within docs h | D7 conditional | Title reflects validated work and is editable before publication. |
| F49 PR Description | Complete | Day 8 persists editable descriptions plus testing/review/limitations summaries and binds the saved version to publication approval. | Medium | High | 2-3 within docs h | D7 conditional | Preview includes verified summary, implementation, actual tests and risks. |
| F50 Changelog | Complete | Day 8 persists bounded editable changelog content with optimistic version checking and refresh-safe retrieval. | Low | Medium | 1 within docs h | D7 conditional | Concise change record linked to completed work; no invented outcomes. |

## 16. Pull Request

**Source:** github/utils/client.py provides low-level HTTP operations; candidate github/branches/fetcher.py creates refs only. No commit/PR service or approval model.

**API / contract:** No publication approval or PR API.

**Existing tests / verification:** No commit/PR pipeline tests.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F51 Developer Review Before PR | Complete | Day 8 adds persisted human review, exact proposal/document/base binding, explicit tests-not-run acknowledgment, expiring final approval and stale-input invalidation. | High | Critical | 2-3 within PR h | D7+ conditional | Review exact patch/tests/docs/base SHA; changed result invalidates approval. |
| F52 GitHub Pull Request Creation | Partial | Day 9 adds owner-scoped read-only recovery for interrupted publication. It verifies the exact parent, commit message, changed-file set, file contents/deletions, branch head and PR head/base before persisting recovery; duplicate mutation and stale approval paths pass deterministic tests. Live GitHub mutation remains intentionally unverified. | High | Critical | 12-20 package h | D7+ conditional | Approved validated changes committed to isolated branch; idempotent PR URL persisted; never merged automatically. |

## 17. Reports

**Source:** backend/app/models/workflow.py; backend/app/repositories/workflow_repository.py; backend/app/services/workflow_service.py; frontend/src/features/workflow/pages/WorkflowsListPage.tsx; frontend/src/features/workflow/components/WorkflowTimeline.tsx; ai/reporting/main.py stub; frontend/src/features/reports/index.ts stub

**API / contract:** Existing Workflow contract F; no reports/metrics API.

**Existing tests / verification:** backend/app/tests/api/test_workflows_api.py (present/unrun); graph tests passed; no aggregate/report tests.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F53 Engineering Timeline | Partial | WorkflowEvent timeline exists; all events currently persist after graph returns. | Medium | High | 2-3 h | D6-D7 | Durable chronological stages/progress/failures survive reload and interruption. |
| F54 Engineering Statistics | Partial | Day 7 adds owner-scoped validation/test/review outcomes and a strict delivered-change success ratio. Duration and provider telemetry are not recorded, so they remain unavailable. | Medium | Medium | 2-3 h | D7 | Counts/durations calculated from stored runs with scope/time-window definitions. |
| F55 AI Performance | Missing | No measured provider timing/token/cost telemetry; model_used alone is insufficient. | Medium | Medium | 2-4 h | D7+ conditional | Only recorded AI timings/usage displayed; estimates labeled; no data means unavailable. |
| F56 Success Rate | Complete | Day 7 defines success as a terminal completed run with non-empty tasks, every task completed and one persisted code change per task; denominator is terminal completed/failed/cancelled runs under active filters. | Medium | Medium | 1-2 h | D7 | Explicit success definition/denominator from stored results, including zero-run behavior. |
| F57 Workflow History | Complete | Day 6 adds owner-scoped paginated report history with repository/status/date filters and exact run-ID navigation; persisted task outcomes and code-change counts are shown. | Medium | High | 2-3 h | D6-D7 | Select older runs by ID, correct repo filtering/pagination, persisted events/tasks readable. |

## 18. Knowledge Base

**Source:** ai/memory/context_manager.py is a per-run context builder; backend/app/models/workflow.py stores snapshots. No knowledge model/repository/API/page.

**API / contract:** No knowledge contract; proposed PostgreSQL extension only.

**Existing tests / verification:** Context manager tests pass; no knowledge storage/retrieval/access tests.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F58 Engineering Knowledge Base | Missing | No knowledge model/repository/service/API/UI; ContextManager is per-run context only. | High | Critical | 8-12 package h | D7-D8 conditional | Structured authorized repo-scoped knowledge with provenance and bounded retrieval. |
| F59 Issue Knowledge | Missing | Issue analysis history exists but no reusable knowledge record or retrieval pipeline. | Medium | High | 1-2 within knowledge h | D7-D8 conditional | Store approved issue conclusions with issue/repo/run references and access checks. |
| F60 Solution Knowledge | Missing | No solution knowledge persistence. | High | Critical | 2-3 within knowledge h | D7-D8 conditional | Only verified successful solution evidence stored and associated with task/base SHA. |
| F61 Future Learning | Missing | No lessons lifecycle. | Medium | High | 1-2 within knowledge h | D7-D8 conditional | Reusable lessons include provenance, relevance and staleness metadata. |
| F62 Knowledge Retrieval for AI | Missing | No AI knowledge retrieval; no vector DB should be added by default. | High | Critical | 3-4 within knowledge h | D7-D8 conditional | Bounded authorized project retrieval; current source evidence wins; no cross-project leakage. |

## 19. Dashboard

**Source:** frontend/src/features/dashboard/pages/DashboardPage.tsx; frontend/src/features/dashboard/components/DashboardTable.tsx

**API / contract:** No dashboard aggregate API; reuse B/C/F or add minimal reviewed projection.

**Existing tests / verification:** No dashboard tests found.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F63 Engineering Dashboard | Complete | Day 6 dashboard API and UI use owner-scoped persisted counts plus recent repository, issue, and workflow records with loading, error/retry, and empty states. | Medium | High | 2-4 h | D3,D7 | Real repository/issue/workflow data; one consistent loading/empty/error/success state. |

## 20. Notifications

**Source:** frontend/src/app/App.tsx notifications Placeholder; frontend/src/components/AppHeader.tsx

**API / contract:** No notifications/read-unread contract.

**Existing tests / verification:** No notification tests found.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F64 Workflow Notifications | Complete | Day 6 persists deduplicated plan-decision, workflow, and coding-task outcome notifications per user; list, unread count, mark-read/all-read, navigation, and empty state are implemented and tested. | Low | Medium | 2-4 h | D8 conditional | Meaningful events only, accurate read/unread persistence and clear empty state. |

## 21. Settings

**Source:** frontend/src/app/App.tsx settings Placeholder; frontend/src/features/onboarding/store/onboardingStore.ts; backend/app/services/project_configuration_service.py; backend/app/services/project_configuration_validation_service.py; frontend/src/store/themeStore.ts

**API / contract:** Repository configuration in B; no general settings API.

**Existing tests / verification:** backend/app/tests/services/test_project_configuration_service.py; backend/app/tests/repositories/test_project_configuration_repository.py (present/unrun).

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F65 Application Settings | Partial | Day 6 replaces the placeholder with authenticated account/GitHub status, persisted repository configuration summaries, validated configuration links, and logout. No unsupported global preference toggles are advertised; some stored project flags still need full runtime enforcement. | Medium | Medium | 2-4 h | D3,D8 | Supported settings validated/saved and enforced; unsupported toggles not advertised. |

## 22. User Profile

**Source:** frontend/src/features/auth/store/profileStore.ts; frontend/src/features/auth/api/profileApi.ts; backend/app/api/v1/auth.py; backend/app/schemas/user.py; frontend/src/features/profile/index.ts stub

**API / contract:** GET /api/v1/auth/me only; no profile-save contract.

**Existing tests / verification:** backend/app/tests/api/test_auth_me_profile.py (present/unrun); no profile UI tests.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F66 User / Developer Profile | Complete | Day 6 adds a refresh-safe profile route using `/auth/me`, real avatar/username/email/account timestamps, loading/error retry, and read-only labeling for GitHub-managed identity. No unsupported editor is shown. | Low | Medium | 1-3 h | D8 conditional | Real user details with loading/error; only approved editable fields persist. |

## 23. UI / UX

**Source:** frontend/src/layouts/AppLayout.tsx; frontend/src/components/AppSidebar.tsx; frontend/src/components/AppHeader.tsx; frontend/src/styles/dark.css; frontend/src/styles/theme.css; frontend/src/features/issues/components/AsyncState.tsx; frontend/src/api/client.ts; frontend/src/features/auth/api/authenticatedClient.ts

**API / contract:** Existing A-F; per-screen state contract in ROUTES.md.

**Existing tests / verification:** Frontend build passes; lint blocked; no UI behavioral suite.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F67 Global UI Redesign | Partial | Shared shell/theme exist; older screens and placeholder/data inconsistencies remain. | Medium | Critical | 4-8 shared h | D2-D8 | Coherent minimal theme across shipped routes, without changing working API behavior. |
| F68 Loading / Skeleton States | Partial | Loaders and disabled actions exist; no systematic skeleton coverage or duplicate-request tests. | Medium | Critical | 1-3 shared h | D2-D8 | Relevant operations preserve layout and disable duplicate mutations while loading. |
| F69 Empty States | Partial | Shared issue empty state exists; dashboard contradicts populated state; latest-plan swallows errors. | Medium | High | 1-2 shared h | D2-D8 | Empty only after successful empty response; useful next action and no contradictions. |
| F70 Error States | Partial | Publication UI surfaces safe backend permission, rate-limit, timeout, stale-approval and reconciliation messages. Day 9.1 browser checks verified missing-branch, mismatched-file and timeout failures plus retry and duplicate-action prevention. Other screens still contain generic dependency failures. | High | Critical | 2-4 shared h | D2-D8 | Safe actionable errors and retry with correct unauthorized/forbidden precedence. |
| F71 Offline / Network States | Partial | GitHub client has timeouts/errors and Query retries once; Axios timeout/offline UX absent. | High | Critical | 3-5 shared h | D2-D8 | Offline, timeout, backend/GitHub/AI failure, 401/403/rate limit differentiated and bounded. |

## 24. Animations

**Source:** frontend/src/styles/animations.css; frontend/src/styles/theme.css; frontend/src/features/splash/pages/SplashScreen.tsx

**API / contract:** No API; visual behavior.

**Existing tests / verification:** No motion/browser tests; static CSS only.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F72 Professional Motion System | Partial | CSS transitions/splash exist; common reduced-motion policy not found in inspected style paths. | Low | Medium | 1-2 h | D8 | Subtle nonblocking transitions, reduced motion, no delay to core actions. |

## 25. Responsive Design

**Source:** frontend/src/features/dashboard/styles/dashboard-shell.css; frontend/src/features/workflow/styles/workflow.css; frontend/src/features/issues/styles/issues-shared.css

**API / contract:** No API; layout behavior.

**Existing tests / verification:** Build passes; responsive browser pass not performed.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F73 Responsive Application | Partial | Media rules exist; no browser verification of narrow layout or large diffs. | Medium | High | 2-4 h | D3-D8 | 1440/1024/768 px flows, long names/tasks/errors and horizontal code scroll remain usable. |

## 26. State Management & Data Consistency

**Source:** frontend/src/app/providers/QueryProvider.tsx; frontend/src/features/workflow/hooks/useWorkflows.ts; frontend/src/features/auth/utils/signOut.ts; frontend/src/features/issues/pages/IssuesListPage.tsx

**API / contract:** A-F and identity-scoped cache semantics.

**Existing tests / verification:** No frontend behavioral cache/concurrency tests; backend workflow API tests present/unrun.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F74 Consistent Server-State Handling | Partial | Query workflow cache plus effect-based pages; swallowed errors and identity cache gaps. | High | Critical | 2-4 h | D2,D6 | No stale cross-user data, bounded requests, backend-consistent task state after refresh/retry. |

## 27. AI Reliability

**Source:** ai/llm/base.py; ai/llm/gemini_client.py; ai/llm/mock_client.py; backend/app/services/llm_client_factory.py; ai/agents/engineering_planner/validation.py

**API / contract:** LLMClient.generate_structured(response_model); A-F typed schemas.

**Existing tests / verification:** backend/app/tests/ai/llm/test_gemini_client.py; test_mock_client.py and agent validation tests (passed); test_llm_client_factory.py service tests unrun.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F75 Provider Abstraction | Complete | LLMClient and deterministic providers remain tested. Day 9.1 made Gemini's strict Pydantic schemas compatible with google-genai 1.20, added a bounded SDK timeout, retained Pydantic response revalidation, and completed a non-sensitive live structured Gemini smoke with the configured model. | Medium | Critical | — | D4 | All agents use existing abstraction; deterministic tests and a separately recorded live smoke. |
| F76 Structured AI Output | Partial | Pydantic and semantic plan validation tested; candidate coding identity/content checks incomplete. | High | Critical | 2-4 shared h | D4-D5 | Malformed/schema-valid-but-unsafe outputs rejected without corrupting persistent state. |

## 28. Security

**Source:** .gitignore; backend/app/models/github_account.py; backend/app/models/user_session.py; github/utils/client.py; frontend/src/features/auth/store/authStore.ts. Patch/branch source only on feature/coding as section 11.

**API / contract:** Security applies to A-G; no active patch API.

**Existing tests / verification:** Existing auth/security tests present; candidate validator/branch tests unrun; current-index env path check performed.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F77 Secret Protection | Partial | Env files ignored/untracked currently; raw credential storage/log risks and tracked venv config remain. | High | Critical | 2-4 h | D2,D9 | No secrets in output/index; safe logging/storage decisions documented and tested. |
| F78 Protected Branches | Complete | Active branch creation rejects default/development/production targets and protected existing/created branches, and verifies the exact source SHA. | Medium | Critical | — | D5 | All unsafe default/protected targets denied before mutation; existing feature branch verified. |
| F79 AI Patch Safety | Complete | The active coding endpoint enforces ownership, current approval, atomic eligibility, verified scope and fail-closed structured patch validation; generated code is never executed. | Medium | Critical | — | D5 | Fail-closed task/path/content validation; no arbitrary generated execution. |

## 29. Testing & Quality

**Source:** backend/app/tests/conftest.py; backend/pytest.ini; tests/conftest.py; tests/integration/test_api.py stub; frontend/package.json; Makefile

**API / contract:** All active A-F and candidate G once integrated.

**Existing tests / verification:** 108 AI + 7 repository tests passed; 315 test functions statically inventoried, not collected total; no frontend test script.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F80 End-to-End Testing | Partial | API/database journeys cover the persisted lifecycle. Day 9.1 adds an isolated browser fixture verifying reconciliation loading, deterministic remote failures, retry, verified recovery, refresh persistence, duplicate prevention and navigation. Live GitHub publication remains awaiting a designated repository and explicit write authorization. | High | Critical | 2-4 h | D3-D9 | Core happy path plus approval denial, invalid patch, network and permission failures verified. |
| F81 Regression Testing | Partial | Day 9.1 complete safe backend suite passes: 405 passed and 13 opt-in tests skipped. Real Docker runner cases, frontend production build, ESLint, Alembic head and isolated browser reconciliation checks pass. Live GitHub mutation remains unverified. | High | Critical | 1-2 shared h | D2-D10 | Relevant isolated unit/API/DB/frontend checks pass and Week 1-5 flow remains intact. |

## 30. Deployment

**Source:** docker-compose.yml; backend/alembic/env.py; backend/app/core/config.py; backend/app/main.py; backend/requirements.txt; frontend/package.json; docs/developer-guide/README.md

**API / contract:** Root/health and A-F; environment and migration contracts.

**Existing tests / verification:** Build/import/read-only PostgreSQL+Redis checks pass; clean-install/migration round-trip/live demo not verified.

| ID / feature | Status | Missing functionality / evidence | Risk | Requirement priority | Effort | Target day | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| F82 Demo/Deployment Readiness | Partial | Day 9 verifies the complete Alembic chain on a fresh isolated PostgreSQL database at single head `f7a8b9c0d1e2` and makes the pytest database migration-aware. Docker startup, clean install and live demo remain unverified. | High | High | 3-5 h | D9-D10 | Known demo repo/issue; documented env/commands; clean DB migration and full journey pass. |

## Cross-cutting final acceptance (requirements sections 31-34)

For each shipped operation, verify relevant initial/loading/success/empty/error/retry/offline/timeout/unauthorized/forbidden/validation/disabled/in-progress/completed/failed/cancelled behavior. Unsupported states/actions must not imply implemented capability. The per-route gaps are in ROUTES.md.

Final core scenario: OAuth -> configured repository -> issue -> analysis -> plan -> approval -> bounded repository understanding -> dependent tasks -> coding -> validation -> truthful isolated branch status -> persisted diff/explanation -> history. Add testing/review/docs/PR/reports/knowledge only when included and verified; mark omitted final requirements deferred, not complete.

No new ORM/state framework/orchestration framework/vector database or autonomous merge/deployment is proposed. Test/build/security/diff review and a known demo repo/issue are release gates. See SPRINT_PLAN.md for concrete day-level sequencing and acceptance.

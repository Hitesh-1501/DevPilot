# Recursive audit inventory

Application root: `D:/web projects/DevPilot`. Reference root: `C:/Users/Asus/Documents/DevPilotAI_resouces`.

## Inspection scope and evidence quality

Git-tracked application artifacts were enumerated recursively and Python source AST-parsed. Dependencies, ignored environments, Git internals, caches and generated assets were not treated as application implementation. Current checkout contains 421 inspected tracked files outside the virtual environment. There are 67 original reference artifacts. Root .venv is a junction to backend/.venv; .venv/pyvenv.cfg remains tracked and is separately called out in the audit.

Detailed reading focused on routers/contracts, auth/configuration/ownership, orchestration/context/analyzers, repositories/models/migrations, GitHub HTTP/content access, frontend routing/state/screens, manifests and test fixtures. This is a source and baseline-verification audit, not a line-by-line correctness proof of every file or third-party dependency.

Read the quality/safety rules, final requirements, current status, original ten-day plan, UI behavior, theme/visual rules, and Week 1-5 historical records. Read internal architecture/developer/API/AI/database documents as supporting context; their completion claims were checked against code.

## Visual/reference review

- Flows.pdf: all five pages rendered and viewed (cover plus four diagrams). Confirmed separate authentication/setup, normal repository navigation, approved AI execution, and later-stage paths. Illustrated implementation labels were not accepted as proof.
- target screens.pdf: all thirteen pages rendered and visually reviewed as page contact sheets. Includes landing/auth, dashboard/issues, analysis/plan/workflow/diff, testing/review/docs/PR, reports/knowledge, repository screens and states. Text at small collage scale is not treated as an exact UI specification.
- Architectures and diagrams.pdf: all eight pages rendered and reviewed as contact sheets, covering AI/backend/frontend/database/patch/context/flow diagrams. Many later entities remain conceptual.
- color theme.pdf: all seven pages text-extracted; values compared with existing theme direction. Markdown theme/UI rules and actual CSS remain authoritative.
- project vision.pdf: 56 pages inventoried/text-extracted; executive product vision reviewed. Final Requirements supplies the actionable feature checklist.
- theme/preview.pdf: 23 pages inventoried/text-extracted; not a pixel-by-pixel visual acceptance review. Standalone PNGs and DOCX counterparts inventoried as references; duplicate DOCX documents were not independently rendered.
- No live application browser screenshots or responsive visual certification are claimed.

Read-only extraction scripts, rendered reference pages/contact sheets, and JSON inventory are in the reference root under audit-working. These are audit intermediates, not product assets and not tracked in the application repo. Original reference files were preserved.

## File counts

| Top-level source area | Files |
|---|---:|
| (root) | 10 |
| ai | 46 |
| backend | 165 |
| docs | 19 |
| frontend | 135 |
| github | 20 |
| shared | 13 |
| tests | 13 |

## Test inventory

Static function scan found 315 test functions (parametrization can change collected-case counts). This is not a pytest collection count. 108 AI tests and 7 root mocked repository tests were executed successfully; other test files below were only inspected/inventoried.

| Test file | Functions |
|---|---:|
| `backend/app/tests/ai/agents/engineering_planner/test_main.py` | 7 |
| `backend/app/tests/ai/agents/engineering_planner/test_validation.py` | 12 |
| `backend/app/tests/ai/agents/issue_analyzer/test_main.py` | 7 |
| `backend/app/tests/ai/context/test_engineering_plan_context.py` | 3 |
| `backend/app/tests/ai/context/test_issue_context.py` | 3 |
| `backend/app/tests/ai/llm/test_gemini_client.py` | 8 |
| `backend/app/tests/ai/llm/test_mock_client.py` | 3 |
| `backend/app/tests/ai/prompts/test_engineering_plan.py` | 4 |
| `backend/app/tests/ai/prompts/test_issue_analysis.py` | 5 |
| `backend/app/tests/ai/workflow/test_agents.py` | 10 |
| `backend/app/tests/ai/workflow/test_context_manager.py` | 4 |
| `backend/app/tests/ai/workflow/test_devpilot_graph.py` | 8 |
| `backend/app/tests/ai/workflow/test_repository_analyzer.py` | 16 |
| `backend/app/tests/ai/workflow/test_repository_tools.py` | 12 |
| `backend/app/tests/ai/workflow/test_state.py` | 6 |
| `backend/app/tests/api/test_auth.py` | 8 |
| `backend/app/tests/api/test_auth_me_profile.py` | 3 |
| `backend/app/tests/api/test_engineering_plan.py` | 13 |
| `backend/app/tests/api/test_github_oauth.py` | 5 |
| `backend/app/tests/api/test_github_oauth_exchange.py` | 2 |
| `backend/app/tests/api/test_github_repositories.py` | 6 |
| `backend/app/tests/api/test_issue_analysis.py` | 6 |
| `backend/app/tests/api/test_issues.py` | 8 |
| `backend/app/tests/api/test_workflows_api.py` | 9 |
| `backend/app/tests/conftest.py` | 1 |
| `backend/app/tests/core/test_security.py` | 4 |
| `backend/app/tests/github/issues/test_fetcher.py` | 19 |
| `backend/app/tests/github/repositories/test_fetcher.py` | 25 |
| `backend/app/tests/github/repositories/test_repository_content.py` | 8 |
| `backend/app/tests/github/test_client.py` | 1 |
| `backend/app/tests/github/test_pagination.py` | 4 |
| `backend/app/tests/repositories/test_engineering_plan_repository.py` | 8 |
| `backend/app/tests/repositories/test_issue_analysis_repository.py` | 6 |
| `backend/app/tests/repositories/test_issue_repository.py` | 4 |
| `backend/app/tests/repositories/test_project_configuration_repository.py` | 1 |
| `backend/app/tests/repositories/test_repository_repository.py` | 4 |
| `backend/app/tests/schemas/test_auth.py` | 3 |
| `backend/app/tests/services/test_auth_service.py` | 1 |
| `backend/app/tests/services/test_engineering_plan_service.py` | 10 |
| `backend/app/tests/services/test_github_account_client_integration.py` | 1 |
| `backend/app/tests/services/test_github_account_client_service.py` | 1 |
| `backend/app/tests/services/test_github_oauth_service.py` | 6 |
| `backend/app/tests/services/test_issue_analysis_service.py` | 6 |
| `backend/app/tests/services/test_issue_sync_service.py` | 6 |
| `backend/app/tests/services/test_llm_client_factory.py` | 2 |
| `backend/app/tests/services/test_oauth_handoff_service.py` | 3 |
| `backend/app/tests/services/test_project_configuration_service.py` | 1 |
| `backend/app/tests/services/test_repository_sync_service.py` | 2 |
| `backend/app/tests/services/test_session_cleanup.py` | 3 |
| `backend/app/tests/services/test_session_service.py` | 1 |
| `backend/app/tests/test_health.py` | 4 |
| `backend/app/tests/test_repositories.py` | 3 |
| `backend/app/tests/utils/test_github_oauth.py` | 2 |
| `tests/unit/test_repository_repository.py` | 7 |

## Migration inventory

- `backend/alembic/versions/121c89de30b6_add_engineering_plan_approval_status.py`
- `backend/alembic/versions/222b24b5e3fc_add_issues_table.py`
- `backend/alembic/versions/2883f8e19f36_initial_database_setup.py`
- `backend/alembic/versions/7e0546fc6cc7_add_issue_analyses_table.py`
- `backend/alembic/versions/883f47261bc3_add_project_configuration.py`
- `backend/alembic/versions/8f2966dd1c00_add_repository_model.py`
- `backend/alembic/versions/b35ceb13764b_add_engineering_plans_table.py`
- `backend/alembic/versions/c7d2a9e4f1b3_add_workflow_runs_and_events.py`
- `backend/alembic/versions/dc8f3a21f07c_create_user_authentication_models.py`

Nine revisions, one head c7d2a9e4f1b3. Live local database version matched via read-only query. Ten application tables: users, github_accounts, user_sessions, repositories, project_configurations, issues, issue_analyses, engineering_plans, workflow_runs, workflow_events. No migration was applied.

## Original reference artifacts

| Resource-relative path | Bytes |
|---|---:|
| `DevPilot_Current_Status.md` | 10435 |
| `DevPilot_Final_10_Day_Plan.md` | 12097 |
| `DevPilot_Final_Requirements (1).md` | 32562 |
| `DevPilot_Quality_And_Safety_Rules.md` | 10401 |
| `DevPilot_Theme_UI_Rules.md` | 5879 |
| `DevPilot_UI_Behavior_And_States.md` | 9992 |
| `DevPilot_Visual_Design_Requirements.md` | 5266 |
| `Week_1_Completed.md` | 19598 |
| `Week_2_Completed.md` | 20598 |
| `Week_3_Completed.md` | 17183 |
| `Week_4_Completed.md` | 19616 |
| `Week_5_Completed.md` | 24148 |
| `Architectures/ai_engine.png` | 1998246 |
| `Architectures/application_user_flow.png` | 1814163 |
| `Architectures/Architectures and diagrams.docx` | 12604655 |
| `Architectures/Architectures and diagrams.pdf` | 2496339 |
| `Architectures/backend.png` | 1778218 |
| `Architectures/coding_agent workflow.png` | 1782169 |
| `Architectures/database er diagram.png` | 1679542 |
| `Architectures/frontend.png` | 1703279 |
| `Architectures/future_scope and final audit.png` | 2030318 |
| `Architectures/future_scope.png` | 2030318 |
| `Architectures/high-level-system.png` | 1677368 |
| `Architectures/lang_workflow diagram.png` | 1751601 |
| `Architectures/module dependency.png` | 1772977 |
| `Architectures/patch_validation.png` | 1725423 |
| `Architectures/repository understanding.png` | 1881484 |
| `devpilot plan/project vision.docx` | 63929 |
| `devpilot plan/project vision.pdf` | 348380 |
| `flows/AI Analysis , planning.png` | 1619252 |
| `flows/authentication.png` | 1376437 |
| `flows/Flows.docx` | 4259208 |
| `flows/Flows.pdf` | 623082 |
| `flows/later stage module.png` | 1784429 |
| `flows/repository and issue.png` | 1421308 |
| `images/virtual design system.png` | 1689388 |
| `logo/devpilot logo.png` | 928689 |
| `logo/devpilot_trans_logo.png` | 1366537 |
| `logo/df13e324-4909-488d-a84d-57bb9c291608.png` | 1366537 |
| `structure/ai-architecture.png` | 1980894 |
| `structure/App flow.png` | 1834740 |
| `structure/backend-architecture.png` | 1605698 |
| `structure/devpilot repository structure.png` | 1697140 |
| `structure/frontend-architecture.png` | 1598931 |
| `structure/github-oauth-flow.png` | 1637876 |
| `structure/high-level-system-architecture.png` | 1567695 |
| `structure/module-dependency-diagram.png` | 1746026 |
| `theme/color theme.pdf` | 41702 |
| `theme/Preview.docx` | 33405268 |
| `theme/preview.pdf` | 3443206 |
| `week plans/target screens.docx` | 23011988 |
| `week plans/target screens.pdf` | 2716287 |
| `week plans/Phase 1/ChatGPT Image Oct 8, 2026, 06_19_01 PM-1.png` | 1675679 |
| `week plans/Phase 1/ChatGPT Image Oct 8, 2026, 06_19_03 PM-2.png` | 1642494 |
| `week plans/Phase 1/ChatGPT Image Oct 8, 2026, 06_19_05 PM-3.png` | 1695596 |
| `week plans/Phase 1/ChatGPT Image Oct 8, 2026, 06_19_06 PM-4.png` | 1799255 |
| `week plans/Phase 2/DevPilot AI Engineering Dashboard-4.png` | 1811120 |
| `week plans/Phase 2/DevPilot AI Engineering Workflow Board-1.png` | 1835050 |
| `week plans/Phase 2/DevPilot AI Engineering Workflow Dashboard-3.png` | 1823411 |
| `week plans/Phase 2/DevPilot Phase 2 Workflow Dashboard-2.png` | 1838479 |
| `week plans/Phase 3/DevPilot Phase 3 Dashboard UI Mockup-2.png` | 1781356 |
| `week plans/Phase 3/DevPilot Phase 3 UI Mockup-1.png` | 1743775 |
| `week plans/Phase 4/DevPilot Phase 4 Testing and Review Dashboard-1.png` | 1838580 |
| `week plans/Phase 4/DevPilot Phase 4 Testing and Review Dashboard-2.png` | 1906939 |
| `week plans/Phase 5/DevPilot Dark UI Dashboard Collage-2.png` | 1796781 |
| `week plans/Phase 5/DevPilot Dark UI Showcase-1.png` | 1737693 |
| `week plans/Phase 6/DevPilot Phase 6 UI States Board.png` | 1606855 |

## Application source/artifact paths

This inventory predates the new audit documents and AGENTS.md. Paths identify implementation candidates; stubs are not complete features.

```text
.coverage
.env.example
.gitignore
LICENSE
Makefile
README.md
SETUP_COMPLETE.md
ai/__init__.py
ai/agents/__init__.py
ai/agents/coordinator/__init__.py
ai/agents/coordinator/main.py
ai/agents/engineering_planner/__init__.py
ai/agents/engineering_planner/main.py
ai/agents/engineering_planner/schemas.py
ai/agents/engineering_planner/validation.py
ai/agents/issue_analyzer/__init__.py
ai/agents/issue_analyzer/main.py
ai/agents/issue_analyzer/schemas.py
ai/agents/repository_analyzer/__init__.py
ai/agents/repository_analyzer/candidates.py
ai/agents/repository_analyzer/limits.py
ai/agents/repository_analyzer/main.py
ai/agents/repository_analyzer/schemas.py
ai/agents/scoping/__init__.py
ai/agents/scoping/main.py
ai/agents/task_breakdown/__init__.py
ai/agents/task_breakdown/main.py
ai/context/__init__.py
ai/context/engineering_plan_context.py
ai/context/issue_context.py
ai/documentation/__init__.py
ai/documentation/main.py
ai/graph/__init__.py
ai/graph/devpilot_graph.py
ai/graph/state.py
ai/llm/__init__.py
ai/llm/base.py
ai/llm/gemini_client.py
ai/llm/mock_client.py
ai/memory/__init__.py
ai/memory/context_manager.py
ai/prompts/__init__.py
ai/prompts/engineering_plan.py
ai/prompts/issue_analysis.py
ai/prompts/repository_understanding.py
ai/reporting/__init__.py
ai/reporting/main.py
ai/tools/__init__.py
ai/tools/code_parser.py
ai/tools/content_budget.py
ai/tools/repository_source.py
ai/tools/tokens.py
ai/workflows/__init__.py
backend/.env.example
backend/.gitignore
backend/alembic.ini
backend/alembic/env.py
backend/alembic/script.py.mako
backend/alembic/versions/121c89de30b6_add_engineering_plan_approval_status.py
backend/alembic/versions/222b24b5e3fc_add_issues_table.py
backend/alembic/versions/2883f8e19f36_initial_database_setup.py
backend/alembic/versions/7e0546fc6cc7_add_issue_analyses_table.py
backend/alembic/versions/883f47261bc3_add_project_configuration.py
backend/alembic/versions/8f2966dd1c00_add_repository_model.py
backend/alembic/versions/b35ceb13764b_add_engineering_plans_table.py
backend/alembic/versions/c7d2a9e4f1b3_add_workflow_runs_and_events.py
backend/alembic/versions/dc8f3a21f07c_create_user_authentication_models.py
backend/app/__init__.py
backend/app/api/__init__.py
backend/app/api/dependencies.py
backend/app/api/router.py
backend/app/api/v1/__init__.py
backend/app/api/v1/auth.py
backend/app/api/v1/github.py
backend/app/api/v1/health.py
backend/app/api/v1/issues.py
backend/app/api/v1/workflows.py
backend/app/config/__init__.py
backend/app/config/settings.py
backend/app/core/__init__.py
backend/app/core/config.py
backend/app/core/exception_handlers.py
backend/app/core/exceptions.py
backend/app/core/logging.py
backend/app/core/redis.py
backend/app/core/security.py
backend/app/database/__init__.py
backend/app/database/base.py
backend/app/database/session.py
backend/app/main.py
backend/app/middleware/__init__.py
backend/app/middleware/request_logging.py
backend/app/models/__init__.py
backend/app/models/engineering_plan.py
backend/app/models/github_account.py
backend/app/models/issue.py
backend/app/models/issue_analysis.py
backend/app/models/project_configuration.py
backend/app/models/repository.py
backend/app/models/user.py
backend/app/models/user_session.py
backend/app/models/workflow.py
backend/app/repositories/__init__.py
backend/app/repositories/engineering_plan_repository.py
backend/app/repositories/github_account_repository.py
backend/app/repositories/issue_analysis_repository.py
backend/app/repositories/issue_repository.py
backend/app/repositories/project_configuration_repository.py
backend/app/repositories/repository_repository.py
backend/app/repositories/user_repository.py
backend/app/repositories/user_session_repository.py
backend/app/repositories/workflow_repository.py
backend/app/schemas/__init__.py
backend/app/schemas/auth.py
backend/app/schemas/engineering_plan.py
backend/app/schemas/error.py
backend/app/schemas/github.py
backend/app/schemas/github_configuration.py
backend/app/schemas/health.py
backend/app/schemas/issue.py
backend/app/schemas/issue_analysis.py
backend/app/schemas/repository.py
backend/app/schemas/user.py
backend/app/schemas/workflow.py
backend/app/services/__init__.py
backend/app/services/auth_service.py
backend/app/services/engineering_plan_service.py
backend/app/services/github_account_client_service.py
backend/app/services/github_account_service.py
backend/app/services/github_oauth_service.py
backend/app/services/github_repository_reader.py
backend/app/services/issue_analysis_service.py
backend/app/services/issue_service.py
backend/app/services/issue_sync_service.py
backend/app/services/llm_client_factory.py
backend/app/services/oauth_handoff_service.py
backend/app/services/oauth_state_service.py
backend/app/services/project_configuration_service.py
backend/app/services/project_configuration_validation_service.py
backend/app/services/repository_sync_service.py
backend/app/services/session_service.py
backend/app/services/workflow_service.py
backend/app/tests/__init__.py
backend/app/tests/ai/__init__.py
backend/app/tests/ai/agents/__init__.py
backend/app/tests/ai/agents/engineering_planner/__init__.py
backend/app/tests/ai/agents/engineering_planner/test_main.py
backend/app/tests/ai/agents/engineering_planner/test_validation.py
backend/app/tests/ai/agents/issue_analyzer/__init__.py
backend/app/tests/ai/agents/issue_analyzer/test_main.py
backend/app/tests/ai/context/__init__.py
backend/app/tests/ai/context/test_engineering_plan_context.py
backend/app/tests/ai/context/test_issue_context.py
backend/app/tests/ai/llm/__init__.py
backend/app/tests/ai/llm/test_gemini_client.py
backend/app/tests/ai/llm/test_mock_client.py
backend/app/tests/ai/prompts/__init__.py
backend/app/tests/ai/prompts/test_engineering_plan.py
backend/app/tests/ai/prompts/test_issue_analysis.py
backend/app/tests/ai/workflow/__init__.py
backend/app/tests/ai/workflow/helpers.py
backend/app/tests/ai/workflow/test_agents.py
backend/app/tests/ai/workflow/test_context_manager.py
backend/app/tests/ai/workflow/test_devpilot_graph.py
backend/app/tests/ai/workflow/test_repository_analyzer.py
backend/app/tests/ai/workflow/test_repository_tools.py
backend/app/tests/ai/workflow/test_state.py
backend/app/tests/api/__init__.py
backend/app/tests/api/test_auth.py
backend/app/tests/api/test_auth_me_profile.py
backend/app/tests/api/test_engineering_plan.py
backend/app/tests/api/test_github_oauth.py
backend/app/tests/api/test_github_oauth_exchange.py
backend/app/tests/api/test_github_repositories.py
backend/app/tests/api/test_issue_analysis.py
backend/app/tests/api/test_issues.py
backend/app/tests/api/test_workflows_api.py
backend/app/tests/conftest.py
backend/app/tests/core/test_security.py
backend/app/tests/github/__init__.py
backend/app/tests/github/issues/__init__.py
backend/app/tests/github/issues/test_fetcher.py
backend/app/tests/github/repositories/__init__.py
backend/app/tests/github/repositories/test_fetcher.py
backend/app/tests/github/repositories/test_repository_content.py
backend/app/tests/github/test_client.py
backend/app/tests/github/test_pagination.py
backend/app/tests/repositories/test_engineering_plan_repository.py
backend/app/tests/repositories/test_issue_analysis_repository.py
backend/app/tests/repositories/test_issue_repository.py
backend/app/tests/repositories/test_project_configuration_repository.py
backend/app/tests/repositories/test_repository_repository.py
backend/app/tests/schemas/__init__.py
backend/app/tests/schemas/test_auth.py
backend/app/tests/services/test_auth_service.py
backend/app/tests/services/test_engineering_plan_service.py
backend/app/tests/services/test_github_account_client_integration.py
backend/app/tests/services/test_github_account_client_service.py
backend/app/tests/services/test_github_oauth_service.py
backend/app/tests/services/test_issue_analysis_service.py
backend/app/tests/services/test_issue_sync_service.py
backend/app/tests/services/test_llm_client_factory.py
backend/app/tests/services/test_oauth_handoff_service.py
backend/app/tests/services/test_project_configuration_service.py
backend/app/tests/services/test_repository_sync_service.py
backend/app/tests/services/test_session_cleanup.py
backend/app/tests/services/test_session_service.py
backend/app/tests/test_health.py
backend/app/tests/test_repositories.py
backend/app/tests/utils/test_github_oauth.py
backend/app/utils/__init__.py
backend/app/utils/github_oauth.py
backend/pytest.ini
backend/requirements.txt
backend/scripts/__init__.py
backend/scripts/cleanup_dev_database.py
backend/scripts/user_data_overview.sql
backend/test_localsystem.txt
docker-compose.yml
docs/README.md
docs/ai/README.md
docs/api/README.md
docs/architecture/README.md
docs/architecture/images/ai-architecture.png
docs/architecture/images/backend-architecture.png
docs/architecture/images/frontend-architecture.png
docs/architecture/images/github-oauth-flow.png
docs/architecture/images/high-level-system-architecture.png
docs/architecture/images/module-dependency-diagram.png
docs/database/README.md
docs/database/ai-module-schema.png
docs/database/analytics-schema.png
docs/database/authentication-schema.png
docs/database/database-schema.png
docs/database/er-diagram.png
docs/database/github-module-schema.png
docs/database/table-relationship-diagram.png
docs/developer-guide/README.md
frontend/.env.example
frontend/.gitignore
frontend/README.md
frontend/eslint.config.js
frontend/index.html
frontend/package-lock.json
frontend/package.json
frontend/postcss.config.js
frontend/public/favicon.svg
frontend/public/icons.svg
frontend/src/api/client.ts
frontend/src/app/App.tsx
frontend/src/app/providers/QueryProvider.tsx
frontend/src/app/providers/ThemeProvider.tsx
frontend/src/assets/devpilot-ai-workflow.png
frontend/src/assets/devpilot-logo.png
frontend/src/assets/github-integration.png
frontend/src/assets/hero.png
frontend/src/assets/react.svg
frontend/src/assets/vite.svg
frontend/src/components/AppHeader.tsx
frontend/src/components/AppSidebar.tsx
frontend/src/components/layout/index.ts
frontend/src/features/auth/api/authApi.ts
frontend/src/features/auth/api/authenticatedClient.ts
frontend/src/features/auth/api/profileApi.ts
frontend/src/features/auth/index.ts
frontend/src/features/auth/pages/GitHubCallbackPage.tsx
frontend/src/features/auth/pages/LoginPage.tsx
frontend/src/features/auth/store/authStore.ts
frontend/src/features/auth/store/profileStore.ts
frontend/src/features/auth/styles/github-callback.css
frontend/src/features/auth/styles/login.css
frontend/src/features/auth/utils/signOut.ts
frontend/src/features/dashboard/components/DashboardTable.tsx
frontend/src/features/dashboard/components/EmptyStateCard.tsx
frontend/src/features/dashboard/components/QuickAction.tsx
frontend/src/features/dashboard/components/RepositoryCard.tsx
frontend/src/features/dashboard/components/StatCard.tsx
frontend/src/features/dashboard/index.ts
frontend/src/features/dashboard/pages/DashboardPage.tsx
frontend/src/features/dashboard/styles/dashboard-shell.css
frontend/src/features/dashboard/styles/dashboard.css
frontend/src/features/dashboard/styles/index.ts
frontend/src/features/engineering-plan/index.ts
frontend/src/features/issues/api/analysisApi.ts
frontend/src/features/issues/api/engineeringPlanApi.ts
frontend/src/features/issues/api/issuesApi.ts
frontend/src/features/issues/components/AsyncState.tsx
frontend/src/features/issues/components/Badge.tsx
frontend/src/features/issues/components/Pagination.tsx
frontend/src/features/issues/index.ts
frontend/src/features/issues/pages/AIAnalysisPage.tsx
frontend/src/features/issues/pages/EngineeringPlanPage.tsx
frontend/src/features/issues/pages/IssueDetailPage.tsx
frontend/src/features/issues/pages/IssuesListPage.tsx
frontend/src/features/issues/styles/ai-analysis.css
frontend/src/features/issues/styles/engineering-plan.css
frontend/src/features/issues/styles/issue-detail.css
frontend/src/features/issues/styles/issues-list.css
frontend/src/features/issues/styles/issues-shared.css
frontend/src/features/issues/utils/effort.ts
frontend/src/features/issues/utils/formatTime.ts
frontend/src/features/issues/utils/priority.ts
frontend/src/features/landing/components/AIAgentsSection.tsx
frontend/src/features/landing/components/FeatureSection.tsx
frontend/src/features/landing/components/FinalCTA.tsx
frontend/src/features/landing/components/GithubIntegrationSection.tsx
frontend/src/features/landing/components/HeroSection.tsx
frontend/src/features/landing/components/HowItWorks.tsx
frontend/src/features/landing/components/LandingFooter.tsx
frontend/src/features/landing/components/LandingNavbar.tsx
frontend/src/features/landing/components/SectionHeading.tsx
frontend/src/features/landing/data/landing.data.ts
frontend/src/features/landing/index.ts
frontend/src/features/landing/pages/LandingPage.tsx
frontend/src/features/landing/styles/landing.css
frontend/src/features/onboarding/api/githubApi.ts
frontend/src/features/onboarding/components/ConfirmDialog.tsx
frontend/src/features/onboarding/components/OnboardingFrame.tsx
frontend/src/features/onboarding/components/OnboardingStepper.tsx
frontend/src/features/onboarding/components/RedirectProgressRing.tsx
frontend/src/features/onboarding/components/SaveProgressOverlay.tsx
frontend/src/features/onboarding/hooks/useBrowserBackGuard.ts
frontend/src/features/onboarding/index.ts
frontend/src/features/onboarding/pages/ConfigurationPage.tsx
frontend/src/features/onboarding/pages/PermissionsPage.tsx
frontend/src/features/onboarding/pages/ProjectConfigurationPage.tsx
frontend/src/features/onboarding/pages/ReadyPage.tsx
frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx
frontend/src/features/onboarding/store/onboardingStore.ts
frontend/src/features/onboarding/styles/configuration.css
frontend/src/features/onboarding/styles/dialog.css
frontend/src/features/onboarding/styles/onboarding.css
frontend/src/features/onboarding/styles/permissions.css
frontend/src/features/onboarding/styles/project-configuration.css
frontend/src/features/onboarding/styles/ready.css
frontend/src/features/onboarding/styles/repository-access.css
frontend/src/features/onboarding/styles/save-progress.css
frontend/src/features/profile/index.ts
frontend/src/features/reports/index.ts
frontend/src/features/repositories/index.ts
frontend/src/features/settings/index.ts
frontend/src/features/splash/pages/SplashScreen.tsx
frontend/src/features/splash/styles/splash.css
frontend/src/features/splash/utils/splashSession.ts
frontend/src/features/workflow/api/workflowApi.ts
frontend/src/features/workflow/components/RepositoryUnderstandingCard.tsx
frontend/src/features/workflow/components/WorkflowTasks.tsx
frontend/src/features/workflow/components/WorkflowTimeline.tsx
frontend/src/features/workflow/hooks/useWorkflows.ts
frontend/src/features/workflow/pages/WorkflowPage.tsx
frontend/src/features/workflow/pages/WorkflowsListPage.tsx
frontend/src/features/workflow/styles/workflow.css
frontend/src/features/workflow/utils/runStatus.ts
frontend/src/hooks/useTheme.ts
frontend/src/layouts/AppLayout.tsx
frontend/src/main.tsx
frontend/src/routes/ProtectedRoute.tsx
frontend/src/routes/index.ts
frontend/src/store/themeStore.ts
frontend/src/styles/animations.css
frontend/src/styles/components.css
frontend/src/styles/dark.css
frontend/src/styles/globals.css
frontend/src/styles/markdown.css
frontend/src/styles/scrollbar.css
frontend/src/styles/theme.css
frontend/src/styles/typography.css
frontend/src/styles/utilities.css
frontend/tailwind.config.js
frontend/tsconfig.app.json
frontend/tsconfig.json
frontend/tsconfig.node.json
frontend/vite.config.ts
github/__init__.py
github/auth/__init__.py
github/auth/oauth.py
github/branches/__init__.py
github/branches/fetcher.py
github/issues/__init__.py
github/issues/fetcher.py
github/issues/models.py
github/repositories/__init__.py
github/repositories/contents.py
github/repositories/fetcher.py
github/repositories/models.py
github/repositories/tree.py
github/utils/__init__.py
github/utils/client.py
github/utils/exceptions.py
github/utils/pagination.py
github/utils/rate_limit.py
github/webhooks/__init__.py
github/webhooks/handler.py
package-lock.json
pytest.toml
shared/__init__.py
shared/constants/__init__.py
shared/constants/config.py
shared/enums/__init__.py
shared/enums/status.py
shared/exceptions/__init__.py
shared/exceptions/errors.py
shared/helpers/__init__.py
shared/helpers/utils.py
shared/models/__init__.py
shared/models/base.py
shared/types/__init__.py
shared/types/common.py
tests/__init__.py
tests/ai/__init__.py
tests/ai/test_agents.py
tests/benchmarks/__init__.py
tests/benchmarks/benchmark.py
tests/conftest.py
tests/integration/__init__.py
tests/integration/test_api.py
tests/performance/__init__.py
tests/performance/test_performance.py
tests/unit/__init__.py
tests/unit/test_backend.py
tests/unit/test_repository_repository.py
```

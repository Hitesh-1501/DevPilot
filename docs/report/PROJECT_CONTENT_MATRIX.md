# Project content and evidence matrix

Audit baseline: current `codex/day-10-ui-redesign` checkout, 15 October 2026. This authoring task does not change application code, databases or GitHub state. Source evidence outranks historical completion claims. External literature is verified through primary papers/official documentation and cited numerically in the report.

| Report area | Primary local evidence | Classification and limits |
|---|---|---|
| Introduction and intended lifecycle | Resources `DevPilot_Final_Requirements (1).md`, `devpilot plan/project vision.pdf`, `DevPilot_Final_10_Day_Plan.md` | Intended scope; knowledge retention/autonomous completion are planned, not implementation claims |
| Literature review | SWE-bench, SWE-agent, ReAct, MetaGPT, ChatDev primary arXiv pages; GitHub/FastAPI/LangGraph official documentation | Verifiable references; no benchmark comparison or claimed DevPilot performance |
| Planning and management | `docs/sprint/day-1/SPRINT_PLAN.md`, Day 7–10 reports, resources Week 1–5 reports | Documented sprint slots; estimates separated; individual responsibilities and expenditure not recorded |
| Requirements and states | Resources quality/theme/UI behavior/visual requirements; actual API/React source | Implemented state handling with screenshot-specific limitations |
| Frontend | `frontend/package.json`, `frontend/src/features`, routes and shared shell | Implemented React/TypeScript/Vite; TanStack Query/Zustand; no invented mobile app or microservices |
| API/service/repository | `backend/app/api/v1`, services, repositories | Implemented layered FastAPI/SQLAlchemy; 48 route operations inventoried in `work/routes.json` |
| Authentication and Redis | Auth API, session/OAuth-state/handoff services, user/account/session models | Implemented OAuth and durable sessions; Redis holds expiring OAuth state and handoff, not an assumed Celery workflow queue |
| Repository/issues/configuration | GitHub/issues APIs, GitHub client, repository/configuration/issue models | Implemented ownership, sync, branch/config validation; private access remains permission/scope dependent |
| Analysis/planning/history/files | AI analyzer/planner schemas/prompts; engineering-plan service/API; Section 05 report | Implemented structured persistence and human approval; file suggestions remain unverified until repository evidence |
| Repository understanding | Analyzer/source/context modules; Section 06 reports | Implemented bounded reads; heuristic fallback distinct from AI interpretation |
| Task handling/coding | Task Breakdown/Coordinator/Coding Agent; workflow service; Section 06 Task 1/2 reports | Implemented proposal preparation, clarification and reviewable inspection artifacts; no proof of functional correctness from patch validity |
| Diff and code integrity | PatchValidator, unified diff generator/parser, Kotlin regression tests | Implemented trusted new baselines; historical additions-only patches cannot reconstruct removed code |
| Impact/testing/review/docs | Actual agents, post-change schemas/service, Docker runner, publication service | Implemented bounded impact/review/docs. Testing execution partial: controlled Python allowlist only; Docker runtime cases skipped, no verified Kotlin execution |
| Publication | Publication models/service, `github/publication.py`, Day 9.1 report | Implemented separate approval/digests/reconciliation. Documented live one-file Markdown PR #2; not a verified live Kotlin feature implementation |
| Database/ER | 14 actual SQLAlchemy entities and Alembic chain | Implemented relations; tasks/proposals/findings stored as workflow JSONB, not fabricated task/file tables |
| Dashboard/reports/notifications/settings | Application API/services and React pages | Implemented available projections/preferences; no invented analytics, benchmark or knowledge database |
| Testing evidence | Section 06 Task 2 report: 201 AI passed/4 skipped, 50 API passed, 18 frontend passed; Day 9 broad suite 403/9 | Historical verified run results, not rerun for document authoring; scopes overlap and must not be summed into a complete-suite coverage claim |
| Results/screenshots | Actual `docs/sprint/day-10/**/visuals` and Section 06 screenshot artifacts | Real application captures; deterministic fixture screens labeled accordingly; target designs excluded as implementation proof |
| Future scope | Outstanding limitations in current source and sprint reports | Planned safe runner expansion, live Kotlin acceptance, private access checks, knowledge retention and full UI acceptance |

## Resource coverage

Located and inspected the resources master template and previous draft (content reference only), vision/architecture/flow/target/existing-screen PDFs, current status/final requirements/10-day plan/quality/theme/UI behavior/visual requirements and Week 1–5 completion reports. PDFs containing image-only diagrams/screens were identified as visual references, not authoritative implemented schemas. Previous-draft formatting is not reused.

## Screenshot provenance and missing evidence

Available current artifacts include landing/login, repository-selection fixture screens, analysis/planning/approval/history, repository context, coordinator, cancellation/failure, diff views and the latest Start screen/mobile view. The blank configuration capture was excluded. An earlier actual issue-detail capture from the resources current-design directory supplies the publication-smoke request. The complete desktop diff capture is used so the patch remains visible. No current authenticated dashboard, reports/notifications or live GitHub PR screenshot is asserted if an appropriate capture is absent. The recorded PR URL/commit are technical evidence from Day 9.1; no new publication or provider request is made for this report.

## Diagrams

Generate architecture, modules, use cases, context and level-1 DFDs, OAuth/onboarding, analysis/planning, agent/task dependency, proposal lifecycle, approval sequence, actual ER relations, activity/state and testing/review diagrams. Split ER by identity/project and workflow/publication for readability. A separate Gantt with calendar completion dates is omitted because sprint slots and historical workdays do not establish an agreed project-wide calendar or individual allocation.

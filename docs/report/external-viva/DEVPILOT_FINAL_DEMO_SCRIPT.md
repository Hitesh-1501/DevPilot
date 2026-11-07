# DevPilot Final Demonstration Script

## 1-minute introduction

“DevPilot is an AI Engineering Execution Platform developed as our final-year
project. Instead of treating AI as a chatbot that immediately generates code,
DevPilot manages a traceable engineering workflow: it connects an authorized
GitHub repository, analyses an issue, prepares a versioned plan, requires human
approval, understands repository evidence, coordinates dependent tasks, creates
reviewable proposals, records impact/testing/review/documentation evidence, and
requires a second explicit approval before publication. PostgreSQL preserves the
authoritative history, Redis supports short-lived coordination, FastAPI enforces
security, and React presents truthful workflow states. AI output is always
untrusted until deterministic validation and human review.”

## 3-minute explanation

1. Explain the problem: code generation alone ignores planning, evidence, tests,
   review and publication safety.
2. Show the layered stack: React/TypeScript, FastAPI, PostgreSQL, Redis, LangGraph,
   specialized agents, GitHub clients and controlled runners.
3. Explain the hybrid architecture: LangGraph prepares repository understanding,
   tasks and coordination; services own durable execution/publication.
4. Explain the two human gates: plan approval and publication approval with typed
   `PUBLISH` confirmation.
5. Explain truthfulness: unverified paths, failed providers, blocked dependencies,
   and `not_run` tests remain visible.
6. State evidence boundary: deterministic/persisted suites pass; live provider,
   live publication and final browser acceptance are not claimed.

## 10-15 minute screen walkthrough

| Time | Screen | What to demonstrate/say |
|---|---|---|
| 0:00 | Landing/Login | purpose, GitHub OAuth, no credentials exposed to frontend |
| 0:45 | Dashboard | real saved repository/issue/workflow summaries; refresh is read-only |
| 1:30 | Repositories | bounded search, visibility/language filters, explicit sync |
| 2:15 | Repository detail | source branch, permission/configuration validation, issue navigation |
| 3:00 | Issues/Issue detail | synchronized issue evidence; comments best-effort |
| 3:45 | AI Analysis | evidence vs inference, confidence, history, optional similar solutions |
| 5:00 | Engineering Plan | append-only versions, tasks/dependencies/risk/testing, approval gate |
| 6:15 | AI Workflow list | current stage, truthful lifecycle, historical runs |
| 7:00 | Workflow workspace | timeline vs selected view, Activity History, no auto-execution |
| 8:00 | Coding/Diff | trusted originals, authorized files, actual +/- lines, validations |
| 9:15 | Impact/Testing/Review | repository relationships, executed vs `not_run`, findings/failures |
| 10:30 | Documentation/Publication | evidence-linked draft, separate approval, PUBLISH control; stop before write |
| 12:00 | Reports | versioned lifecycle evidence and truthful metrics |
| 13:00 | Knowledge Base | reviewed public knowledge, deterministic matching, no-AI preview |
| 14:00 | Settings/Profile | account/provider/configuration and GitHub activity evidence |
| 14:30 | Conclusion | safety, traceability, limitations and academic learning |

## Architecture explanation

Use the high-level diagram in the Technical Architecture Guide. Say: “The browser
calls FastAPI. Routers authenticate, services enforce business rules, repositories
use SQLAlchemy/PostgreSQL, and Redis stores short-lived OAuth coordination. The
LLM proposes structured outputs, while deterministic validators and services own
permissions, transitions and publication. LangGraph is only the preparation
boundary, not the entire workflow.”

## Complete workflow explanation

Use one sentence per stage: repository/issue evidence -> analysis -> versioned
plan -> human approval -> repository understanding -> task graph -> explicit
coding/inspection -> impact -> controlled testing -> review -> documentation ->
separate publication approval -> explicit confirmation -> PR evidence -> report ->
eligible public knowledge.

## Safe demo checklist

- Use a fixture or designated disposable public repository/account.
- Verify backend/frontend/PostgreSQL/Redis before the examiner arrives.
- Confirm no real publication is armed; keep publication on review/prepare only.
- Use deterministic provider fixtures unless a live call was separately approved.
- Never reveal `.env`, tokens, OAuth secrets, private source or encryption keys.
- Prepare one completed, one failed and one `not_run` saved workflow.
- Keep current screenshots and diagrams locally available.
- Do not run generated code on the host.

## Backup plan (no internet/Gemini/GitHub)

1. Use the four current screenshots for Dashboard, Repositories, Reports and
   Settings.
2. Open an already persisted fixture-backed workflow and navigate saved stages;
   navigation is read-only.
3. Show deterministic saved analysis/plan/proposals/diff/post-change evidence.
4. Explain the offline gate and session preservation with source/test evidence.
5. Use architecture Mermaid diagrams and database entity diagram.
6. Show test ledgers and explicitly state that live behavior is unavailable, not
   successful.

## Final 30-second conclusion

“DevPilot’s contribution is not unrestricted code generation. It is a secure,
evidence-backed engineering workflow where source identity, task scope, state,
tests and human decisions remain traceable. The project demonstrates full-stack
architecture, AI orchestration, OAuth security, persistence, concurrency,
responsible AI and verification. Its remaining live and infrastructure limits are
documented rather than hidden, which is part of the engineering outcome.”


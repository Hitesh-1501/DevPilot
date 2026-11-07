# DevPilot External Viva: 100 Questions and Answers

Answers are written for a 30-60 second spoken response. “Follow-up” adds depth for
questions an examiner may probe further.

## A. Introduction, problem and novelty

**Q01. What is DevPilot?**  
DevPilot is an AI Engineering Execution Platform that connects GitHub issue
evidence to planning, approved task execution, reviewable proposals, validation,
documentation, reporting and separately approved publication.

**Q02. What problem does it solve?**  
AI coding tools often focus on generating code while repository understanding,
planning, dependencies, tests, review and publication remain fragmented. DevPilot
makes those activities one persisted, traceable workflow.

**Q03. Why is it not just an AI chatbot?**  
A chatbot returns text. DevPilot binds structured outputs to an owned repository,
pinned SHA, approved plan, task scope, validation evidence and human decisions.

**Q04. What is the core innovation?**  
The innovation is human-controlled, evidence-backed AI execution: LLMs propose,
deterministic services validate, PostgreSQL records, and humans approve sensitive
transitions.

**Q05. Who are the target users?**  
Software developers, student teams and small engineering teams that want
repository-aware assistance without giving an AI unrestricted write control.

**Q06. What is the main project objective?**  
To demonstrate a practical multi-agent engineering platform that is explainable,
secure, traceable and honest about unverified results.

**Q07. What does “engineering-first” mean?**  
It means the platform understands context and creates a reviewable plan before
implementation, then validates and documents evidence after implementation.

**Q08. What are practical use cases?**  
Issue analysis, implementation planning, dependent task coordination, scoped code
proposal, diff review, test evidence, PR documentation, reports and solution reuse.

**Q09. What makes this a suitable final-year project?**  
It integrates frontend, backend, databases, OAuth, AI orchestration, security,
concurrency, testing, DevOps boundaries and responsible AI in one system.

**Q10. What is outside the verified scope?**  
Final live Gemini/GitHub publication acceptance, full authenticated viewport
testing, two JVM runner profiles, private knowledge policy and production deploy.

## B. Technology and frontend

**Q11. Why React and TypeScript?**  
React supports stateful component screens and TypeScript catches contract errors
across complex workflow states before runtime.

**Q12. Why Vite?**  
Vite provides fast development and an optimized production build. DevPilot also
uses route-level lazy loading to reduce initial JavaScript.

**Q13. How is routing organized?**  
React Router defines public, protected onboarding and protected application
routes. One nested protected shell owns session/connectivity checks.

**Q14. Why one protected shell?**  
Leaf-level shells previously revalidated on every route and showed repeated
connection loading. One shell preserves layout and uses an in-shell route fallback.

**Q15. What does TanStack Query do?**  
It manages server data, caching, request state and targeted invalidation after
mutations. Account identity changes clear scoped cached data.

**Q16. What does Zustand do?**  
It stores authentication and local account/application state that does not belong
in the server cache.

**Q17. How are stale frontend responses prevented?**  
Requests use cancellation/request identity and query keys. Pages such as Knowledge
Base ignore late responses after retry, route or account changes.

**Q18. How does repository suggestion search work?**  
After two characters it performs bounded, case-insensitive owner/name matching,
debounces/cancels stale reads and supports Arrow, Enter and Escape.

**Q19. How is accessibility addressed?**  
Semantic controls, focus rings, keyboard tabs/radio groups/dialog traps, live
announcements, reduced motion and responsive layouts are implemented and tested.

**Q20. What frontend performance improvement was measured?**  
Route-level code splitting reduced the recorded initial JS chunk to 353.80 kB in
the D3 build. Follow-up: this is build size, not a production latency benchmark.

## C. Backend and persistence

**Q21. Why FastAPI?**  
FastAPI provides typed async APIs, dependency injection, Pydantic validation and
OpenAPI contracts suitable for service-oriented workflow operations.

**Q22. Explain the backend layers.**  
Routers handle HTTP, services enforce domain rules, repositories query SQLAlchemy,
models persist to PostgreSQL, and schemas define validated contracts.

**Q23. Why PostgreSQL?**  
The workflow needs transactions, foreign keys, indexes, account isolation,
concurrency controls and durable JSONB evidence—not only a document cache.

**Q24. Why Redis?**  
Redis handles short-lived OAuth state/handoff and coordination. PostgreSQL remains
authoritative for users, workflow and evidence.

**Q25. What is an ORM?**  
SQLAlchemy maps Python model classes to relational tables while still allowing
explicit constraints, transactions and queries.

**Q26. What is Alembic?**  
Alembic versions schema changes so upgrades and downgrades are reviewable and
testable. DevPilot has 23 revision files and recorded one final head.

**Q27. What is a foreign key?**  
It binds one record to another, such as a workflow run to its approved plan, and
prevents invalid relationships.

**Q28. How is account isolation enforced?**  
Authenticated user identity is checked at API/service queries; repositories and
downstream records must belong to that user's connected account.

**Q29. Why use transactions?**  
Transactions make related state changes atomic, such as recording a decision and
event, so partial contradictory state is avoided.

**Q30. Why not keep a DB lock during Gemini or Docker work?**  
External work may be slow. DevPilot commits an attempt claim, releases the lock,
then reacquires and compare-saves, supporting cancellation and concurrency.

## D. GitHub, authentication and security

**Q31. How does GitHub OAuth work?**  
The backend creates browser-bound one-time state in Redis, handles the callback,
exchanges the code, encrypts credentials and returns a short-lived handoff.

**Q32. What is JWT used for?**  
JWT access tokens authenticate DevPilot API calls; refresh sessions are tracked so
expiry/logout can be enforced.

**Q33. Why AES-GCM?**  
AES-GCM encrypts GitHub tokens and authenticates ciphertext, detecting tampering.
Key IDs support controlled key rotation.

**Q34. Does read permission allow publication?**  
No. Read access permits source inspection/local proposals; publication separately
rechecks current write/PR permission and branch protection.

**Q35. How are private repositories handled?**  
They require explicit separate OAuth authorization and external-AI disclosure.
DevPilot never silently broadens the standard scope.

**Q36. What is source SHA pinning?**  
A commit SHA identifies the exact repository snapshot used by analysis, plan,
workflow and publication, preventing silent source drift.

**Q37. How are protected files blocked?**  
Path normalization and depth-independent rules reject `.git`, `.env*`, `.ssh`,
`.aws`, protected GitHub/config paths and unauthorized files.

**Q38. How is prompt injection addressed?**  
Repository/knowledge text is untrusted data inside bounded context. It cannot
change authorization, tools, task scope or publication rules; outputs are validated.

**Q39. Can AI directly publish code?**  
No. A separate human review/approval, exact evidence digest, typed `PUBLISH`,
confirmation and permission recheck are mandatory.

**Q40. How are secrets protected in errors/logs?**  
Errors are sanitized and bounded; tokens, raw credentials, private response bodies
and hidden repository content must not be logged or returned.

## E. LangGraph and agents

**Q41. What is an AI agent in DevPilot?**  
It is a bounded component with a specific input, prompt/context, structured output
and validator—not an unrestricted autonomous process.

**Q42. Why LangGraph instead of only direct API calls?**  
LangGraph provides typed state and deterministic preparation transitions for
repository understanding, task breakdown and coordination.

**Q43. Which stages actually use LangGraph?**  
The pre-coding preparation boundary. Coding, post-change, reporting, knowledge and
publication are service-driven persisted operations.

**Q44. Why not model the entire workflow in LangGraph?**  
Long durable HTTP actions need transactions, leases, idempotency, cancellation and
human triggers; service-owned execution fits those requirements better.

**Q45. What does Issue Analyzer produce?**  
A structured summary, possible cause, severity, affected areas, recommendations
and confidence, stored as inference rather than verified root cause.

**Q46. What does Engineering Planner do?**  
It creates a versioned implementation approach, tasks, dependencies, risk,
testing and rollback guidance; validators reject invalid graphs/scope.

**Q47. What does Repository Understanding do?**  
It reads a bounded tree/candidate files at the pinned SHA and separates observed
repository evidence from AI findings.

**Q48. What does Coordinator do?**  
It calculates task readiness and order from persisted dependencies/status. It does
not delegate authorization to an LLM.

**Q49. What does Coding Agent receive?**  
One eligible task, trusted original content, pinned SHA, approved files,
dependency baselines and bounded context.

**Q50. Which components are deterministic?**  
Eligibility, lifecycle transitions, path/diff validation, impact manifest parsing,
report projection and similarity scoring include deterministic logic.

## F. Coding, tests, review and publication

**Q51. How is generated code verified?**  
Schemas and acceptance validation check meaningful content, scope, paths, trusted
originals, action consistency, syntax and task relevance.

**Q52. How is a unified diff generated?**  
The backend compares trusted original full content with proposed full content; it
does not trust a model-supplied patch as authoritative.

**Q53. Can a task change multiple files?**  
Yes, when every file is in the approved verified scope and the proposal validates.

**Q54. What happens with a basename like `MainActivity.kt`?**  
Exact path wins; one unique tree match can be proposed with evidence; multiple
matches require selection; no match produces a diagnostic. Scope change needs
renewed review/approval.

**Q55. What is an inspection task?**  
A non-code task that saves findings/clarification instead of fake code. Reviewed
findings can bind a mixed workflow approval but are not published as files.

**Q56. How do dependent tasks use earlier proposals?**  
Validated earlier contents form the later task baseline without modifying the
original GitHub repository.

**Q57. What does Impact Analysis verify?**  
Changed paths, repository-backed relationships and supported manifest dependency
changes; unknown/unsupported evidence is explicit.

**Q58. What does `not_run` mean?**  
No approved disposable environment executed tests. It is neither pass nor fail,
and documentation/publication must acknowledge it.

**Q59. What happens when Review Agent fails?**  
The failure is persisted, Documentation is blocked, history remains, and an
eligible explicit retry can update the latest state.

**Q60. How are duplicate PRs prevented?**  
Publication uses proposal/approval digests, idempotency, saved remote evidence and
reconciliation before another uncertain write.

## G. Concurrency, reliability and errors

**Q61. What is idempotency?**  
Repeating the same operation key does not create a second logical result; DevPilot
uses it for workflow attempts and publication safety.

**Q62. What is an execution lease?**  
A bounded ownership period for a worker attempt. Expiry permits controlled
recovery while preventing concurrent result writes.

**Q63. What happens if a worker crashes?**  
The persisted attempt remains; after lease expiry a new eligible attempt can
recover. Stale output cannot overwrite the newer attempt.

**Q64. How does cancellation work?**  
Cancellation is persisted and checked before compare-and-save. Cooperative work
stops where possible, and late results are rejected.

**Q65. What is a race condition?**  
Two operations interleave and produce an invalid outcome. Atomic claims, row
locks, unique constraints and idempotency reduce this risk.

**Q66. What happens when internet connectivity fails?**  
Protected interaction is blocked, session/local state remains, and `/auth/me` is
validated after reconnect. Mutations are not replayed.

**Q67. How is backend outage different from offline?**  
Browser/network evidence and backend reachability are classified separately so a
service outage does not incorrectly log out the user.

**Q68. What happens when Gemini fails?**  
The failure type is sanitized/persisted; transient errors may be retried under
bounded explicit rules, while permanent auth/billing/config errors require action.

**Q69. Why not automatically retry every request?**  
Retrying an uncertain mutation could create duplicate workflows, commits or PRs.
Only safe reads get automatic bounded retry.

**Q70. What is publication reconciliation?**  
After a timeout/ambiguous response, DevPilot inspects saved and remote evidence to
decide whether a commit/PR already happened before any further write.

## H. Reports, knowledge and UI states

**Q71. What is a workflow report?**  
A versioned evidence-linked projection of run, coding, impact, testing, review and
publication outcomes, including failure and pending states.

**Q72. Why version reports?**  
Evidence can progress. Versioning prevents silent reuse of stale artifacts and
preserves what was known at each generation.

**Q73. What is the Knowledge Base?**  
Account/repository-scoped reviewed solution records with issue context, approved
solution summary, lessons and provenance.

**Q74. How are similar issues matched?**  
Deterministic scoring combines normalized title, labels, keywords, source metadata
and freshness with stable bounded ordering.

**Q75. Does similar-solution preview call Gemini?**  
No. Preview/selection is deterministic and explicit; selected IDs enter analysis
only when the user starts it.

**Q76. Why is private knowledge disabled?**  
Retention/deletion policy is not approved, so private source evidence must not be
silently stored or reused.

**Q77. How was infinite Knowledge loading fixed?**  
The page gained independent abort/timeout/request identity and explicit loading,
data, empty, error and timeout terminal states.

**Q78. How are report success metrics kept truthful?**  
Lifecycle milestones distinguish coding, downstream validation and publication;
coding proposals alone are not overall success.

**Q79. What UI states are important?**  
Loading, empty, success, running, blocked, failed, cancelled, timeout, offline,
session-expired, permission-denied and uncertain outcomes.

**Q80. Why does visiting a stage not start an agent?**  
Navigation is read-only. Execution requires an explicit authorized action to avoid
surprise cost, duplicate work and unsafe mutation.

## I. Testing, performance and limitations

**Q81. What testing types are used?**  
Frontend contracts, backend unit/service/API, persisted PostgreSQL/Redis, AI mocks,
GitHub mocks, publication safety, build/lint/compile and migration checks.

**Q82. What is deterministic testing?**  
Inputs and mocked provider outputs are fixed, so validation/state behavior is
repeatable without live network variability or cost.

**Q83. What is the latest frontend result?**  
The UI regression hotfix recorded 201 passed, 0 failed, build in 10.62 seconds and
lint clean. It is separate from earlier overlapping runs.

**Q84. What is the recorded backend result?**  
Final D3 recorded 766 passed, 24 skipped and 19 deselected for the broad safe
suite. It did not include prohibited live calls/heavy runners.

**Q85. Why not add all test counts together?**  
Suites overlap; summing them would double-count tests and misrepresent coverage.

**Q86. What live testing is missing?**  
Final live Gemini, GitHub publication/private org behavior, authenticated
multi-viewport browser acceptance and production deployment.

**Q87. What runner work is deferred?**  
Java/Kotlin JVM immutable image acceptance and the complete mixed nine-language
workflow due to the 8 GB machine constraint.

**Q88. What performance evidence exists?**  
Build size, transformed modules, bounded searches/context/pagination and source
query review. No production latency/load benchmark is claimed.

**Q89. What is the biggest technical challenge?**  
Maintaining one truthful state across AI, database, UI, retries, cancellation and
remote writes while preserving approvals and exact evidence.

**Q90. Is DevPilot production-ready?**  
No unconditional claim is made. Deterministic/persisted scope is strong, but live,
browser, policy, readiness and deployment gates remain.

## J. Demonstration and reflection

**Q91. What should be demonstrated first?**  
Dashboard to establish saved real data, then repository, issue, analysis, plan,
workflow, diff, post-change evidence, publication controls, reports and knowledge.

**Q92. What if internet is unavailable during viva?**  
Use persisted fixtures, current screenshots, saved workflow stages, architecture
diagrams and test evidence; explicitly label live actions unavailable.

**Q93. Should you create a real PR in the viva?**  
Only with separately approved disposable repository/write authorization. The safe
default is to stop at publication review/confirmation.

**Q94. What actual workflow example can be discussed?**  
The documented negative-age Kotlin issue with `MainActivity.kt`, unit and
instrumented test proposals, while stating compilation/publication limitations.

**Q95. What did you learn from the project?**  
AI quality depends as much on evidence, state, security and validation as on
prompts. Human oversight must be designed into contracts, not added as a label.

**Q96. What would you improve first?**  
Complete authenticated browser/accessibility acceptance and dependency readiness,
then approved live provider/publication checks in disposable infrastructure.

**Q97. What would you never automate silently?**  
Permission escalation, plan approval, publication approval, remote writes,
private knowledge retention, or arbitrary generated execution.

**Q98. How does the project align with its vision?**  
It implements the engineering-first evidence/approval workflow; unverified live,
runner, policy and deployment objectives remain transparently separated.

**Q99. What is the strongest engineering property?**  
Traceability: issue, source SHA, plan digest, task scope, proposal, tests, review,
approval, publication and report can be related without trusting an LLM claim.

**Q100. Give your final conclusion.**  
DevPilot demonstrates that AI can assist the full engineering lifecycle safely
when proposals are bounded by repository evidence, deterministic validation,
durable state and explicit human authority.

## Terminology glossary

| Term | DevPilot-specific meaning |
|---|---|
| LLM | model producing structured analysis/plan/code/review proposals |
| AI agent | bounded component with a specific schema, context and validator |
| LangGraph | typed pre-coding preparation/state graph |
| State machine | allowed persisted workflow transitions |
| Human-in-the-loop | mandatory plan/publication decisions |
| OAuth | delegated GitHub authorization without sharing password |
| JWT | signed DevPilot API access token |
| AES-GCM | authenticated encryption for GitHub credentials |
| REST API | HTTP contracts between React and FastAPI |
| ORM | SQLAlchemy mapping between Python and PostgreSQL |
| Migration | Alembic versioned schema change |
| Foreign key | database relationship enforcing valid ownership/reference |
| Transaction | atomic database operation group |
| Idempotency | repeated request does not create a second logical result |
| SHA | immutable Git commit identifier for source snapshot |
| Git diff/patch | line representation of trusted original vs proposal |
| Containerization | disposable bounded test environment |
| Redis/cache | short-lived coordination and server-data reuse respectively |
| Retry | bounded repeated safe operation |
| Concurrency/race | simultaneous work and unsafe interleaving |
| Ownership control | account-scoped authorization rather than broad role claims |
| Prompt injection | untrusted text attempting to alter model behavior |
| Structured output | schema-validated model result |
| Provenance | origin links for evidence and decisions |
| Evidence digest | hash binding approval to exact evidence |
| Reconciliation | verify uncertain remote result before another write |
| Deterministic test | repeatable test with fixed provider/repository fixtures |


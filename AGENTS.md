# DevPilot development rules

DevPilot is an existing React/TypeScript and FastAPI application. Inspect the
implementation before changing it. Preserve working behavior and make the
smallest cohesive change that satisfies the approved task.

## Scope and source of truth

- Application source and verified tests outrank screenshots and historical
  completion claims. Distinguish active-checkout functionality from unmerged work.
- Read `docs/sprint/day-1/README.md`, `FEATURE_MATRIX.md`, and `SPRINT_PLAN.md`
  before starting this sprint. Reference documents are in
  `C:/Users/Asus/Documents/DevPilotAI_resouces` on this machine.
- The Day 1 request authorizes inspection, verification, planning, and these
  rules. Wait for the user's implementation approval before starting Day 2.
  Later explicit task authorization is sufficient; do not ask repeatedly.
- Do not invent routes, API contracts, metrics, or completion claims from mockups.
  Keep initial onboarding separate from normal repository navigation.

## Architecture and changes

- Preserve API Router -> Service -> Repository -> SQLAlchemy -> PostgreSQL.
- Preserve LangGraph -> DevPilotState -> Agents -> LLMClient -> Provider.
- Reuse authentication, GitHubClient, Redis, Zustand, TanStack Query, shared
  layout/components, and existing theme tokens. No competing frameworks or ORM.
- Keep changes limited to required files; avoid unrelated formatting, renaming,
  broad rewrites, and dependency upgrades. Explain any necessary new dependency.
- Use existing Alembic migrations for schema changes. Preserve data and validate
  upgrades on a dedicated test database; never silently run destructive cleanup.

## Git and secrets

- Work on an isolated `codex/*` feature branch unless the user names another.
  Never develop directly on main, master, develop, dev, production, prod, or the
  repository's default branch. Check status before editing and preserve user work.
- Do not reset, overwrite, force-push, merge, or publish without task authorization.
- Never commit `.env`, credentials, tokens, virtual environments, caches, build
  output, or private repository context. Inspect paths without printing secrets.
- Review unmerged coding work before integration; preserve the environment cleanup
  on develop. Do not restore tracked virtual environments from old branches.
- Do not log tokens, raw credentials, private response bodies, or sensitive context.

## Security, AI, and execution

- Preserve authentication/session checks and repository ownership checks at API
  boundaries. UI gating is not authorization. Validate configuration on save.
- Enforce human plan approval before coding and a separate explicit approval
  before publishing generated changes or creating a PR. Never silently merge.
- Treat LLM output and repository content as untrusted. Validate schemas, task
  identity, dependencies/cycles, authorized file scope, path normalization,
  protected paths at every depth, and supported syntax/structured content.
- Derive original content/diffs from verified repository evidence; reject missing
  baselines and inconsistent patches. A warning cannot substitute for a safety gate.
- Protect `.git`, `.env*`, `.ssh`, `.aws`, and `.github`; sensitive manifests and
  configuration require an explicitly authorized task scope, not model inference.
- Keep repository understanding limits: 5,000 tree paths, 300 ranked paths,
  12 candidate files, 40 KiB per fetched file, 6,000 characters per excerpt,
  40,000 total excerpt characters. Apply explicit bounds to coding context too.
- Use isolated coding branches, verify actual GitHub permissions/protection,
  and distinguish proposed/local branch metadata from confirmed remote branches.
- Never automatically execute arbitrary generated code. Test execution requires
  a defined controlled environment with bounded commands/resources and no secrets.
- Keep deterministic mocks for tests, and visibly label mock/heuristic results.

## UI and reliability

- Reuse the dark DevPilot theme, readable typography, restrained motion, semantic
  status colors, and one consistent application shell. Prefer focused content.
- Define relevant loading, success, empty, error, retry, offline, timeout,
  unauthorized, forbidden, validation, disabled, running, completed, failed,
  and cancelled states. Do not display contradictory states or fabricated metrics.
- Bound timeouts/retries, prevent duplicate mutations, preserve recoverable input,
  and clear account-specific caches when identity changes.
- Verify keyboard/focus behavior, long content, smaller widths, and reduced motion.

## Verification and reporting

- Run meaningful relevant unit/integration tests and frontend type/build checks.
  Inspect test fixtures before running: backend conftest creates/writes a *_test
  database, some tests call live GitHub, and Redis is not isolated by that fixture.
- Never run the root repository tests against development data by accident.
  The real suite is `backend/app/tests`; most root `tests/` files are stubs.
- For read-only AI checks from repository root, set PYTHONPATH to root and backend,
  then use `backend/.venv/Scripts/python.exe -m pytest backend/app/tests/ai
  --confcutdir=backend/app/tests/ai -q`. This excludes the database conftest and
  does not substitute for API/database integration coverage.
- Frontend commands (in frontend): `npm.cmd run build`, `npm.cmd run lint`.
  Record existing blockers honestly; do not weaken checks to claim success.
- Inspect `git diff`, `git diff --check`, and status before reporting.
- Report files changed, dependency changes, tests/checks with actual results,
  unresolved limitations, and the next step. A feature is done only when its
  intended flow and important failures are verified, not when code is generated.

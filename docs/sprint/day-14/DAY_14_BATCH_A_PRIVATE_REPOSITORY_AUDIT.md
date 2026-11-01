# Day 14 Batch A — Private Repository Security and Architecture Audit

Date: 29 October 2026 (Asia/Calcutta)  
Audit branch: `codex/day-14-private-repository-support`  
Baseline: `1485dde` (`Merge pull request #85 from Hitesh-1501/codex/day-13-testing-agent-finalization`)  
Scope: inspection, deterministic checks, and planning only. No product behavior was changed.

## Executive verdict

DevPilot already has much of the *shape* needed for private repositories: authenticated GitHub REST calls, persisted visibility, account-scoped list routes, owned issue routes, pinned source identities, bounded repository reads, isolated proposed-code workspaces, and separately approved publication. It is not ready to claim secure end-to-end private repository support.

The current GitHub connection is a classic OAuth App requesting only `read:user,user:email`. That grant supports identity, but does not authorize private repository code or issue access. The implementation neither records the scopes actually granted nor distinguishes missing repository scope, organization approval, revocation, and ordinary not-found errors in a complete user-facing flow.

Two data-model findings block a safe rollout:

1. `github_accounts.access_token` is stored as plaintext `Text` in PostgreSQL. Private-repository support materially raises the impact of database disclosure.
2. `repositories.github_id` is globally unique even though a repository row belongs to one `github_account_id`. Two DevPilot users who are both authorized for the same organization repository cannot each have a correctly owned local row. Sync uses a global lookup and can update the first user's row while leaving ownership unchanged.

Overall status: **PARTIAL — implementation is not authorized to proceed until Batch B's token-storage, scope, account-scoped identity, revocation, and UI contracts are reviewed.**

## Git safety evidence

| Check | Result |
|---|---|
| Starting baseline | Clean local `develop`; `develop` and `origin/develop` were both at `1485dde` before branch creation |
| Active branch | `codex/day-14-private-repository-support` |
| Working tree before audit | Clean |
| Branch operations | The named Day 14 branch was created from the verified baseline; no other branch was created or switched to |
| Prohibited operations | No commit, push, merge, reset, stash, clean, deployment, live GitHub call, live AI call, or database mutation |

## Sources inspected

- `AGENTS.md`, Day 1 audit/feature matrix/sprint plan, current requirements/status, quality and safety rules, UI behavior rules, and relevant Day 11–13 records.
- OAuth and sessions: `backend/app/api/v1/auth.py`, `backend/app/services/github_oauth_service.py`, OAuth state/handoff services, auth schemas and configuration.
- GitHub account and repository persistence: models, repositories, sync service, API routes, and Alembic history.
- GitHub abstraction: `github/utils/client.py`, error classes/handlers, repository/issue/tree/content/branch fetchers, and publisher.
- Analysis/workflow/testing: issue routes, source identity, repository reader/analyzer, engineering planning, workflow service/repository, coding validation, proposed-code workspace, and Testing Agent contracts.
- Publication: publication lifecycle/API/repository and `github/publication.py`.
- Frontend: authentication callback, repository access/search/cards/permissions/configuration, issues, workflow/source/diff, and publication panels.
- Existing deterministic, database, API, GitHub, workflow, and publication tests.

## OAuth and permission findings

### Actual integration type

DevPilot uses a **classic GitHub OAuth App web flow**. `/api/v1/auth/github` creates browser-bound state, redirects to `github.com/login/oauth/authorize`, exchanges the callback code at `github.com/login/oauth/access_token`, retrieves `/user` and `/user/emails`, persists the returned token, and hands DevPilot access/refresh tokens to the browser through a one-time Redis code.

### Current scopes and private access

`GITHUB_OAUTH_SCOPES` defaults to `read:user,user:email` and is passed directly in the authorization URL. These scopes provide identity/email access, not private repository access. Under the current classic OAuth model, GitHub's `repo` scope grants access to private repositories but is broad read/write access; `public_repo` remains public-only. DevPilot must not silently add `repo` to sign-in.

The least-surprise design is a separate, explicit repository-access authorization step, retaining identity-only sign-in for users who do not opt into private repositories. The application must record and verify the granted scopes because a user can grant less than requested or later edit authorization. GitHub exposes granted and accepted scopes in response headers, but DevPilot does not inspect or persist them.

GitHub recommends GitHub Apps for fine-grained repository selection, permissions, and short-lived tokens. Migrating integration type is out of scope for Day 14 unless the user explicitly approves that architecture change. If DevPilot remains a classic OAuth App, the UI must honestly disclose the broad `repo` grant and cannot claim fine-grained read-only private access.

Official behavior consulted during the audit:

- [Scopes for OAuth apps](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps)
- [List repositories for the authenticated user](https://docs.github.com/en/rest/repos/repos#list-repositories-for-the-authenticated-user)
- [OAuth app organization access restrictions](https://docs.github.com/en/organizations/managing-oauth-access-to-your-organizations-data/about-oauth-app-access-restrictions)

### Organization repositories

`GET /user/repos` can return owned, collaborator, and organization-member repositories when the token and organization policy permit it. Organization owners can restrict or revoke OAuth App access, and users may need organization approval. The current UI has no organization-approval-specific state and the backend does not classify this condition separately from general permission/not-found responses.

### Expiration, revocation, and reconnect

- GitHub token expiry/refresh metadata is not stored and there is no GitHub token refresh flow.
- A revoked/invalid token becomes a `GitHubAuthenticationError` on the next live request.
- Missing repository access may appear as 403 or deliberately indistinguishable 404 behavior from GitHub. DevPilot needs safe diagnostic categories without disclosing a repository the current account cannot access.
- Reconnect exists at a generic level, but there is no explicit scope-upgrade or organization-authorization recovery path.
- Access can be lost during a workflow. Historical persisted evidence remains readable, while a new source read or publication call fails. This is broadly fail-closed, but current-stage messages do not consistently say whether reconnection, organization approval, or renewed plan/source verification is required.

### Token protection and exposure

- The GitHub token is stored directly in `github_accounts.access_token` as plaintext `Text` and used to construct backend-only clients.
- The token is not included in repository/user response schemas or intentionally passed to frontend code.
- `GitHubClient` places it only in the Authorization header and its shared exception handler avoids returning raw provider bodies.
- OAuth services return sanitized messages, but the project lacks a formally tested log-redaction invariant across all exception paths.
- There is no token rotation, encryption-key version, last-verified scope, revocation timestamp, or reconnect status model.

Batch B must introduce an application-managed encrypted-at-rest token contract (with externally supplied key material and rotation/version metadata) before broad private access is enabled. Hashing alone is not possible because the backend must reuse the token.

## Private repository discovery audit

### Existing support

- Repository sync is an explicit authenticated POST and uses the connected user's token.
- `RepositoryFetcher.list_user_repositories` calls `/user/repos`, honors GitHub pagination, and the API caps one sync at 20 pages of 100.
- Visibility is persisted as `private` or `public` and exposed to frontend cards/filters.
- The local list is scoped by `github_account_id`, supports literal case-insensitive name/owner/full-name search, visibility/language filters, stable ordering, and pagination.
- Branch, permission, configuration, issue, analysis, and plan routes check that the selected repository row belongs to the current user's connected account.

### Gaps

1. The OAuth grant normally cannot return private repositories.
2. The request relies on GitHub defaults rather than explicitly stating `visibility=all` and `affiliation=owner,collaborator,organization_member`. Current defaults are compatible, but the intended contract is not encoded or tested.
3. A 2,000-repository cap is enforced without returning a `partial` flag or continuation instruction.
4. Sync upserts rows but never removes or marks rows unavailable after access is revoked or a repository disappears. A stale private name/owner/description can remain in local UI.
5. Stale-row cleanup cannot simply run after any failed/partial sync; it requires a successfully completed, non-truncated observation and a safe unavailable/tombstone policy so historical runs remain readable.
6. The global `repositories.github_id` uniqueness and global `get_by_github_id` lookup break shared organization-repository ownership across DevPilot accounts. The second account cannot acquire its own local row and may update metadata on the first account's row.
7. `get_by_full_name` is also global. It is not used for the main account list, but is unsafe as an ownership lookup for future private flows.
8. `read_issues` is inferred from repository `pull` permission rather than checking repository issue capability and the actual endpoint.
9. Rate-limit metadata is collected in the client but API/UI responses do not consistently expose a safe retry time.

The local account filter prevents ordinary list leakage, but the identity model and stale data behavior must be repaired before private support is accepted.

## End-to-end private analysis trace

| Stage | Current operation and identity | Required access | Audit result |
|---|---|---|---|
| Repository selection | Persisted rows from explicit `/user/repos` sync, scoped to current `GitHubAccount` | Repository metadata | Structurally present; blocked by OAuth scope and shared-repo identity defect |
| Issue sync | `/repos/{owner}/{repo}/issues` using current account client after owned-row check | Issues read | Account check present; no live private proof; stale local issues remain after revocation |
| Issue comments | Live GitHub issue-comments read using current account | Issues read | Fail-closed on GitHub error; private error recovery not specific |
| AI issue analysis | Synced issue plus live comments, source identity, bounded repository context | Issues + contents read | Pinned identity and ownership present; private content follows same provider path as public content |
| Engineering plan | Reads pinned tree and saves source branch/revision | Contents read | Missing/unreadable pinned source fails closed |
| Repository Understanding | Tree/file reads through current account client at pinned ref | Contents read | Bounded and path-validated; no separate private consent/disclosure |
| Coding Agent | Rechecks workflow/account ownership and pinned branch/SHA; fetches trusted originals | Contents read | Strong binding present; access loss fails execution rather than using invented baselines |
| Testing Agent | Reconstructs validated proposed-code workspace from trusted originals + proposals | Contents read for verification; no GitHub write | Isolated runner contract preserved; Day 13 heavy acceptance remains deferred |
| Review/Documentation | Consume saved proposal/impact/testing evidence | No new GitHub read unless workflow requires it | Historical private evidence persists; authorization lifecycle/retention policy is not explicit |
| Publication | Current account, run repository, pinned base, validated proposal, separate human approval | Contents write + PR creation | Safeguards are strong, but revocation/error categorization and recheck before PR-only retry need refinement |

## AI and private-data boundary

Private visibility does not currently change AI behavior. Issue text, comments, selected repository metadata, and bounded source excerpts can be included in prompts to the configured provider once the user invokes analysis/workflow actions. The same protected-path rules and size limits apply:

- maximum 5,000 tree paths, 300 ranked paths, 12 candidate files;
- maximum 40 KiB fetched per file, 6,000 excerpt characters per file, 40,000 total excerpt characters;
- protected paths such as `.git`, `.env*`, `.ssh`, `.aws`, and `.github` are rejected or require explicit authorization under existing safety rules.

Positive controls include explicit plan approval before coding, exact task/file authorization, trusted originals, pinned revisions, and no arbitrary generated host execution. Gaps are:

- no private-repository disclosure immediately before provider submission;
- no persisted record of repository visibility/provider/data categories at the time of the AI request;
- no user-facing explanation of provider retention/privacy limitations;
- no tested invariant that prompt/source excerpts are absent from logs and public failure text;
- no invalidation policy for queued/pending work when repository access is revoked;
- historical summaries, paths, diffs, and activity remain in DevPilot after GitHub access loss, with no documented retention/deletion contract.

The smallest safe extension is to preserve the existing pipeline while adding access/scope evidence, explicit private-context disclosure, log/error redaction tests, and fail-closed live access verification at source-reading boundaries. It does not require a new privacy framework.

## Workflow, testing, and historical evidence

- Plans and workflow runs bind repository, issue, plan, selected source branch, and exact 40-character source revision.
- Workflow start rechecks the approved source branch SHA. Coding rechecks ownership and the pinned source before reading trusted originals.
- The task graph, authorized paths, proposal validation, isolated Testing Agent workspace, and post-change evidence do not distinguish public/private—and should not weaken for private repositories.
- Workflow lists are joined through `Repository.github_account_id`, preventing ordinary cross-account run listing.
- Historical runs remain readable even if GitHub access is later removed. That is useful audit evidence, but the UI must label it as saved evidence and must not imply present GitHub access.
- Day 13 remains **DEVELOPMENT COMPLETE — FINAL ACCEPTANCE DEFERRED**. Java/Kotlin real Docker runner verification, authenticated Testing Agent browser acceptance, and other Day 13 matrix items were not rerun.

## Publication audit

Existing safeguards that must be preserved:

- exact saved proposal/draft/review/testing binding;
- separate human review and explicit final publication approval;
- approval digest binds repository, source branch/SHA, proposal, documentation, testing, review, target branch, and commit message;
- approval expiry and invalidation on changed inputs;
- current GitHub metadata/write-permission and base-SHA check before commit materialization;
- protected/default branch restrictions and exact branch/commit/content read-back;
- idempotent existing-PR lookup and ambiguous-result reconciliation;
- partial remote evidence is preserved when a commit exists but PR creation fails.

Risks/gaps:

- Read access is correctly not treated as write access, but classic `repo` is broad; DevPilot must still verify repository-level `push|maintain|admin` immediately before each write phase.
- `publish_commit` performs readiness verification. A retry that resumes from `changes_committed` goes directly to PR creation; GitHub will enforce access, but DevPilot does not first produce a precise permission/revocation diagnosis for that phase.
- Publication service stores a generic `GITHUB_PUBLICATION_FAILED` for GitHub errors, losing useful distinctions such as revoked token, org authorization, permission denied, rate limit, and timeout.
- The API must continue proving that the supplied account owns the run's repository before calling the service; dedicated cross-account private publication tests are required.
- No live private publication was attempted.

## Frontend state audit

Working foundations:

- repository cards/list show visibility and include a private lock treatment;
- explicit sync is duplicate-guarded and mount is read-only;
- loading, empty, retry, filters, configuration validation, pinned source, workflow history, and publication approval states exist;
- shared error classification distinguishes offline, timeout, session expiry, forbidden, and provider billing errors.

Missing private-specific states:

- identity-only connection versus private-repository authorization;
- granted scopes and optional scope upgrade disclosure;
- organization approval/SSO authorization required;
- repository access removed or token revoked;
- stale historical repository versus currently accessible repository;
- sync truncated/partial and rate-limit reset;
- reconnect succeeded but private scope still missing;
- private data will be sent to the configured AI provider;
- publication read access present but write access absent.

Batch A made no UI changes.

## Verification performed

| Command/check | Result |
|---|---|
| Branch/status/log/branch inventory | PASS; expected branch and baseline, clean before documentation |
| `python -m pytest backend/app/tests/utils/test_github_oauth.py --confcutdir=backend/app/tests/utils -q` | PASS: 2 tests in 0.25 s; authorization URL/state behavior only |
| Focused Node tests for error classification, onboarding, explicit sync, pinned workflow/publication remount | PASS: 14 tests, 0 failed, 3.24 s |
| `python -m compileall -q` over inspected auth/GitHub/issues/services/repositories/GitHub modules | PASS |
| Combined non-live async GitHub fetcher/publication tests | BLOCKED: the system Python run did not complete within 30 s; the incomplete checked-in backend venv cannot execute pytest (`pytest.__main__` missing). The command was stopped and not repeatedly retried. |
| API/database private-repository suites | NOT RUN: they require a positively isolated PostgreSQL/Redis fixture; Batch A did not mutate any database |
| Live OAuth/private repository/org authorization | NOT RUN: no separately approved credentials or live call |
| Live private AI workflow | NOT RUN: paid/provider calls prohibited |
| Live branch/PR publication | NOT RUN: remote writes prohibited |
| Browser private-account acceptance | NOT RUN: requires a separately approved private test repository/account |

Mocked tests and source inspection are not evidence that a real private repository is accessible.

## Batch A conclusion and required approvals

No blocker prevents documenting the implementation plan. Before Batch B implementation, the user should approve these security decisions:

1. Remain on classic OAuth with an explicit optional broad `repo` authorization, or separately authorize a GitHub App migration for fine-grained repository selection/permissions.
2. Approve an encrypted-at-rest token migration and runtime key-management contract.
3. Approve an account-scoped repository identity migration that preserves all current rows and historical run foreign keys.
4. Define whether revoked private access should retain historical DevPilot artifacts, and the product's deletion/retention policy.

Until those decisions and Batch B tests pass, private repository support remains **not accepted**.

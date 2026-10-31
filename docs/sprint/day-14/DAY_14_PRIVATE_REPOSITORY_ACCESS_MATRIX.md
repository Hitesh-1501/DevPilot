# Day 14 Private Repository Access Matrix

Status terms:

- **Supported structurally**: code path exists and is account-bound, but real private access is not proven.
- **Blocked**: a known prerequisite prevents the operation.
- **Not verified**: deterministic/source evidence exists, but no approved live private acceptance was run.
- **Denied safely**: current ownership checks reject the cross-account request before GitHub use.

| Operation/state | Current support | Required GitHub permission/condition | Verified implementation evidence | Missing work | Acceptance status |
|---|---|---|---|---|---|
| Public repository read | Authenticated `/user/repos`; metadata/tree/content/issues clients exist | Public metadata; public code/issue access, plus any endpoint-specific permission | Authenticated fetchers, account-scoped local list, bounded source reader, deterministic tests/source inspection | Full browser/API regression remains separate | Supported; not re-accepted in Batch A |
| Authorized private repository read | Visibility model/UI exists and `/user/repos` can return authorized private repos | Classic OAuth `repo` plus user's actual repo access and any org approval; alternatively fine-grained GitHub App permissions if architecture changes | Same authenticated client is used for discovery and reads | Current OAuth default is only `read:user,user:email`; no granted-scope record or private live proof | **Blocked by OAuth grant and token security** |
| Authorized organization private repository read | Fetch endpoint includes org-member repos under GitHub defaults | `repo`, org OAuth App approval/policy, membership/collaborator access | `/user/repos` pagination and owner/full-name metadata | No org-approval/SSO state; shared repo identity model fails for multiple DevPilot accounts | **Blocked** |
| Authorized private issue access | Owned row check, issue sync/detail/comments/analyze routes | `repo`, repo issue availability, org authorization | `_get_owned_repository`, current-account client, local issue repository | Permission is inferred from `pull`; revoked/stale local issues and private live flow unverified | Supported structurally; not verified |
| Authorized private source access | Tree/content/ref fetch at saved source revision | `repo` contents read, current repo access | source identity service, bounded repository reader, pinned plan/run SHA, trusted originals | No private disclosure/scope evidence; revoked-access recovery incomplete | Supported structurally; not verified |
| AI analysis using private issue/source | Existing issue analysis and repository context pipeline | Same read access plus explicit user action and configured provider | Bounded excerpts, protected paths, provider abstraction, saved provenance | No visibility/provider disclosure, privacy record, or log-redaction acceptance | **Not accepted** |
| Engineering plan | Saved analysis/source identity; repository tree validation | Private source read | Plan requires verified branch/revision and remains approval-gated | Live private proof and access-loss behavior tests missing | Supported structurally; not verified |
| Workflow execution | Approved plan; run/account/repo/task/source binding | Private source read at pinned SHA throughout necessary reads | plan approval, source recheck, owned run list, coding trusted-original fetch | Queued access-loss invalidation and private errors missing | Supported structurally; not verified |
| Testing Agent verified workspace | Reconstructs workspace from pinned originals and validated proposals | Private source read; no GitHub write | workspace digest/source checks and isolated runner contract | Day 13 heavy/live browser acceptance deferred; private source case missing | Not verified |
| Review/Documentation on saved evidence | Consumes persisted workflow evidence | No new GitHub access unless source is reread | Persisted post-change results | Retention/deletion after private access revocation undefined | Supported structurally; policy pending |
| Approved branch write | Separate publication preparation/approval and permission check | Classic OAuth `repo` and repo-level `push`, `maintain`, or `admin`; unprotected target | `verify_readiness`, base SHA, protected branch checks, exact read-back | Scope not granted; private write not live-tested; classify org/revocation errors | **Blocked/not verified** |
| Approved PR creation | Only after exact proposal commit and final approval | `repo`, permission to create PR from target branch, org authorization | explicit approval digest, idempotent existing-PR lookup, ambiguous-response reconciliation | Fresh permission diagnosis before PR-only retry and live private proof missing | **Blocked/not verified** |
| Missing OAuth repository scope | GitHub calls fail or private repos are absent | Explicit optional authorization must be granted | Generic auth/permission errors exist | Detect granted scopes; explain broad classic `repo`; no silent upgrade; preserve identity-only login | Not handled adequately |
| Organization approval missing | Likely 403/404/omission | Organization owner approval/policy | Generic GitHub error handling | Specific safe diagnostic/reconnect guidance without confirming hidden repos | Not handled adequately |
| Revoked token | Next live request receives auth failure | Reconnect | `GitHubAuthenticationError` and frontend session/error foundations | Persist account connection status; revoke caches; distinguish GitHub reconnect from DevPilot session expiry | Partial |
| Removed collaborator/repository access | GitHub read/write fails; local row remains | Access must be restored or repository becomes unavailable | Live calls fail closed | Successful full-sync tombstone/removal policy; historical label; invalidate actionable operations | Partial/unsafe stale metadata |
| Rate limit | Client identifies remaining=0 on 403 | Wait for reset; no unsafe mutation retry | `GitHubRateLimitError`, stored header metadata | Safe reset time in API/UI; partial sync marker; no duplicate mutation retry | Partial |
| GitHub timeout/unavailability | Bounded 10-second client timeout | Retry safe reads; user-controlled retry for writes | `GitHubConnectionError` | Consistent repository-specific UI and sync checkpoint semantics | Partial |
| Cross-account repository read | Route ownership checks compare row's account with current account | Must be same connected account | repository/issue/config routes and workflow list are account-scoped | Global repository identity breaks two authorized users sharing one repo | Direct foreign-row request denied; shared-repo support broken |
| Cross-account publication | Must be rejected before GitHub client/write | Same account must own run/repository | API/service ownership patterns and run repository binding | Dedicated negative private publication API test required | Structurally denied; not fully verified |

## Minimum permission conclusion

With the current **classic OAuth App**, there is no narrow read-only private-code scope: `repo` is broad and includes read/write private repository access. Repository-level GitHub permissions still limit what the user can actually do, and DevPilot must separately check those permissions at every operation boundary. `read:user,user:email` should remain sufficient for identity-only sign-in.

If fine-grained repository selection and least-privilege read/write separation are mandatory, that requires a separately approved GitHub App architecture decision; it is not a silent Batch B implementation detail.

## Batch B implementation update — 2026-10-29

- Identity-only login remains the default. A separate explicit private authorization action requests classic `repo`, discloses its breadth, verifies returned scopes and binds state to the initiating user/browser/GitHub identity. **IMPLEMENTED — VERIFICATION PENDING**.
- New credentials use external-key AES-GCM storage; legacy conversion/rotation/rollback are explicit and dry-run first. **IMPLEMENTED — VERIFICATION PENDING** because persisted migration was not run.
- Repository identity and sync upserts are account-scoped. The Alembic revision replaces global uniqueness with `(github_account_id, github_id)` without changing primary keys. **IMPLEMENTED — VERIFICATION PENDING** pending disposable PostgreSQL acceptance.
- Discovery explicitly covers owned/collaborator/organization-member accessible repositories and reports complete/partial continuation. Only complete authoritative sync marks missing rows unavailable. **IMPLEMENTED — VERIFICATION PENDING**.
- Unavailable rows remain readable history but are disabled for new configuration, issue, workflow, coding, post-change and publication mutations. **IMPLEMENTED — VERIFICATION PENDING**.
- Confirmed organization approval remains **DEFERRED/UNKNOWN** when GitHub supplies only omission/404; the product must not reveal or claim hidden repository existence.
- Private provider disclosure and complete issue/source leakage evidence remain **DEFERRED to Batch C**. Detailed publication error/recheck behavior remains **DEFERRED to Batch D**.

## Batch B.1 verification update — 2026-10-30

- Disposable PostgreSQL proved repository identity is scoped by
  `(github_account_id, github_id)`: account A and B can independently persist the
  same GitHub ID, while duplicates inside one account fail.
- Persisted API tests prove foreign repository reads are denied and account A's
  metadata is not returned for account B. Issue/workflow/publication safety
  regressions pass without constructing a client for an unowned row.
- Identity/private OAuth tests prove private authorization is explicit and the
  callback distinguishes requested from actually granted scopes. These are
  deterministic mocks, not proof of live organization authorization.
- Complete/partial sync and historical-unavailable UI contracts pass existing
  deterministic tests. Live revoked-token, organization-policy and ambiguous
  404 evidence remains pending and must not be inferred from repository absence.

Current matrix verdict for Batch B: **PARTIAL ACCEPTANCE**. Database ownership
and encryption gates pass; live private access and authenticated browser recovery
states remain not run/blocked.

## Batch C implementation update — 2026-10-30

Private issue/source mutations now share an account-first ownership boundary and
require saved private scope/current availability before GitHub client use. AI
analysis additionally requires explicit provider/data-category authorization;
planning and workflow start verify that binding through the source analysis.
Historical owned evidence stays readable after revocation. Source compilation,
frontend build/lint and diff checks pass; disposable database/API, captured-log
sentinel and authenticated browser/live-private acceptance remain pending.

## Batch C.1 verification update — 2026-10-30

- Private disclosure/provenance, persisted authorization ownership, duplicate
  acceptance and foreign-ID rejection pass against disposable PostgreSQL.
- Private issue/source/workflow gates pass deterministic service/API regressions;
  missing scope and unavailable current access fail closed while owned historical
  evidence remains readable.
- Pinned source identity, approved-plan binding, coding/testing workspace and
  post-change regressions pass with deterministic providers.
- Synthetic private sentinels do not appear in captured logs, API payloads,
  foreign-account responses or saved workflow diagnostics.
- Live GitHub organization/private-repository acceptance and authenticated
  browser/account-switch checks remain not run. Mock evidence must not be treated
  as live permission proof.

Current Batch C.1 verdict: **PASS for deterministic and persisted security
acceptance; LIVE/Browser verification pending.**

## Batch D private publication update — 2026-10-31

| Publication operation/state | Implemented control | Evidence | Status |
|---|---|---|---|
| Prepare private publication | Owned run/repository/account plus current `repo` scope and availability; live write readiness/base SHA check | Isolated API tests with mocked GitHub | PASS (deterministic) |
| Commit approved private proposal | Exact approval/proposal/source/destination binding and fresh account/scope/write verification | Existing approval/idempotency suite plus private revocation test | PASS (deterministic) |
| Resume PR after known commit | Recheck current write permission, base SHA, head branch protection and exact commit SHA; do not repeat commit | Private `changes_committed` retry tests | PASS (deterministic) |
| Foreign run for shared private GitHub ID | Ownership denial before client construction | Two-account persisted API test | DENIED SAFELY |
| Revoked access after approval/commit | Block new mutation; preserve historical/partial evidence | Persisted API tests | PASS (deterministic) |
| Live organization/private write | Requires designated fixture and separate remote-write authorization | Not run in Batch D | PENDING |

Private publication is therefore supported for deterministic and isolated
persisted acceptance. It is not advertised as live-verified until Batch E runs
the separately authorized private fixture and browser checks.

## Batch E final matrix update — 2026-10-31

The complete isolated suite and B/C migration cycle pass. An authenticated
fixture browser displays the private repository, repository search, private issue
detail and explicit external-provider disclosure without triggering AI or remote
mutations. These results validate the persisted application contract, not live
GitHub authorization.

No exact disposable private account/repository or live-read approval was
provided, so live OAuth scope, organization policy, branch/tree/source, issue
comments, revocation and reconnect remain **BLOCKED / NOT RUN**. Real private
publication remains **NOT RUN** and requires a second operation-specific write
authorization. Final matrix status: **PARTIAL ACCEPTANCE**.

# Day 14 Batch E Final Acceptance Audit

Date: 2026-10-31  
Branch: `codex/day-14-private-repository-support`  
Verdict: **PARTIAL ACCEPTANCE**

## Scope and safety

Batch E was run without live Gemini calls, GitHub writes, generated-code
execution, development/production database access, commits, pushes, merges or
deployment. PostgreSQL databases were dedicated `*_test` databases and Redis
DBs 14/15 were isolated for this pass. The designated live private GitHub
account/repository and explicit live read approval were not supplied, so live
acceptance was blocked rather than substituted.

## Automated evidence

| Check | Result | Evidence |
|---|---:|---|
| Complete backend suite | PASS | 711 passed, 43 skipped, 16 warnings in 55.11 s |
| Frontend Node suite | PASS | 177 passed, 0 failed |
| Frontend production build | PASS | 2,084 modules; existing chunk-size advisory only |
| ESLint | PASS | No lint failures |
| Python compilation | PASS | `compileall` for `backend/app` and `ai` |
| Alembic heads | PASS | One head: `f3a4b5c6d7e8` |
| Diff whitespace check | PASS | `git diff --check` clean |

The 43 backend skips are explicit environment/authorization skips: 24 compiled
language Docker opt-in tests, five Python/Docker runner tests, five web runner
tests, eight live GitHub fetch/client tests and one live GitHub account-client
integration test. They are not counted as passed.

The first complete run produced 706 passes, 43 skips and five failures. All five
were stale test-contract expectations rather than product regressions:

- three OAuth callback tests omitted the now-required `purpose=identity` return
  parameter;
- one plan-regeneration test did not request `regenerate=True`;
- one malformed-plan test unintentionally reused the prior saved failed plan
  instead of requesting a new generation.

Only those test invocations/expectations were corrected. Their focused rerun
passed 16/16 and the final complete suite passed 711/711 executed tests.

## Migration acceptance

Migration acceptance used `devpilot_day14_e_test` only.

1. Upgraded to pre-Day-14 revision `d1e2f3a4b5c6` and inserted deterministic
   legacy analysis/plan-related fixtures.
2. Upgraded through `e2f3a4b5c6d7` and `f3a4b5c6d7e8`.
3. Verified source identity columns, the private-AI authorization table, foreign
   keys/indexes, nullable legacy compatibility and preservation of legacy data.
4. Verified two accounts can independently bind the same GitHub repository ID.
5. Downgraded C to B and confirmed authorization-table removal without legacy
   data loss.
6. Verified B downgrade refuses an unsafe duplicate GitHub identity.
7. Removed only the synthetic duplicate fixture, completed the controlled B
   downgrade, re-upgraded to head and confirmed the ORM-facing schema and single
   Alembic head.

Result: PASS for isolated migration upgrade/downgrade/re-upgrade and rollback
safety. No user or development database was touched.

## Fixture-backed browser evidence

An authenticated in-chat browser used `devpilot_day14_e_browser_test`, synthetic
metadata and the normal one-time OAuth handoff. It verified:

- dashboard totals and a persisted private repository/issue;
- private repository visibility label, search result, branch and language;
- private issue listing and detail navigation;
- explicit private-provider disclosure before any AI submission, including the
  configured provider and bounded data categories;
- no AI request or GitHub mutation occurred from navigation.

The synthetic account intentionally had no decryptable live GitHub credential,
so the issue-comments request returned the sanitized
`GITHUB_TOKEN_ENCRYPTION_UNAVAILABLE` recovery state. Comment retrieval is not
claimed as successful fixture or live evidence.

One malformed synthetic issue-label value caused a fixture-only response
validation error. The disposable row was corrected from a GitHub-style label
object to the persisted schema's string list; no application code was changed.
The issue listing then rendered successfully.

The available in-chat browser reported a 785 x 712 CSS-pixel viewport and did
not expose deterministic viewport resizing, so exact 1440/1024/768/390
screenshots, account switching, revocation,
publication-ready workflow interaction and full keyboard/focus traversal remain
pending. These are not claimed from unit tests or source inspection.

## Security and publication conclusions

Deterministic and persisted tests pass for OAuth purpose/scope handling,
encrypted credentials, two-account isolation, private AI authorization and
provenance, pinned source/approval/workflow binding, revocation gates,
publication permission rechecks, PR-only retry safety, idempotency, ambiguous
outcome reconciliation and public-repository compatibility. Live publication
was **NOT RUN** because no second, repository-specific write authorization was
provided.

## Remaining risks

- Live private OAuth consent, organization policy, repository/branch/source and
  rate-limit/reconnect behavior remain BLOCKED pending an explicitly named
  disposable account/repository and read-only authorization.
- Exact responsive browser and publication recovery interaction remain pending;
  the 785 px fixture view showed no page-level horizontal overflow.
- Day 13 Java/Kotlin Docker and authenticated Testing Agent acceptance remain
  deferred and were not reclassified by Day 14.
- Private-artifact retention/deletion remains a product-policy decision; the
  proposal is recorded in the live verification report and is not implemented.

## Final decision

**PARTIAL ACCEPTANCE** — implementation and security regressions pass, including
isolated persistence and migration evidence, and a fixture-backed authenticated
browser confirms core private UI boundaries. Required live private read and the
complete responsive/browser matrix remain pending.

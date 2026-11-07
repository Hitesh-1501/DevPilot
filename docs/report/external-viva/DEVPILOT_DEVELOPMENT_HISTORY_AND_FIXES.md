# DevPilot Development History and Major Fixes

## Evidence note

This history reconstructs recorded phases without treating every dated plan as a
completed feature. Current source takes priority. Dates refer to recorded sprint
documents; they are not inferred from filenames alone.

## Phase 1 - Foundation (Weeks 1-5)

The project established React/TypeScript/Vite, FastAPI, SQLAlchemy/PostgreSQL,
Redis, GitHub OAuth, repository and issue synchronization, structured AI clients,
and the initial LangGraph preparation flow. Early audits found that documentation
overstated active functionality and that coding work lived separately. The key
decision was to preserve the existing layered architecture and integrate vertical
slices only after authorization, evidence, and test boundaries were repaired.

Challenges included OAuth state replay, plain/incomplete credential handling,
stale account caches, configuration validation, repository path truthfulness, and
the difference between an AI-suggested path and repository evidence.

## Phase 2 - Workflow and coding (Day 10 / Section 6)

Work added and repeatedly refined plan binding, saved workflow history,
repository understanding, task breakdown, coordination, Coding Agent execution,
unified patches, stage timelines, Activity History, downstream stages, responsive
states, and exact task navigation.

Important decisions:

- A regenerated plan is a new version; a workflow binds the exact approved plan.
- A basename is verified only by exact path or one unique repository match;
  ambiguous scope requires explicit review and renewed approval.
- Diffs are derived from trusted originals and proposed full contents, so both
  removals and additions are real.
- Later tasks may use validated earlier proposals as an in-memory/persisted
  baseline without changing GitHub.
- Selected stage is not the same as current execution stage.

## Phase 3 - Post-change and publication (Day 10 / Section 7)

Impact, Testing, Review, Documentation and Publication were integrated with
truthful evidence. Testing preserves `not_run` when no disposable runner is
configured. Review provider failures remain historical while the latest attempt
drives current state. Documentation is blocked by a failed prerequisite and
resumes after a successful retry. Publication stays separately human-approved and
does not execute merely by opening the page.

## Phase 4 - Reports, profile, settings and application UI (Sections 8-9 / Day 11)

Dashboard, reports/detail, notifications, settings, profile analytics, sidebar,
header, landing, onboarding, responsive layouts, keyboard behavior, motion and
empty/error states were implemented/refined. Profile commit activity was corrected
to derive commit counts from supported GitHub evidence rather than inventing a
`CommitEvent`. Global error classification separated offline, timeout, 401, 403,
402 billing, validation, and provider failures.

## Phase 5 - Safety and controlled testing (Days 12-13)

Source-branch/SHA binding, durable UI behavior, accessibility semantics, and
workflow mutation safety were audited. Testing Agent runtime profiles were
expanded through approved disposable Docker contracts. Seven-language historical
evidence passed; Java/Kotlin JVM immutable images and the complete nine-language
mixed workflow were deferred because the 8 GB development laptop was not suitable
for further heavy provisioning. The project was marked development complete for
that scope, not fully accepted.

## Phase 6 - Private repositories (Day 14)

Private repository support added encrypted credential handling, explicit OAuth
scope/authorization, AI data disclosure, authorization provenance, access
revocation behavior, account isolation, and publication permission rechecks.
Read access never became write permission. Historical results remain readable to
their owner after revocation, but new source/provider/publication actions fail
closed.

## Phase 7 - Lifecycle, reports and knowledge (Days 15-18)

Coding completion was separated from downstream and publication completion.
Durable attempts added leases, idempotency, cancellation and late-result guards.
Plan decisions and publication events became immutable/auditable. Reporting
became a versioned evidence projection. Public reviewed terminal outcomes could be
ingested into account/repository-scoped solution knowledge. Similar issue matching
uses deterministic normalized title/label/keyword/source/freshness scoring; up to
three records can be selected explicitly without an AI call. Private knowledge
remains blocked pending retention/deletion policy approval.

## Phase 8 - Final stabilization

Final batches audited repository search, Knowledge Base loading, reports,
network/auth reliability, cleanup, full workflow, persistence/GitHub recovery,
security/performance, UI acceptance, README/demo readiness, and regressions.
Current architecture and release limitations were consolidated.

## Major fixes and decisions

### Repository search and dropdowns

**Problem:** inconsistent focus borders/native light dropdowns, stale requests and
weak keyboard behavior. **Root cause:** duplicated local controls and native theme
behavior. **Correction:** shared bounded suggestions after two characters,
case-insensitive owner/name matching, debounce/cancellation, account-scoped data,
Arrow/Enter/Escape, dark controls and subtle focus tokens. **Why:** faster and
accessible navigation without leaking another account's repositories. Automated
contracts pass; final authenticated visual matrix remains pending.

### Knowledge Base infinite loading

**Problem:** `/knowledge` could display skeletons forever for empty, failed or
delayed requests. **Root cause:** request lifecycle and shared timeout/abort state
did not reliably reach a terminal page state, allowing stale responses. **Fix:**
independent AbortController/timeout, request identity, and explicit loading, data,
empty, error, timeout and retry states. **Evidence:** frontend contracts/build/lint
passed; live multi-viewport acceptance was blocked.

### Report lifecycle correctness

**Problem:** coding proposals could be interpreted as overall workflow success.
**Fix:** distinct coding/downstream/publication milestones and terminal outcomes;
report projections use saved lifecycle evidence and versioned artifacts. This
prevents fabricated success rate and duration.

### Offline and session recovery

**Problem:** `navigator.onLine` could remain true or a backend outage could be
confused with internet loss. **Fix:** combine browser signals with bounded backend
reachability, block protected interaction only when appropriate, retain local
state, and revalidate `/auth/me` on recovery. Mutations are not automatically
replayed. Source/automated tests pass; genuine laptop-disconnect acceptance was a
separate browser gate.

### Nullable GitHub metadata synchronization

`RepositorySyncService` already passed GitHub's nullable `description`, `language`
and parsed `updated_at` values into `RepositoryRepository.update`. The repository
method, however, used `None` for both "argument omitted" and "clear this nullable
column," so its `is not None` checks retained stale values after GitHub removed
metadata. A private `_UNSET` sentinel now distinguishes omission from an explicit
GitHub `null`; `description`, `language`, and `github_updated_at` can therefore be
cleared while omitted arguments preserve their saved values. No migration was
needed because those columns were already nullable. The recorded persisted
regression verifies that a later sync clears metadata on the same row.

### Coding permission boundary

Local proposal generation originally depended on GitHub write permission/remote
branch collision. The correction requires current read access for trusted source,
records only local branch intent, and defers write permission/protection/collision
checks to publication. Coding performs zero GitHub writes.

### Mixed code and inspection publication

Inspection tasks once prevented mixed workflows from publishing. The snapshot now
requires every task to have a valid completed/reviewed outcome, publishes only
validated code files, binds inspection finding digests into approval, requires at
least one code proposal, and rejects stale/foreign/unreviewed findings.

### Durable attempts and lifecycle

Long transactions/row locks are unsuitable around providers. Attempts are claimed
and committed before external work; bounded leases, idempotency, cancellation,
compare-and-save and stale-result checks protect multi-worker recovery.

### Production configuration

Final security review found unsafe production settings and reliance on a test-only
credential. Configuration now fails closed for required secrets, encryption key
ring, origins and debug rules. Nine focused tests passed in the recorded D3 audit.

### Route-level lazy loading

All pages were initially eagerly imported. Lazy routes and shared in-shell loading
reduced the recorded initial JavaScript chunk to 353.80 kB while preserving route
behavior. This is a measured build artifact, not a production latency benchmark.

### Dashboard cold load and repeated connection screen

Duplicate/global route CSS caused a corrupted cold dashboard layout. Leaf routes
also mounted their own protected shell, re-running `/auth/me` and showing a global
connection screen on every navigation. CSS ownership was isolated and one nested
protected shell now owns validation. Hotfix evidence: 15 focused and 201 full
frontend tests, build in 10.62 seconds, lint clean.

### Knowledge action styling

Knowledge Base empty/error actions reused `section05-button`, whose rules belonged
to the lazy AI Analysis/Engineering Plan stylesheet. A direct `/knowledge` load
therefore had no owning button styles, producing weak alignment and inconsistent
hit areas. The page now uses Knowledge-owned `knowledge-action` and
`knowledge-action--primary` rules in `features/knowledge/styles/knowledge.css`,
including hover, focus, disabled, responsive, and reduced-motion states. The
links/buttons and their Refresh, Retry, Reports, Dashboard, and Analyze actions
retain their original semantics.

### Cleanup and documentation consolidation

Files were inventoried before deletion/rename; uncertain files were retained.
Historical audits, migrations and tests were preserved. Canonical architecture,
developer and release documentation replaced internal batch links in the main
README. Cleanup avoided broad formatting or architecture changes.

## Testing history highlights

- Day 15 final guarded backend: 745 passed, 24 skipped, 19 deselected.
- Final D3 safe backend/API/AI: 766 passed, 24 skipped, 19 deselected.
- Days 16-18 full deterministic backend: 755 passed, 24 skipped, 19 deselected.
- Final D3 frontend: 198 passed; build/lint/compile/Alembic checks passed.
- Latest UI hotfix frontend: 201 passed; build and lint passed.

These are separate overlapping runs and must not be summed as a unique test total.

## Remaining limitations

Live Gemini, live GitHub publication, authenticated multi-viewport browser and
assistive-technology checks, Java/Kotlin JVM runner completion, private knowledge
policy, Python advisory scanning, dependency readiness, and production deployment
remain not run, blocked or deferred. None is converted into a product success by
source inspection or mock tests.


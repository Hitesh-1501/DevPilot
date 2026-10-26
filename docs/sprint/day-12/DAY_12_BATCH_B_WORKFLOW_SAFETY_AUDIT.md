# Day 12 Batch B — Workflow Safety Audit

## Result

The three Batch B corrections are implemented on the required existing branch. Deterministic frontend and focused backend checks pass. The overall result is **IMPLEMENTED — VERIFICATION PENDING** because the approved backend virtual environment cannot run pytest, Python asyncio loop creation is blocked in the managed Windows environment, no isolated PostgreSQL test database was authorized/configured, and an authenticated local application was not available to the in-chat browser.

No live GitHub request, Gemini request, publication, commit, push, merge, deployment, or development-database migration was performed.

## Branch and baseline

| Item | Value |
| --- | --- |
| Branch | `codex/day-12-functional-audit` |
| Baseline | `43869c7db6cd1b342ad2d81979679e8aa8d30ce1` |
| Baseline subject | `Merge pull request #70 from Hitesh-1501/codex/day-11-batch-a` |
| Branch changes | No branch was created or switched; existing Batch A documents and working changes were preserved |

## Sources inspected

- Project rules in `AGENTS.md`; Day 1 README, feature matrix, and sprint plan.
- Architecture, API, AI, safety, theme, visual, and UI-state documentation.
- Day 11 final audits and Day 12 Batch A functional audit, interaction inventory, and defect backlog.
- Project configuration, issue analysis, engineering plan, workflow, coding, branch, publication, onboarding repository-access, React Query, publication-panel, model/schema/repository, Alembic, and test implementations.

## D12-A-001 — configured source-branch binding

### Root cause

`ProjectConfiguration.configured_branch` was validated and stored, but new issue analysis did not capture a source branch/SHA. Plans therefore had no immutable source identity, workflow start resolved the mutable GitHub default branch, coding branch preparation compared against that default, and publication rebuilt its base from `run.repository.default_branch`. The approval digest could bind the proposal while still binding the wrong branch.

### Resolution policy

For every **new** analysis:

1. Load the owned repository's persisted project configuration.
2. If a non-blank configured branch exists, it is authoritative.
3. If no configured branch exists (including a legacy blank configuration), use the repository default as the documented fallback.
4. Resolve the exact 40-character Git commit SHA from GitHub before AI analysis.
5. If a specifically configured branch is missing or inaccessible, fail closed with `SOURCE_BRANCH_UNAVAILABLE`; never substitute the default.

Analysis and plan rows now persist `source_branch` and `source_revision`. Plan generation reads repository paths at that pinned revision. Workflow start requires the approved plan's exact branch/SHA, revalidates the branch has not moved, then stores both in run context. Repository Understanding and Coding Agent source reads use the pinned SHA. Isolated coding-branch preparation verifies the saved branch and SHA even when the branch differs from GitHub's default.

Publication obtains branch/SHA only from the saved run snapshot. The proposal and approval bindings include the saved source branch and revision, readiness verifies that exact branch ref, and the persisted publication row uses the same base. Later changes to repository default/configuration cannot rewrite a historical run's base.

### New and historical behavior

- New analyses/plans/runs contain explicit branch and SHA evidence.
- An already saved plan is returned without an unnecessary GitHub tree request.
- Regeneration from an analysis stays bound to that analysis's immutable source identity.
- A plan without trustworthy source identity cannot start a new workflow.
- A legacy run without both explicit branch and valid SHA cannot prepare/publish; `PUBLICATION_SOURCE_IDENTITY_MISSING` is returned instead of guessing from current settings.
- Existing explicit run snapshots remain unchanged.

### Persistence change

Migration `d1e2f3a4b5c6_pin_analysis_plan_source_identity.py` adds nullable `source_branch` and `source_revision` columns to `issue_analyses` and `engineering_plans`. Nullable columns deliberately preserve legacy rows; application gates make ambiguity fail closed. Downgrade drops only those four columns. Alembic reports `d1e2f3a4b5c6` as the single head. Upgrade/downgrade was not executed against development data or an unapproved database.

## D12-A-003 — publication state isolation by run

### Root cause

`PublicationPanel` owned typed `PUBLISH`, acknowledgement, commit message, review, documentation, dialog, and mutation state. React could reuse that instance after selecting another workflow run. The documentation-only synchronization effect was not an exhaustive run transition reset.

### Correction

Documentation and publication panels are keyed by `run.id` plus mode. Selecting another run unmounts the old panel and creates a new instance from that run's lifecycle, which clears the typed confirmation, acknowledgement, dialog, mutation state, and all local inputs while preserving same-run view behavior. `usePublicationActions(runId)` already captures the exact run ID and writes only to `workflowKeys.publication(runId)`, so a late Run A response cannot update Run B's query entry. The existing confirmation dialog cleanup restores focus only when the prior focused element is still connected; unmount closes the old dialog without triggering publication.

The approval digest, typed confirmation, not-run acknowledgement, explicit danger dialog, reconciliation, and separate GitHub-write safeguards are unchanged.

## D12-A-002 — Repository Access read versus sync

### Root cause

The page mount called `getAllRepositories()`, whose implementation first executed the synchronization POST and then loaded stored repositories. A route visit was therefore a hidden mutation and React Strict Mode could replay it.

### Correction

- Initial mount now calls only the existing stored-repository GET.
- `getAllRepositories()` is retained as a read-only compatibility alias; it no longer synchronizes.
- A clearly labelled **Sync GitHub** action performs the POST, then reloads the stored GET list.
- Both a synchronous ref guard and disabled UI prevent rapid duplicate submissions before React can rerender.
- Sync success and safe classified errors are announced accurately.
- A sync failure retains the existing repository list and offers an explicit retry.
- The current selection is preserved when its repository remains in the refreshed list and cleared only when it no longer exists.
- Initial GET failure has a separate read retry; an empty stored account offers explicit synchronization rather than a hidden write.

Search/filter state remains local and unchanged. No animation effect calls a network operation.

## Files modified

### Backend and shared GitHub integration

- `backend/app/api/v1/issues.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/models/issue_analysis.py`
- `backend/app/models/engineering_plan.py`
- `backend/app/repositories/issue_analysis_repository.py`
- `backend/app/repositories/engineering_plan_repository.py`
- `backend/app/schemas/issue_analysis.py`
- `backend/app/schemas/engineering_plan.py`
- `backend/app/schemas/workflow.py`
- `backend/app/services/source_identity_service.py`
- `backend/app/services/issue_analysis_service.py`
- `backend/app/services/engineering_plan_service.py`
- `backend/app/services/workflow_service.py`
- `backend/app/services/publication_service.py`
- `backend/alembic/versions/d1e2f3a4b5c6_pin_analysis_plan_source_identity.py`
- `github/branches/fetcher.py`
- `github/publication.py`

### Frontend

- `frontend/src/features/issues/api/analysisApi.ts`
- `frontend/src/features/issues/api/engineeringPlanApi.ts`
- `frontend/src/features/issues/pages/AIAnalysisPage.tsx`
- `frontend/src/features/issues/pages/EngineeringPlanPage.tsx`
- `frontend/src/features/onboarding/api/githubApi.ts`
- `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`
- `frontend/src/features/onboarding/styles/repository-access.css`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/WorkflowStart.tsx`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`

### Tests and documentation

- `backend/app/tests/ai/workflow/test_source_identity_binding.py`
- `backend/app/tests/ai/workflow/test_git_branch_isolation.py`
- `frontend/src/features/workflow/day12BatchB.test.mjs`
- `docs/sprint/day-12/DAY_12_DEFECT_BACKLOG.md`
- `docs/sprint/day-12/DAY_12_BATCH_B_WORKFLOW_SAFETY_AUDIT.md`

## Tests added

- Configured `develop` is authoritative when GitHub default is `main`.
- Missing configuration and legacy blank configuration use the permitted default fallback.
- A missing configured branch fails without default substitution.
- Ambiguous legacy publication identity fails closed.
- Publication uses the saved run identity rather than current repository default.
- Publication readiness verifies the saved non-default base branch.
- Isolated branch preparation accepts and verifies a configured non-default source branch.
- Publication panels are remounted for the exact selected run and remain run-scoped.
- Repository Access mount is read-only; synchronization is explicit and duplicate guarded.
- Analysis, plan, and workflow frontend contracts expose the pinned identity.

## Verification results

| Check | Result |
| --- | --- |
| Focused backend deterministic units | **PASS — 8 passed** |
| Complete frontend Node suite | **PASS — 161 passed, 0 failed/skipped** |
| Frontend production build | **PASS** — 2,081 modules; existing bundle-size warning remains |
| Frontend ESLint | **PASS** |
| Python compileall (`backend/app`, `github`, migrations) | **PASS** |
| Alembic heads | **PASS** — one head: `d1e2f3a4b5c6` |
| `git diff --check` | **PASS** |
| Full backend async/API suite | **BLOCKED** — see below |
| Isolated PostgreSQL migration/API integration | **NOT RUN** — no approved isolated test database; development data was not touched |
| Authenticated browser interactions/screenshots | **NOT RUN** — local authenticated app was unavailable to the in-chat browser; no laptop-control fallback was used |

### Backend test-environment diagnosis

The checked-in `backend/.venv` can compile the application but has no pytest module. The machine's existing Python 3.13 environment has pytest and ran the focused synchronous deterministic units. Loading the async plugin causes this managed Windows environment to block while Python creates asyncio's internal socket pair, before the first async test body executes; the same behavior reproduces on an unchanged existing async branch test. A wider synchronous-only collection later encountered the same environment boundary and was stopped. Tests added for this batch therefore use immediate in-memory awaitables to exercise the asynchronous service code without sockets, network, AI, GitHub writes, or a database. This does not substitute for API/database integration.

## Remaining risks and next verification

1. Apply upgrade and downgrade on a dedicated disposable PostgreSQL test database, then run owned-repository analysis → plan approval → workflow start API integration with distinct `main` and `develop` fixtures.
2. Restore the approved backend test environment and run existing async workflow, plan, publication, ownership, stale-SHA, and authorization suites.
3. In an authenticated local browser, verify Repository Access performs GET only on entry, one click creates one POST, and saved rows remain after a failed sync.
4. In the browser, dirty all Run A publication fields/open the dialog, switch to Run B, and verify reset/focus/network ownership; then switch back to A.
5. No live GitHub publication is needed for those checks; deterministic API fixtures should remain the default.

## Defect closure status

| Defect | Status | Reason |
| --- | --- | --- |
| D12-A-001 | **IMPLEMENTED — VERIFICATION PENDING** | Focused branch/publication units and frontend checks pass; DB/API integration and browser evidence are pending. |
| D12-A-003 | **IMPLEMENTED — VERIFICATION PENDING** | Run-key/query ownership contract passes; real Run A → Run B browser interaction is pending. |
| D12-A-002 | **IMPLEMENTED — VERIFICATION PENDING** | Read/sync source contract and full frontend suite pass; authenticated network-panel verification is pending. |

Batch C was not started.

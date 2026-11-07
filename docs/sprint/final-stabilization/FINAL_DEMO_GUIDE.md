# DevPilot Final Demonstration Guide

## Purpose and safety boundary

This guide prepares a college final-year demonstration using implemented DevPilot
behavior. It does not authorize paid Gemini requests, private repository access,
generated-code execution, or GitHub writes.

Recommended mode: **fixture-backed demonstration** using an isolated PostgreSQL
`*_test` database, isolated Redis database, deterministic provider responses, and
saved workflow evidence. Clearly tell the audience which results are fixtures.

Optional live reads require an explicitly designated disposable GitHub account
and repository. Stop before publication unless a separate instruction authorizes
the exact remote writes.

## Before the presentation

1. Confirm branch and working tree:

   ```powershell
   git branch --show-current
   git status --short
   ```

2. Prepare `.env`, `backend/.env`, and `frontend/.env` from their examples.
3. Verify OAuth callbacks, encrypted-token key configuration, database URL, Redis
   URL, CORS origin, and frontend API URL without displaying secrets.
4. Start infrastructure:

   ```powershell
   docker compose up -d postgres redis
   docker compose ps
   ```

5. Apply migrations and start services:

   ```powershell
   backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade head
   backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend
   ```

   In another terminal:

   ```powershell
   Set-Location frontend
   npm.cmd run dev
   ```

6. Confirm the frontend loads, the API liveness route responds, and the intended
   fixture account can sign in. Check PostgreSQL and Redis separately; the health
   endpoint is liveness-only.
7. Prepare saved fixture states for success, failed, cancelled, blocked, not-run,
   approval-pending, and published/mock-publication outcomes.
8. Close or mask terminals containing environment values. Do not show private
   repository content, tokens, email addresses, or raw provider responses.

## Suggested 12–15 minute walkthrough

### 1. Product framing — 1 minute

- Explain the problem: AI coding alone does not cover repository understanding,
  planning, risk, testing evidence, review, and engineering history.
- State the principle: plan before code and keep humans responsible for approval.
- Show the architecture diagram in the root README.

### 2. Authentication and repository context — 2 minutes

- Sign in with the approved fixture or disposable GitHub account.
- Show authorized repository discovery and two-character repository search.
- Select the configured source branch and explain that analysis is pinned to an
  exact source revision.
- If using fixtures, say explicitly: “This repository/account response is
  deterministic demonstration data; no live GitHub write occurs.”

### 3. Issue analysis and engineering plan — 2 minutes

- Open a synchronized issue.
- Show structured analysis, uncertainty, affected-area candidates, and saved
  provenance.
- Open the versioned engineering plan and task graph.
- Demonstrate that coding is unavailable until the exact plan is approved.
- Use a pre-saved analysis/plan unless a paid live Gemini call has been separately
  authorized.

### 4. Workflow preparation and coding evidence — 3 minutes

- Open the approved workflow and identify repository understanding, task
  breakdown, coordinator, and task dependency states.
- Show verified repository paths versus AI suggestions.
- Inspect a saved coding proposal with trusted original content and a unified
  patch. Point out additions, removals, line numbers, task identity, and source
  binding.
- Explain that this is a local proposal; coding does not create a remote branch.
- Show a non-code inspection result if a mixed workflow fixture exists.

### 5. Post-change evidence — 2 minutes

- Show impact evidence derived from saved changed files and supported manifests.
- Show testing as either actual controlled-runner evidence or truthful `Not run`.
- Show review findings and documentation/PR preview.
- Do not describe recommended tests as executed tests.

### 6. Human publication boundary — 2 minutes

- Open the publication workspace using mocked/saved evidence.
- Explain the separate review decision, approval digest, current GitHub permission
  revalidation, and exact `PUBLISH` confirmation.
- Demonstrate the confirmation UI but cancel before any remote write.
- Show a saved mocked publication or reconciliation record if useful, clearly
  labelled as fixture-backed.

### 7. Reports, Knowledge Base, and recovery — 2 minutes

- Open the evidence-linked report and show pending/failed/not-run truthfulness.
- Show public-repository solution knowledge, provenance, similar-issue scoring,
  and explicit reuse selection.
- State that private knowledge ingestion/reuse is disabled pending policy.
- Briefly demonstrate an offline, timeout, or provider-failure fixture and the
  safe recovery action. Emphasize that mutations are not replayed automatically.

## Live versus fixture-backed claims

| Demonstration item | Fixture-backed status | Live status |
|---|---|---|
| UI navigation and persisted workflow rendering | Suitable for demo | Browser viewport acceptance still pending |
| GitHub OAuth/repository reads | Mocked/persisted evidence accepted | Live disposable-account acceptance pending |
| Gemini analysis/planning/review | Deterministic mocks accepted | Paid live call not run |
| Testing Agent | Saved controlled/not-run evidence accepted | Heavy Java/Kotlin and remaining runner checks deferred |
| Publication | Mocked GitHub path and safeguards accepted | No live branch, commit, or PR acceptance |
| Public Knowledge Base | Persisted deterministic acceptance passed | Browser acceptance pending |
| Private Knowledge Base | Disabled | Policy approval required |

## Failure recovery talking points

- Provider failures are saved; a successful retry updates current state without
  erasing history.
- Cancelled or expired execution attempts cannot overwrite newer results.
- Network recovery revalidates the DevPilot session before restoring protected
  interaction.
- An uncertain publication outcome enters reconciliation; DevPilot does not
  blindly replay the write.
- Missing runner infrastructure stays `Not run`, not successful.

## Screenshot capture checklist

Capture only from a reachable authenticated environment with sanitized fixture
data. Record route, fixture, viewport, and date.

- 1440 px: dashboard, repository list, analysis, approved plan, workflow, diff,
  publication, report detail, Knowledge Base.
- 1024 px: shell/sidebar, workflow columns, reports, publication.
- 768 px: navigation drawer, repository selection, workflow rail, report table.
- 390 px: login, repository suggestions, issue cards, Knowledge Base states,
  publication confirmation, offline screen.
- State captures: loading, empty, timeout, failed, blocked, cancelled, not-run,
  approval-pending, and mocked publication success.

Do not reuse historical screenshots as current release evidence.

## End-of-demo statement

Describe DevPilot as **development-complete for its deterministic/persisted
scope, with final live and browser acceptance still partial**. Do not call it
production-ready.


# Day 15 Final Security and Test Ledger

Date: 2026-11-05  
Branch: `codex/day-15-workflow-final-audit`

## Safety controls retained

| Control | Final state | Evidence |
|---|---|---|
| Owner/account checks before data/client use | retained | API ownership/private-public regressions |
| Pinned source branch and revision | retained | source identity and publication tests |
| Approved plan/task/file scope | retained | workflow coding and tamper tests |
| Local proposal makes no GitHub write | retained | read-only coding/zero POST assertions |
| Generated output treated as untrusted | retained | schema, path, patch and acceptance tests |
| Controlled test execution only | retained | Docker runners remain explicit opt-in |
| Separate publication approval | retained | review, digest, expiry and `PUBLISH` tests |
| Remote ambiguity reconciled, not replayed | retained | commit/PR uncertainty tests |
| Knowledge cannot authorize scope | retained | trust label and bounded retrieval tests |
| Private knowledge ingestion | disabled | policy-required 409 regression |

## Test ledger

| Command/scope | Pass | Fail | Skip/deselect | Notes |
|---|---:|---:|---:|---|
| `node --test` focused workflow state | 35 | 0 | 0 | corrected lifecycle fixtures |
| complete frontend `*.test.mjs` | 179 | 0 | 0 | source/behavior suite |
| bounded AI, real Docker files ignored | 375 | 0 | 0 | outside managed socket sandbox |
| full backend, `not live_github and not docker_runner` | 745 | 0 | 24 skip / 19 deselect | isolated PostgreSQL/Redis |
| focused Day 15 integration | 97 | 0 | 0 | workflow through reporting/impact |
| report/knowledge final checks | 2 | 0 | 0 | includes empty states |
| Batch D migration test | 1 | 0 | 0 | downgrade/re-upgrade |
| frontend build | 1 | 0 | 0 | Vite size warning |
| ESLint | 1 | 0 | 0 | clean |
| Python compileall | 1 | 0 | 0 | clean |
| Alembic heads | 1 | 0 | 0 | `c6d7e8f9a0b1` only |
| authenticated browser viewports | 0 | 0 | 4 NOT RUN | services/session unavailable |
| live GitHub/AI | 0 | 0 | NOT RUN | prohibited |

The full backend total includes the focused behavior except the final two additional
empty-state assertions, which were rerun separately after they were added.

## Sanitized warnings

- Seven Python 3.13/Pydantic v1 deprecation warnings in relevant pytest runs.
- Existing un-awaited AsyncMock warnings in older GitHub issue/repository fetcher
  tests during the full suite; the suite still passed. Follow-up is optional but
  should not be confused with live network activity.
- Vite reports a JavaScript chunk above 500 KiB. Build succeeds; code splitting is
  a performance follow-up, not a publication-security defect.
- `git diff --check` is clean and reports only a future CRLF normalization warning.

## Prohibited/not executed

- No Gemini or other paid provider request.
- No live GitHub read/write, branch, commit, PR or publication.
- No generated code executed on the host.
- No heavy Day 13 runner image download/build/test.
- No development or production database used.
- No commit, push, merge or deployment.

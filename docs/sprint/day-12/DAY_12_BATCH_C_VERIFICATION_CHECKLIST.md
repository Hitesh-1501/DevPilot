# Day 12 Batch C — Remaining Verification Checklist

Use these steps only in a normal local environment with the existing `codex/day-12-functional-audit` checkout. Do not use development data for migration or integration tests, and do not enable live AI or GitHub publication.

## 1. Prerequisites

- Confirm `git branch --show-current` is `codex/day-12-functional-audit`.
- Start the frontend/backend with deterministic or authorized saved data.
- For backend integration, configure a dedicated PostgreSQL database whose name ends in `_test` and an isolated Redis test database.
- Never point `DATABASE_URL` or `TEST_DATABASE_URL` at `devpilot_db` for these steps.

## 2. Reports URL/history

1. Open `/reports?status=completed&q=mobile&sort=issue&direction=asc&page=2` with enough deterministic rows for multiple pages.
2. Confirm the controls, request parameters, visible rows, sort indicator, and page agree with the URL.
3. Apply Filter A, then Filter B. Use browser Back and Forward; verify URL, controls, and rows restore together with one request per transition.
4. Change search and sort; confirm page resets to 1. Change only page; confirm all other parameters remain.
5. Open a Report from page 2 and select Back to Reports; verify the exact filtered page returns.
6. Clear filters, then use Back; verify the prior filter is restored.
7. Reload the filtered URL.
8. Try invalid status, UUID, dates, sort, direction, page, and a 121-character query. Confirm defaults are used and no invalid API request is sent.
9. Repeat at 1440, 1024, 768, and 390 px; check touch controls and horizontal overflow.

## 3. Onboarding leave versus sign-out

1. Sign in and enter each onboarding step with visible saved progress.
2. Trigger browser Back. Cancel by click and Escape; verify the route/state stays and focus returns to the initiating element.
3. Confirm Leave setup; verify the Dashboard opens, the user remains authenticated, and returning to onboarding restores the saved repository/configuration state.
4. On Configuration and Repository Access, repeat with the footer Back action.
5. On Permissions and Project Configuration, verify their internal Back buttons still move to the preceding setup step.
6. Use the account's explicit Sign out action. Verify exactly one logout request at most, credentials/profile/query/onboarding state clear, and the landing/login routing matches the existing sign-out contract.
7. Repeat with an expired session; verify the existing session-expired login message and no navigation loop.

## 4. Repository search integration

In a dedicated `_test` database, create two GitHub accounts with overlapping repository names and these fixtures for the first account: `Acme/mobile`, `Acme/mobile-api`, `Other/percent%repo`, and `Other/under_repo`.

Verify the stored-repositories endpoint using:

- `mobile`, `Acme`, `Acme/mobile`, and mixed capitalization;
- `%` and `_` as literal searches;
- a missing term;
- page sizes that split same-prefix repositories across pages.

Confirm only the authenticated account's repositories are returned and ordering stays stable. Run:

```powershell
Set-Location 'D:\web projects\DevPilot'
$env:DATABASE_URL = 'postgresql+psycopg://TEST_USER:TEST_PASSWORD@localhost:5433/devpilot_day12_c_test'
$env:TEST_DATABASE_URL = $env:DATABASE_URL
$env:TEST_REDIS_URL = 'redis://localhost:6379/15'
$env:PYTHONPATH = 'D:\web projects\DevPilot;D:\web projects\DevPilot\backend'
& 'backend\.venv-section-06-1\Scripts\python.exe' -m pytest `
  'backend\app\tests\repositories\test_repository_repository.py' `
  'backend\app\tests\api\test_github_repositories.py' -q
```

Use a newly created isolated environment with `backend/requirements.txt` if the checked-in environment is unavailable.

## 5. Batch B carryover

- Run the disposable migration upgrade/downgrade/re-upgrade procedure in `DAY_12_BATCH_B_FINAL_VERIFICATION.md`.
- Exercise Publication Run A → B with every local field dirty and the dialog open; verify reset, focus, late-response isolation, and no navigation publication.
- Observe Repository Access network traffic: mount GET only, one explicit Sync POST, rapid double-click still one POST, failure retains saved rows.

Record browser/network screenshots and exact test output. Do not mark a defect resolved until its corresponding acceptance evidence passes.

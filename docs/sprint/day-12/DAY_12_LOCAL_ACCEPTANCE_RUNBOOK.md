# Day 12 — Local Batches B + C Acceptance Runbook

This runbook completes checks that the managed executor could not perform. Running these steps does not itself authorize live AI generation, GitHub publication, or use of development data.

## 1. Safety prerequisites

1. Use the existing `codex/day-12-functional-audit` checkout.
2. Install PostgreSQL and Redis locally, or use organization-approved isolated equivalents.
3. Create a new PostgreSQL database whose name ends in `_test`. Never use `devpilot_db`.
4. Use Redis database 15 (or another database distinct from the application Redis database).
5. Keep `RUN_LIVE_GITHUB_TESTS` unset. Use deterministic GitHub fixtures and no real provider key.
6. Do not use a real publication endpoint. Keep all publication calls intercepted/mocked.

Confirm the checkout:

```powershell
Set-Location 'D:\web projects\DevPilot'
git branch --show-current
git status --short
```

Stop unless the branch is `codex/day-12-functional-audit`.

## 2. Isolated Python environment

Create the environment outside the repository so no virtual-environment files enter Git:

```powershell
$day12Env = Join-Path $env:TEMP 'devpilot-day12-bc-env'
py -3.13 -m venv $day12Env
& "$day12Env\Scripts\python.exe" -m pip install --upgrade pip
& "$day12Env\Scripts\python.exe" -m pip install -r 'backend\requirements.txt'
& "$day12Env\Scripts\python.exe" -c "import pytest, pytest_asyncio, sqlalchemy, psycopg; print(pytest.__version__)"
```

If minimal `asyncio.WindowsSelectorEventLoopPolicy().new_event_loop()` hangs in the normal terminal, stop and repair the local Python installation before running async tests.

## 3. Disposable PostgreSQL and Redis

Create a dedicated database using an administrative local PostgreSQL account:

```powershell
$day12Db = 'devpilot_day12_bc_test'
psql -h localhost -p 5433 -U postgres -d postgres -c "CREATE ROLE devpilot_day12_test_user LOGIN PASSWORD 'REPLACE_WITH_LOCAL_TEST_PASSWORD';"
psql -h localhost -p 5433 -U postgres -d postgres -c "CREATE DATABASE $day12Db OWNER devpilot_day12_test_user;"

$env:TEST_DATABASE_URL = 'postgresql+psycopg://devpilot_day12_test_user:REPLACE_WITH_LOCAL_TEST_PASSWORD@localhost:5433/devpilot_day12_bc_test'
$env:DATABASE_URL = $env:TEST_DATABASE_URL
$env:TEST_REDIS_URL = 'redis://localhost:6379/15'
$env:PYTHONPATH = 'D:\web projects\DevPilot;D:\web projects\DevPilot\backend'
$env:RUN_LIVE_GITHUB_TESTS = '0'

if ($env:TEST_DATABASE_URL -notmatch '/[^/?]*_test(?:\?|$)') {
  throw 'Refusing to continue: TEST_DATABASE_URL must name a database ending in _test.'
}
if ($env:TEST_DATABASE_URL -match '/devpilot_db(?:\?|$)') {
  throw 'Refusing to continue: development database selected.'
}
```

Start Redis locally and confirm database 15 is separate from the configured application database. The backend conftest independently enforces both database guards.

## 4. Migration upgrade/downgrade/re-upgrade

Use the isolated database only:

```powershell
& "$day12Env\Scripts\python.exe" -m alembic -c 'backend\alembic.ini' upgrade c0d1e2f3a4b5
```

Seed at least one legacy `issue_analyses` row and its required user/account/repository/issue parents, plus one legacy `engineering_plans` row referencing that analysis. Record both row IDs and values. Then run:

```powershell
@'
INSERT INTO users (id,email,username)
VALUES ('11111111-1111-4111-8111-111111111111','day12-fixture@example.invalid','day12_fixture');
INSERT INTO github_accounts (id,user_id,github_id,github_username,access_token)
VALUES ('22222222-2222-4222-8222-222222222222','11111111-1111-4111-8111-111111111111',12001200,'day12-fixture','fixture-token');
INSERT INTO repositories (id,github_account_id,github_id,name,full_name,owner,visibility,default_branch,html_url)
VALUES ('33333333-3333-4333-8333-333333333333','22222222-2222-4222-8222-222222222222',12001201,'mobile','Acme/mobile','Acme','private','main','https://example.invalid/Acme/mobile');
INSERT INTO issues (id,repository_id,github_id,number,title,state,html_url,labels,comments_count)
VALUES ('44444444-4444-4444-8444-444444444444','33333333-3333-4333-8333-333333333333',12001202,1,'Legacy migration fixture','open','https://example.invalid/Acme/mobile/issues/1','[]'::jsonb,0);
INSERT INTO issue_analyses (id,issue_id,status,model_used,affected_areas,recommendations)
VALUES ('55555555-5555-4555-8555-555555555555','44444444-4444-4444-8444-444444444444','completed','fixture','[]'::jsonb,'[]'::jsonb);
INSERT INTO engineering_plans (id,issue_id,analysis_id,status,approval_status,model_used,tasks,testing_strategy)
VALUES ('66666666-6666-4666-8666-666666666666','44444444-4444-4444-8444-444444444444','55555555-5555-4555-8555-555555555555','completed','approved','fixture','[]'::jsonb,'[]'::jsonb);
'@ | psql -h localhost -p 5433 -U devpilot_day12_test_user -d devpilot_day12_bc_test -v ON_ERROR_STOP=1
```

These fixed IDs are test-only evidence. Confirm both exist before the migration:

```powershell
psql -h localhost -p 5433 -U devpilot_day12_test_user -d devpilot_day12_bc_test -c `
  "SELECT id,status,model_used FROM issue_analyses WHERE id='55555555-5555-4555-8555-555555555555'; SELECT id,status,approval_status,model_used FROM engineering_plans WHERE id='66666666-6666-4666-8666-666666666666';"
```

Then run:

```powershell
& "$day12Env\Scripts\python.exe" -m alembic -c 'backend\alembic.ini' upgrade d1e2f3a4b5c6

psql -h localhost -p 5433 -U devpilot_day12_test_user -d devpilot_day12_bc_test -c `
  "SELECT table_name,column_name,is_nullable FROM information_schema.columns WHERE table_name IN ('issue_analyses','engineering_plans') AND column_name IN ('source_branch','source_revision') ORDER BY table_name,column_name;"

# Confirm the recorded legacy IDs still exist and their original values match.

& "$day12Env\Scripts\python.exe" -m alembic -c 'backend\alembic.ini' downgrade c0d1e2f3a4b5

psql -h localhost -p 5433 -U devpilot_day12_test_user -d devpilot_day12_bc_test -c `
  "SELECT COUNT(*) FROM information_schema.columns WHERE table_name IN ('issue_analyses','engineering_plans') AND column_name IN ('source_branch','source_revision');"

# Expected column count after downgrade: 0. Confirm legacy IDs still exist.

& "$day12Env\Scripts\python.exe" -m alembic -c 'backend\alembic.ini' upgrade head
& "$day12Env\Scripts\python.exe" -m alembic -c 'backend\alembic.ini' heads
```

Expected final head: exactly `d1e2f3a4b5c6`. Re-run the information-schema query and confirm four nullable columns. Compare ORM metadata using SQLAlchemy inspection or the relevant API test startup; do not use `create_all` as proof that the migration itself worked.

## 5. Backend integration tests

The test conftest refuses database names without `_test`, creates missing test databases, upgrades through Alembic, isolates Redis, disables the real AI key, and skips live GitHub tests unless explicitly enabled.

```powershell
& "$day12Env\Scripts\python.exe" -m pytest -c 'backend\pytest.ini' `
  'backend\app\tests\repositories\test_repository_repository.py' `
  'backend\app\tests\api\test_github_repositories.py' `
  'backend\app\tests\api\test_engineering_plan.py' `
  'backend\app\tests\api\test_workflows_api.py' `
  'backend\app\tests\api\test_publication_api.py' `
  'backend\app\tests\ai\workflow\test_source_identity_binding.py' `
  'backend\app\tests\ai\workflow\test_git_branch_isolation.py' -q
```

Required fixture evidence:

- GitHub default `main`, configured branch `develop`, and different 40-character SHAs.
- Missing configured branch and stale SHA fail closed.
- Configuration changes do not alter an existing run snapshot.
- A second account cannot read the first account's repository/run.
- Legacy source identity cannot publish.
- Human approval and publication digest mismatch remain enforced.
- Two accounts own repositories with the same name; name, owner, mixed-case `owner/name`, `%`, `_`, and backslash searches return only account-owned matches with stable pagination.

Record exact test counts and sanitized failure output.

## 6. Local application and deterministic browser setup

Start backend and frontend from separate terminals using the isolated database and safe fixture account. Do not add real AI/provider keys. Use mocked GitHub synchronization/publication handlers or a local deterministic API interceptor.

```powershell
# Backend terminal
Set-Location 'D:\web projects\DevPilot'
$env:DATABASE_URL = $env:TEST_DATABASE_URL
$env:REDIS_URL = $env:TEST_REDIS_URL
$env:GEMINI_API_KEY = ''
& "$day12Env\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# Frontend terminal
Set-Location 'D:\web projects\DevPilot\frontend'
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

Authenticate only through the approved local fixture/session mechanism. Never put cookies, tokens, or private response bodies in screenshots or logs.

## 7. Browser scenarios

### D12-A-003 — Publication A→B

1. Open fixture Run A Publication.
2. Edit review decision/rationale and commit message, acknowledge not-run testing, type `PUBLISH`, and open confirmation.
3. Switch to Run B without confirming.
4. Expect a closed dialog, blank confirmation, reset acknowledgement, only B lifecycle fields, no publication request, and focus on the selected-run view.
5. Resolve a delayed mocked A response; expect B query/UI to remain unchanged.

### D12-A-002 — Repository Access

1. Clear the network panel and open the route under React Strict Mode.
2. Expect stored-repository GET only and zero sync POSTs.
3. Click Sync once; expect one POST followed by stored GET.
4. Rapidly double-click; expect one POST.
5. Return a deterministic failure; expect saved rows and valid selection to remain with retry feedback.

### D12-A-004 — Reports

1. Deep-link with all supported parameters and compare URL, controls, request, and rows.
2. Apply A, apply B, then Back and Forward.
3. Search/sort and confirm page resets; paginate and confirm filters remain.
4. Open Report Details and use Back to Reports.
5. Reload; try malformed dates/UUID/status/sort/page/121-character query.
6. Expect no render-effect fetch loop and no invalid API parameter.

### D12-A-005 — Onboarding

1. Trigger footer Leave and browser Back; cancel by mouse and Escape.
2. Expect focus restoration and unchanged route/state on cancel.
3. Confirm Leave; expect Dashboard, authenticated session, and saved setup progress.
4. Return to setup and verify progress.
5. Use explicit account Sign out; expect one best-effort logout request and cleared auth/profile/query/onboarding state.
6. Repeat with an expired session and expect the existing sign-in-again notice without a loop.

### D12-A-006 — Repository search

Search fixture records by name, owner, exact/partial `owner/name`, mixed case, literal `%`, `_`, and backslash. Paginate and verify no other account's record appears.

## 8. Responsive/accessibility matrix

Repeat affected flows at 1440, 1024, 768, and 390 px. Record:

- no page-level horizontal overflow;
- keyboard Enter/Space operation;
- Escape and focus restoration for dialogs;
- touch-size and wrapping of filters/actions;
- reduced-motion mode with no request behavior change;
- network request count before and after interactions.

## 9. Evidence checklist

- [ ] Branch/HEAD/status captured.
- [ ] Sanitized environment versions captured.
- [ ] `_test` database name and Redis DB number recorded without passwords.
- [ ] Migration before/after columns and legacy IDs captured.
- [ ] Downgrade and re-upgrade output captured.
- [ ] Backend test counts captured.
- [ ] Browser URL and sanitized network-method/path logs captured.
- [ ] A→B dialog/focus evidence captured.
- [ ] Desktop/tablet/mobile screenshots contain no secrets/private data.
- [ ] Each defect marked PASS/FAIL with its evidence path.

Only after every required row passes should the corresponding backlog status move from **IMPLEMENTED — VERIFICATION PENDING** to **RESOLVED**.

# Section 08 / Batch 05 Final Fix — Profile Data and Visual Audit

## Final assessment

- **Read API implementation:** PASS
- **Frontend data integration:** PASS
- **Deterministic frontend verification:** PASS
- **Backend static and route verification:** PASS
- **Backend asynchronous test execution:** BLOCKED BY LOCAL PYTHON ENVIRONMENT
- **Authenticated visual acceptance:** PENDING

The Profile screen now uses a user-scoped, read-only GitHub analytics endpoint for genuine contribution, repository, identity, language, and recent observed activity data. Unsupported or denied sections remain independently unavailable. No placeholder chart is rendered as real evidence.

## Read API

`GET /api/v1/profile/analytics` follows the existing authenticated API Router → Service → GitHub Account Repository → GitHub Client path.

The service:

- resolves the GitHub account using the authenticated DevPilot user ID;
- keeps the OAuth access token exclusively in the backend;
- verifies that `/user` matches the saved GitHub username;
- filters repositories to the exact authenticated owner, even though the upstream request already uses `affiliation=owner`;
- deduplicates repositories by GitHub ID or full name;
- bounds repository pagination to 10 pages of 100 records;
- bounds language requests to 20 recently updated owned repositories and four concurrent requests;
- bounds public activity to three pages of 100 events and the latest 30 days;
- uses the existing GitHub client's ten-second request timeout and typed authentication, permission, rate-limit, connection, and server failures;
- caches the typed result for five minutes through the existing Redis client;
- returns availability, scope, safe message, and error code independently for every optional section.

No migration was required.

## GitHub reads used

| Section | GitHub read | Coverage |
| --- | --- | --- |
| Authenticated identity | `GET /user` | Login, name, avatar, profile URL, public repositories, followers, following |
| Contributions | `POST /graphql` with a query-only client method | `contributionsCollection(from:, to:) → contributionCalendar → totalContributions, weeks, contributionDays` for the previous 12 months |
| Owned repositories and stars | `GET /user/repos?affiliation=owner&visibility=all&sort=updated` | Accessible repositories owned by the authenticated account; paginated and deduplicated |
| Languages | `GET /repos/{owner}/{repository}/languages` | Measured language bytes for a bounded set of recently updated owned repositories |
| Recent activity | `GET /users/{username}/events/public` | Recent observed public Push, PullRequest, and Issues events in the verified owned-repository set |

GitHub GraphQL uses HTTP POST as required by GitHub, but the client rejects any operation that does not begin with `query`. No REST write method is used by Profile analytics.

## Accuracy and limitations

- The contribution metric and heatmap use the same GitHub contribution calendar. The UI labels the total as the last 12 months rather than an all-time value.
- Private contribution visibility depends on the user's existing OAuth permissions. The implementation does not request or expand scopes.
- Stars are summed only across repositories owned by the authenticated user and accessible to the current token. Collaborator repositories are excluded.
- Language percentages come from GitHub language bytes. Repository primary-language labels are not converted into percentages.
- Repository Activity is labeled **Recent observed GitHub activity**. GitHub's public events feed is bounded and may omit private or older activity, so the chart does not claim complete history.
- An ownership-verification failure also makes activity unavailable; it never converts an unverified event feed into zeros.
- Partial provider failures do not erase other available sections.

## Visual changes

Compared with `08_Supporting_Screens/target_screens/profile_screen.png`, the final implementation now provides:

- the wide gradient identity hero with a larger avatar, curved background details, and structured account metadata;
- purple, green, blue, and amber metric cards using real repository, contribution, workflow, and star totals;
- a real 12-month contribution grid with month/day labels, five intensity levels, keyboard-scrollable overflow, tooltips, total, and accessible legend;
- a real 30-day stacked activity chart with commit, pull request, and issue series plus explicit coverage text;
- a refined icon-led Account Overview;
- an expanded GitHub Identity card with public repositories, followers, following, verified link, measured language distribution, segmented bar, and legend;
- persisted DevPilot Recent Activity with semantic icons, relative timestamps, full timestamp titles, validated local destinations, and View All navigation;
- desktop, tablet, mobile, long-value, loading, partial-error, empty, and unavailable layouts.

The target's Edit Profile button, job role, subscription, Follow action, and fabricated percentage trends were intentionally omitted because current contracts do not support them.

## Files changed

- `github/utils/client.py`
- `backend/app/api/v1/application.py`
- `backend/app/schemas/application.py`
- `backend/app/services/profile_analytics_service.py`
- `backend/app/tests/api/test_application_api.py`
- `backend/app/tests/services/test_profile_analytics_service.py`
- `frontend/src/features/application/api/applicationApi.ts`
- `frontend/src/features/application/pages/ProfilePage.tsx`
- `frontend/src/features/application/styles/application.css`
- `frontend/src/features/application/utils/profilePresentation.ts`
- `frontend/src/features/application/utils/profilePresentation.test.mjs`
- `docs/sprint/day-10/section-08/PROFILE_DATA_AND_VISUAL_FINAL_AUDIT.md`

The preceding `PROFILE_REDESIGN_AUDIT.md` remains as the initial Batch 05 record.

## Tests and checks

### Passed

- Section 08 frontend presentation tests: **26 passed**
- Profile-specific frontend presentation tests: **7 passed**
- TypeScript/Vite production build: **passed**
- ESLint: **passed**
- Python `compileall` for the changed backend modules and tests: **passed**
- FastAPI route registration using the system Python environment: **passed** (`GET /api/v1/profile/analytics`, `ProfileAnalyticsResponse`)
- `git diff --check`: **passed**; only Git line-ending notices were emitted

### Authored backend regression coverage

`test_profile_analytics_service.py` covers:

- authenticated user/account binding and exact owner filtering;
- repository pagination and deduplication;
- star aggregation;
- identity, followers, and following mapping;
- GraphQL contribution-calendar mapping;
- measured language aggregation;
- observed activity filtering and daily buckets;
- Redis cache reuse;
- rate-limit and timeout section errors;
- disconnected GitHub state;
- credential non-exposure;
- query-only GraphQL enforcement and GraphQL error sanitization;
- absence of Profile write calls.

The existing application API authentication regression now includes `/api/v1/profile/analytics`.

### Local backend runner blocker

The repository virtual environment contains incomplete namespace installations for both `pytest` and `fastapi` (`pytest` has no `__main__`; `fastapi.FastAPI` cannot be imported). The system Python can import the application and verify route registration, but every trivial `asyncio` event-loop operation hangs on this host, so the async regression file could not be truthfully reported as executed. No dependency installation or environment mutation was performed.

## Visual evidence

The computer-use inventory contained no existing browser tab for the authenticated local application, and the local `localhost:5173` application was not reachable from the verification environment. Therefore no 1440 px, 1024 px, or 390 px captures are claimed. Target comparison is implementation-level only; final authenticated visual acceptance remains pending.

## Remaining live checks

1. Repair or recreate the backend test virtual environment, then run `backend/app/tests/services/test_profile_analytics_service.py` and the authenticated application API test against the guarded `*_test` database.
2. Exercise the endpoint with the user's existing GitHub OAuth token to confirm its current contribution/private-activity permissions and rate-limit budget without changing scopes.
3. Capture the authenticated production component at 1440 px, 1024 px, and 390 px and compare spacing, chart density, and long-content behavior with the target.

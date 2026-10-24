# Profile Commit Activity Fix

## Scope

This change is limited to **Profile → Repository Activity**. It preserves the existing chart dimensions, grouped-bar layout, range selector, and DevPilot theme.

## Root cause

Two independent problems made Commits disappear:

1. The backend treated `PushEvent.payload.size` as a daily commit count. A push is not a commit identity, and `size` alone cannot safely deduplicate the same commit across events. Some GitHub event payloads also omit or truncate the `commits` array, so public events alone are not a dependable commit-history source.
2. The frontend built its legend from categories having a non-zero value in the selected range. A genuine zero or unavailable commit series therefore removed the green Commits legend entry entirely.

## Data source and aggregation

Commits now come primarily from the authenticated, read-only repository commits endpoint for owned repositories:

`GET /repos/{owner}/{repository}/commits`

Requests reuse the existing OAuth credential and filter by the authenticated GitHub username, UTC `since`/`until` boundaries, and the selected backend observation window. No new OAuth scope or GitHub write operation is introduced.

Retrieval is bounded to:

- 20 recently updated owned repositories;
- 2 pages per repository;
- 100 commits per page;
- 4 concurrent repository requests.
- a 20-second overall commit-history budget, in addition to the GitHub client's per-request timeout.

Results use GitHub commit SHAs for deduplication. The commit's committer timestamp is preferred, with the author timestamp as a fallback. Dates outside the inclusive UTC observation window are discarded. Identifiable commits in public `PushEvent.payload.commits` supplement missing REST results, but `payload.size` is no longer converted into fabricated commit counts.

The API now returns `activity.commit_metadata` separately from the general public-event metadata. It identifies the commit series as available, partial, or unavailable. Partial responses disclose the bounded repository/page sample. Rate-limit, authentication, permission, and connection errors retain their existing safe classifications.

## Completeness

Commit counts are **bounded observed activity**, not complete lifetime history. They may be partial when:

- the user owns more than 20 accessible repositories;
- a repository has more than 200 matching commits in the window;
- GitHub returns a per-repository error or rate limit;
- token visibility excludes private repositories or commits.

An empty successful commit response is represented as a valid zero series. If no commit source can be read, the chart still shows the green Commits legend with an explicit `Unavailable` label; it does not invent bars.

## Frontend behavior

- The legend always contains Commits (green), Pull requests (purple), and Issues (blue).
- Commit, pull-request, and issue bars remain independent grouped series.
- Tooltips report the exact daily values returned by the backend.
- Zero values stay zero and do not hide a category.
- The existing 7-day and 30-day client-side views continue to filter the same 30-day saved payload. A 90-day option remains absent because the backend does not return a verified 90-day window.

## Files changed

- `backend/app/services/profile_analytics_service.py`
- `backend/app/schemas/application.py`
- `backend/app/tests/services/test_profile_analytics_service.py`
- `frontend/src/features/application/api/applicationApi.ts`
- `frontend/src/features/application/pages/ProfilePage.tsx`
- `frontend/src/features/application/styles/application.css`
- `frontend/src/features/application/utils/profilePresentation.ts`
- `frontend/src/features/application/utils/profilePresentation.test.mjs`
- `docs/sprint/day-10/section-08/PROFILE_COMMIT_ACTIVITY_FIX.md`

## Deterministic coverage

Backend tests cover:

- multiple identifiable commits in one push;
- multiple pushes on one day;
- duplicate SHA suppression;
- inclusive UTC date boundaries;
- missing dates and `size`-only/truncated event payloads;
- empty commit history;
- rate-limited partial results;
- fully unavailable commit history.

Frontend tests verify the fixed three-series mapping and existing range/data transformations.

## Verification

The final command results are recorded in the task response. Backend source and tests compile successfully. The local backend virtual environment currently contains an incomplete `pytest` namespace package (`No module named pytest.__main__`), while system Python hangs when starting the async test; therefore no backend pytest pass is claimed until that environment is repaired. No live GitHub request was made for this change.

from __future__ import annotations

import asyncio
import json
import uuid
from collections import Counter
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import redis_client
from app.repositories.github_account_repository import GitHubAccountRepository
from app.schemas.application import (
    ProfileActivityAnalytics,
    ProfileActivityBucket,
    ProfileAnalyticsResponse,
    ProfileContributionAnalytics,
    ProfileContributionDay,
    ProfileContributionWeek,
    ProfileIdentityAnalytics,
    ProfileLanguageAnalytics,
    ProfileLanguageShare,
    ProfileRepositoryAnalytics,
    ProfileSectionMetadata,
)
from app.services.github_account_client_service import GitHubAccountClientService
from github.utils.client import GitHubClient
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubError,
    GitHubPermissionError,
    GitHubRateLimitError,
)


CONTRIBUTION_QUERY = """query ProfileContributions($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount contributionLevel }
        }
      }
    }
  }
}"""

PROFILE_CACHE_SECONDS = 300
MAX_REPOSITORY_PAGES = 10
REPOSITORIES_PER_PAGE = 100
MAX_LANGUAGE_REPOSITORIES = 20
MAX_EVENT_PAGES = 3
EVENTS_PER_PAGE = 100
MAX_ACTIVITY_REPOSITORIES = 20
MAX_COMMIT_PAGES_PER_REPOSITORY = 2
COMMITS_PER_PAGE = 100
COMMIT_ACTIVITY_TIMEOUT_SECONDS = 20


def _metadata(
    status: str,
    scope: str,
    *,
    message: str | None = None,
    error_code: str | None = None,
) -> ProfileSectionMetadata:
    return ProfileSectionMetadata(
        status=status, scope=scope, message=message, error_code=error_code
    )


def _error_metadata(error: Exception, scope: str) -> ProfileSectionMetadata:
    if isinstance(error, GitHubRateLimitError):
        return _metadata(
            "unavailable", scope,
            message="GitHub rate limits prevented this profile section from loading.",
            error_code="GITHUB_RATE_LIMITED",
        )
    if isinstance(error, GitHubAuthenticationError):
        return _metadata(
            "unavailable", scope,
            message="Reconnect GitHub to load this profile section.",
            error_code="GITHUB_AUTHENTICATION_FAILED",
        )
    if isinstance(error, GitHubPermissionError):
        return _metadata(
            "unavailable", scope,
            message="The current GitHub permissions do not expose this profile section.",
            error_code="GITHUB_PERMISSION_DENIED",
        )
    if isinstance(error, GitHubConnectionError):
        return _metadata(
            "unavailable", scope,
            message="GitHub could not be reached. Retry this profile section later.",
            error_code="GITHUB_UNAVAILABLE",
        )
    return _metadata(
        "unavailable", scope,
        message="GitHub could not provide this profile section.",
        error_code="GITHUB_ERROR",
    )


class ProfileAnalyticsService:
    """Read-only, user-scoped GitHub analytics for the Profile screen."""

    def __init__(
        self,
        db: AsyncSession,
        *,
        redis: Redis = redis_client,
        client_factory: Callable[[Any], GitHubClient] = GitHubAccountClientService.create_client,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.account_repository = GitHubAccountRepository(db)
        self.redis = redis
        self.client_factory = client_factory
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    async def get(self, user_id: uuid.UUID) -> ProfileAnalyticsResponse:
        cache_key = f"profile:analytics:{user_id}"
        cached = await self._cache_get(cache_key)
        if cached is not None:
            return cached

        account = await self.account_repository.get_by_user_id(user_id)
        if account is None:
            return self._disconnected_response()

        now = self.clock().astimezone(timezone.utc)
        async with self.client_factory(account) as client:
            identity = await self._identity(client, account.github_username)
            repositories, repositories_truncated, repository_error = await self._owned_repositories(
                client, account.github_username
            )
            repository_section = self._repository_section(
                repositories, repositories_truncated, repository_error
            )
            contributions = await self._contributions(
                client, account.github_username, now
            )
            languages = await self._languages(client, repositories, repository_error)
            activity = await self._activity(
                client, account.github_username, repositories, repository_error, now
            )

        response = ProfileAnalyticsResponse(
            identity=identity,
            contributions=contributions,
            repositories=repository_section,
            languages=languages,
            activity=activity,
        )
        await self._cache_set(cache_key, response)
        return response

    async def _cache_get(self, key: str) -> ProfileAnalyticsResponse | None:
        try:
            value = await self.redis.get(key)
            return ProfileAnalyticsResponse.model_validate_json(value) if value else None
        except Exception:
            return None

    async def _cache_set(self, key: str, value: ProfileAnalyticsResponse) -> None:
        try:
            await self.redis.setex(
                key, PROFILE_CACHE_SECONDS, value.model_dump_json()
            )
        except Exception:
            return

    @staticmethod
    def _disconnected_response() -> ProfileAnalyticsResponse:
        unavailable = _metadata(
            "unavailable", "Authenticated GitHub account",
            message="Connect GitHub to load profile analytics.",
            error_code="GITHUB_NOT_CONNECTED",
        )
        return ProfileAnalyticsResponse(
            identity=ProfileIdentityAnalytics(metadata=unavailable),
            contributions=ProfileContributionAnalytics(metadata=unavailable),
            repositories=ProfileRepositoryAnalytics(metadata=unavailable),
            languages=ProfileLanguageAnalytics(metadata=unavailable),
            activity=ProfileActivityAnalytics(
                metadata=unavailable, commit_metadata=unavailable
            ),
        )

    async def _identity(
        self, client: GitHubClient, expected_username: str
    ) -> ProfileIdentityAnalytics:
        scope = "Authenticated GitHub identity"
        try:
            data = await client.get("/user")
            if not isinstance(data, dict):
                raise GitHubError("GitHub returned an invalid identity response.")
            login = str(data.get("login") or "")
            if login.casefold() != expected_username.casefold():
                raise GitHubAuthenticationError("GitHub account identity changed.")
            return ProfileIdentityAnalytics(
                metadata=_metadata("available", scope),
                username=login,
                name=data.get("name") if isinstance(data.get("name"), str) else None,
                avatar_url=data.get("avatar_url") if isinstance(data.get("avatar_url"), str) else None,
                profile_url=data.get("html_url") if isinstance(data.get("html_url"), str) else None,
                public_repositories=max(int(data.get("public_repos") or 0), 0),
                followers=max(int(data.get("followers") or 0), 0),
                following=max(int(data.get("following") or 0), 0),
            )
        except (GitHubError, TypeError, ValueError) as error:
            return ProfileIdentityAnalytics(metadata=_error_metadata(error, scope))

    async def _owned_repositories(
        self, client: GitHubClient, username: str
    ) -> tuple[list[dict[str, Any]], bool, Exception | None]:
        repositories: dict[int | str, dict[str, Any]] = {}
        try:
            for page in range(1, MAX_REPOSITORY_PAGES + 1):
                response = await client.get_response(
                    "/user/repos",
                    params={
                        "affiliation": "owner", "visibility": "all",
                        "sort": "updated", "per_page": REPOSITORIES_PER_PAGE,
                        "page": page,
                    },
                )
                payload = response.json()
                if not isinstance(payload, list):
                    raise GitHubError("GitHub returned an invalid repository response.")
                for repository in payload:
                    if not isinstance(repository, dict):
                        continue
                    owner = repository.get("owner") or {}
                    if str(owner.get("login") or "").casefold() != username.casefold():
                        continue
                    key = repository.get("id") or repository.get("full_name")
                    if key is not None:
                        repositories[key] = repository
                pagination = client.get_pagination(response)
                if not pagination.has_next:
                    return list(repositories.values()), False, None
            return list(repositories.values()), True, None
        except (GitHubError, json.JSONDecodeError, TypeError, ValueError) as error:
            return [], False, error

    @staticmethod
    def _repository_section(
        repositories: list[dict[str, Any]], truncated: bool, error: Exception | None
    ) -> ProfileRepositoryAnalytics:
        scope = "Repositories owned by the authenticated GitHub account and accessible to its current token"
        if error is not None:
            return ProfileRepositoryAnalytics(metadata=_error_metadata(error, scope))
        status = "partial" if truncated else "available"
        message = (
            f"Results are limited to the first {MAX_REPOSITORY_PAGES * REPOSITORIES_PER_PAGE} owned repositories."
            if truncated else None
        )
        return ProfileRepositoryAnalytics(
            metadata=_metadata(status, scope, message=message),
            owned_repository_count=len(repositories),
            total_stars=sum(max(int(item.get("stargazers_count") or 0), 0) for item in repositories),
        )

    async def _contributions(
        self, client: GitHubClient, username: str, now: datetime
    ) -> ProfileContributionAnalytics:
        scope = "GitHub contribution calendar for the previous 12 months; private activity depends on existing token permissions"
        starts = (now - timedelta(days=365)).date()
        ends = now.date()
        try:
            data = await client.graphql(
                CONTRIBUTION_QUERY,
                variables={
                    "login": username,
                    "from": datetime.combine(starts, datetime.min.time(), tzinfo=timezone.utc).isoformat(),
                    "to": now.isoformat(),
                },
            )
            calendar = (((data.get("user") or {}).get("contributionsCollection") or {}).get("contributionCalendar") or {})
            raw_weeks = calendar.get("weeks")
            if not isinstance(raw_weeks, list):
                raise GitHubError("GitHub returned an invalid contribution calendar.")
            weeks: list[ProfileContributionWeek] = []
            for raw_week in raw_weeks:
                raw_days = raw_week.get("contributionDays") if isinstance(raw_week, dict) else None
                if not isinstance(raw_days, list):
                    continue
                days = [
                    ProfileContributionDay(
                        date=day["date"],
                        count=max(int(day.get("contributionCount") or 0), 0),
                        level=str(day.get("contributionLevel") or "NONE"),
                    )
                    for day in raw_days
                    if isinstance(day, dict) and day.get("date")
                ]
                weeks.append(ProfileContributionWeek(days=days))
            return ProfileContributionAnalytics(
                metadata=_metadata("available", scope),
                total=max(int(calendar.get("totalContributions") or 0), 0),
                starts_at=starts, ends_at=ends, weeks=weeks,
            )
        except (GitHubError, TypeError, ValueError) as error:
            return ProfileContributionAnalytics(
                metadata=_error_metadata(error, scope), starts_at=starts, ends_at=ends
            )

    async def _languages(
        self,
        client: GitHubClient,
        repositories: list[dict[str, Any]],
        repository_error: Exception | None,
    ) -> ProfileLanguageAnalytics:
        scope = f"Measured GitHub language bytes across up to {MAX_LANGUAGE_REPOSITORIES} recently updated owned repositories"
        if repository_error is not None:
            return ProfileLanguageAnalytics(metadata=_error_metadata(repository_error, scope))
        eligible = repositories[:MAX_LANGUAGE_REPOSITORIES]
        totals: Counter[str] = Counter()
        semaphore = asyncio.Semaphore(4)

        async def fetch(repository: dict[str, Any]) -> dict[str, int] | None:
            full_name = repository.get("full_name")
            if not isinstance(full_name, str):
                return None
            try:
                async with semaphore:
                    payload = await client.get(f"/repos/{full_name}/languages")
                if not isinstance(payload, dict):
                    return None
                return {
                    str(name): max(int(value), 0)
                    for name, value in payload.items()
                    if isinstance(name, str) and isinstance(value, int)
                }
            except GitHubError:
                return None

        results = await asyncio.gather(*(fetch(repository) for repository in eligible))
        succeeded = 0
        for result in results:
            if result is None:
                continue
            succeeded += 1
            totals.update(result)
        if eligible and succeeded == 0:
            return ProfileLanguageAnalytics(
                metadata=_metadata(
                    "unavailable", scope,
                    message="GitHub did not return language data for the eligible repositories.",
                    error_code="GITHUB_LANGUAGE_DATA_UNAVAILABLE",
                )
            )
        total_bytes = sum(totals.values())
        status = "partial" if len(repositories) > len(eligible) or succeeded < len(eligible) else "available"
        message = None
        if status == "partial":
            message = f"Language bytes were available for {succeeded} of {len(eligible)} sampled repositories."
        languages = [
            ProfileLanguageShare(
                name=name, bytes=value,
                percentage=round(value * 100 / total_bytes, 1) if total_bytes else 0,
            )
            for name, value in totals.most_common()
        ]
        return ProfileLanguageAnalytics(
            metadata=_metadata(status, scope, message=message),
            total_bytes=total_bytes, languages=languages,
        )

    async def _activity(
        self,
        client: GitHubClient,
        username: str,
        repositories: list[dict[str, Any]],
        repository_error: Exception | None,
        now: datetime,
    ) -> ProfileActivityAnalytics:
        scope = "Recent observed public GitHub events and bounded commit history in owned repositories"
        commit_scope = (
            f"Authenticated-user commits across up to {MAX_ACTIVITY_REPOSITORIES} "
            f"recently updated owned repositories and {MAX_COMMIT_PAGES_PER_REPOSITORY * COMMITS_PER_PAGE} commits per repository"
        )
        end = now.date()
        start = end - timedelta(days=29)
        if repository_error is not None:
            return ProfileActivityAnalytics(
                metadata=_error_metadata(repository_error, scope),
                commit_metadata=_error_metadata(repository_error, commit_scope),
                starts_at=start, ends_at=end,
            )
        repository_names = {
            str(repository.get("full_name") or "").casefold()
            for repository in repositories
        }
        counts = {
            start + timedelta(days=offset): {"commits": 0, "pull_requests": 0, "issues": 0}
            for offset in range(30)
        }
        seen: set[str] = set()
        observed_commits: dict[str, date] = {}
        events_error: Exception | None = None
        try:
            for page in range(1, MAX_EVENT_PAGES + 1):
                response = await client.get_response(
                    f"/users/{username}/events/public",
                    params={"per_page": EVENTS_PER_PAGE, "page": page},
                )
                events = response.json()
                if not isinstance(events, list):
                    raise GitHubError("GitHub returned an invalid activity response.")
                for event in events:
                    if not isinstance(event, dict):
                        continue
                    event_id = str(event.get("id") or "")
                    if event_id and event_id in seen:
                        continue
                    seen.add(event_id)
                    repository_name = str((event.get("repo") or {}).get("name") or "").casefold()
                    if repository_name not in repository_names:
                        continue
                    created_at = event.get("created_at")
                    if not isinstance(created_at, str):
                        continue
                    try:
                        event_day = datetime.fromisoformat(created_at.replace("Z", "+00:00")).date()
                    except ValueError:
                        continue
                    if event_day not in counts:
                        continue
                    kind = event.get("type")
                    payload = event.get("payload") or {}
                    if kind == "PushEvent":
                        commits = payload.get("commits") if isinstance(payload, dict) else None
                        if isinstance(commits, list):
                            for commit in commits:
                                sha = str(commit.get("sha") or "") if isinstance(commit, dict) else ""
                                if sha:
                                    observed_commits.setdefault(sha, event_day)
                    elif kind == "PullRequestEvent":
                        counts[event_day]["pull_requests"] += 1
                    elif kind == "IssuesEvent":
                        counts[event_day]["issues"] += 1
                if not client.get_pagination(response).has_next:
                    break
        except (GitHubError, json.JSONDecodeError, TypeError, ValueError) as error:
            events_error = error

        commit_records, commit_successes, commit_failures, commit_truncated = await self._commit_activity(
            client, username, repositories, start, end
        )
        # REST commit history is preferred because it provides stable identities
        # and timestamps. Identifiable PushEvent commits fill only missing SHAs.
        for sha, commit_day in observed_commits.items():
            commit_records.setdefault(sha, commit_day)
        for commit_day in commit_records.values():
            if commit_day in counts:
                counts[commit_day]["commits"] += 1

        sampled = min(len(repositories), MAX_ACTIVITY_REPOSITORIES)
        if sampled == 0:
            commit_metadata = _metadata("available", commit_scope)
        elif commit_successes == 0 and not observed_commits:
            commit_metadata = _error_metadata(
                commit_failures[0] if commit_failures else GitHubError("Commit history unavailable."),
                commit_scope,
            )
        else:
            commit_is_partial = bool(
                commit_failures
                or commit_truncated
                or len(repositories) > MAX_ACTIVITY_REPOSITORIES
                or commit_successes < sampled
            )
            commit_metadata = _metadata(
                "partial" if commit_is_partial else "available",
                commit_scope,
                message=(
                    f"Commit history was available for {commit_successes} of {sampled} sampled repositories"
                    + ("; identifiable public push commits supplemented missing results." if observed_commits else ".")
                    if commit_is_partial else None
                ),
            )

        if events_error is not None:
            event_error = _error_metadata(events_error, scope)
            activity_metadata = _metadata(
                "partial", scope,
                message="Pull request and issue events are unavailable; bounded commit history may still be shown.",
                error_code=event_error.error_code,
            )
        else:
            activity_metadata = _metadata(
                "partial", scope,
                message="Pull requests and issues use bounded public events; commits use bounded authenticated repository history.",
            )
        return ProfileActivityAnalytics(
            metadata=activity_metadata,
            commit_metadata=commit_metadata,
            starts_at=start, ends_at=end,
            buckets=[ProfileActivityBucket(date=day, **values) for day, values in counts.items()],
        )

    async def _commit_activity(
        self,
        client: GitHubClient,
        username: str,
        repositories: list[dict[str, Any]],
        start: date,
        end: date,
    ) -> tuple[dict[str, date], int, list[Exception], bool]:
        records: dict[str, date] = {}
        failures: list[Exception] = []
        truncated = len(repositories) > MAX_ACTIVITY_REPOSITORIES
        semaphore = asyncio.Semaphore(4)
        since = datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc).isoformat()
        until = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc).isoformat()

        async def fetch(repository: dict[str, Any]) -> tuple[dict[str, date], Exception | None, bool]:
            full_name = repository.get("full_name")
            if not isinstance(full_name, str) or not full_name:
                return {}, GitHubError("Repository identity unavailable."), False
            result: dict[str, date] = {}
            try:
                async with semaphore:
                    for page in range(1, MAX_COMMIT_PAGES_PER_REPOSITORY + 1):
                        response = await client.get_response(
                            f"/repos/{full_name}/commits",
                            params={
                                "author": username, "since": since, "until": until,
                                "per_page": COMMITS_PER_PAGE, "page": page,
                            },
                        )
                        payload = response.json()
                        if not isinstance(payload, list):
                            raise GitHubError("GitHub returned invalid commit history.")
                        for item in payload:
                            if not isinstance(item, dict):
                                continue
                            sha = str(item.get("sha") or "")
                            commit = item.get("commit") or {}
                            committer = (commit.get("committer") or {}) if isinstance(commit, dict) else {}
                            author = (commit.get("author") or {}) if isinstance(commit, dict) else {}
                            timestamp = committer.get("date") or author.get("date")
                            if not sha or not isinstance(timestamp, str):
                                continue
                            try:
                                commit_day = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(timezone.utc).date()
                            except ValueError:
                                continue
                            if start <= commit_day <= end:
                                result.setdefault(sha, commit_day)
                        pagination = client.get_pagination(response)
                        if not pagination.has_next:
                            return result, None, False
                    return result, None, True
            except (GitHubError, json.JSONDecodeError, TypeError, ValueError) as error:
                return result, error, False

        sampled = repositories[:MAX_ACTIVITY_REPOSITORIES]
        tasks = [asyncio.create_task(fetch(repository)) for repository in sampled]
        done, pending = await asyncio.wait(
            tasks, timeout=COMMIT_ACTIVITY_TIMEOUT_SECONDS
        ) if tasks else (set(), set())
        if pending:
            truncated = True
            failures.append(GitHubConnectionError("Bounded commit history timed out."))
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
        results = [task.result() for task in done if not task.cancelled()]
        successes = 0
        for repository_records, error, repository_truncated in results:
            records.update(repository_records)
            truncated = truncated or repository_truncated
            if error is not None:
                failures.append(error)
            else:
                successes += 1
        return records, successes, failures, truncated

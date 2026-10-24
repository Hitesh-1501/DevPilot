from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from app.services.profile_analytics_service import ProfileAnalyticsService
from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubError
from github.utils.exceptions import GitHubConnectionError, GitHubRateLimitError
from github.utils.pagination import parse_link_header


class FakeRedis:
    def __init__(self):
        self.values: dict[str, str] = {}

    async def get(self, key):
        return self.values.get(key)

    async def setex(self, key, _ttl, value):
        self.values[key] = value


class FakeGitHubClient:
    def __init__(self):
        self.graphql_variables = None
        self.calls: list[tuple[str, str]] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, endpoint, *, params=None):
        self.calls.append(("GET", endpoint))
        if endpoint == "/user":
            return {
                "login": "owner", "name": "Owner Name",
                "avatar_url": "https://avatars.example/owner", "html_url": "https://github.com/owner",
                "public_repos": 2, "followers": 8, "following": 3,
            }
        if endpoint.endswith("/languages"):
            return {"TypeScript": 80, "CSS": 20} if "one" in endpoint else {"Kotlin": 100}
        raise AssertionError(f"Unexpected GET {endpoint}")

    async def graphql(self, query, *, variables=None):
        self.calls.append(("GRAPHQL", "/graphql"))
        assert query.lstrip().startswith("query")
        self.graphql_variables = variables
        return {"user": {"contributionsCollection": {"contributionCalendar": {
            "totalContributions": 12,
            "weeks": [{"contributionDays": [
                {"date": "2026-10-22", "contributionCount": 4, "contributionLevel": "SECOND_QUARTILE"}
            ]}],
        }}}}

    async def get_response(self, endpoint, *, params=None):
        self.calls.append(("GET", endpoint))
        page = params["page"]
        request = httpx.Request("GET", f"https://api.github.test{endpoint}")
        if endpoint == "/user/repos":
            if page == 1:
                payload = [
                    {"id": 1, "full_name": "owner/one", "owner": {"login": "owner"}, "stargazers_count": 4},
                    {"id": 99, "full_name": "other/shared", "owner": {"login": "other"}, "stargazers_count": 999},
                ]
                return httpx.Response(200, request=request, json=payload, headers={"link": '<https://api.github.test/user/repos?page=2>; rel="next"'})
            return httpx.Response(200, request=request, json=[
                {"id": 1, "full_name": "owner/one", "owner": {"login": "owner"}, "stargazers_count": 5},
                {"id": 2, "full_name": "owner/two", "owner": {"login": "OWNER"}, "stargazers_count": 2},
            ])
        if endpoint == "/users/owner/events/public":
            return httpx.Response(200, request=request, json=[
                {"id": "e1", "type": "PushEvent", "created_at": "2026-10-23T08:00:00Z", "repo": {"name": "owner/one"}, "payload": {"size": 3}},
                {"id": "e2", "type": "PullRequestEvent", "created_at": "2026-10-23T09:00:00Z", "repo": {"name": "owner/two"}, "payload": {}},
                {"id": "e3", "type": "IssuesEvent", "created_at": "2026-10-23T10:00:00Z", "repo": {"name": "other/shared"}, "payload": {}},
            ])
        if endpoint == "/repos/owner/one/commits":
            return httpx.Response(200, request=request, json=[
                {"sha": "a", "commit": {"committer": {"date": "2026-10-23T06:00:00Z"}}},
                {"sha": "b", "commit": {"committer": {"date": "2026-10-23T07:00:00Z"}}},
                {"sha": "c", "commit": {"committer": {"date": "2026-10-23T08:00:00Z"}}},
            ])
        if endpoint == "/repos/owner/two/commits":
            return httpx.Response(200, request=request, json=[])
        raise AssertionError(f"Unexpected response GET {endpoint}")

    @staticmethod
    def get_pagination(response):
        return parse_link_header(response.headers.get("link"))


def service_with(client, *, account=True):
    redis = FakeRedis()
    service = ProfileAnalyticsService(
        AsyncMock(), redis=redis, client_factory=lambda _account: client,
        clock=lambda: datetime(2026, 10, 23, 12, tzinfo=timezone.utc),
    )
    service.account_repository = AsyncMock()
    service.account_repository.get_by_user_id.return_value = (
        SimpleNamespace(id=uuid4(), github_id=42, github_username="owner", access_token="secret-token") if account else None
    )
    service.snapshot_repository = AsyncMock()
    service.snapshot_repository.get.return_value = None
    return service, redis


@pytest.mark.asyncio
async def test_profile_analytics_maps_owned_paginated_github_evidence_without_credentials():
    github = FakeGitHubClient()
    service, _redis = service_with(github)

    result = await service.get(uuid4())

    assert result.identity.public_repositories == 2
    assert result.identity.followers == 8
    assert result.contributions.total == 12
    assert result.contributions.weeks[0].days[0].count == 4
    assert result.repositories.owned_repository_count == 2
    assert result.repositories.total_stars == 7
    assert result.languages.total_bytes == 200
    assert {item.name: item.bytes for item in result.languages.languages} == {
        "TypeScript": 80, "CSS": 20, "Kotlin": 100,
    }
    today = result.activity.buckets[-1]
    assert (today.commits, today.pull_requests, today.issues) == (3, 1, 0)
    assert github.graphql_variables["login"] == "owner"
    assert "secret-token" not in result.model_dump_json()
    assert not any(method in {"PATCH", "PUT", "DELETE"} for method, _ in github.calls)


@pytest.mark.asyncio
async def test_profile_analytics_cache_avoids_repeating_github_reads():
    github = FakeGitHubClient()
    service, redis = service_with(github)
    user_id = uuid4()
    first = await service.get(user_id)
    calls = len(github.calls)

    second = await service.get(user_id)

    assert second.model_dump(exclude={"cache"}) == first.model_dump(exclude={"cache"})
    assert first.cache.state == "refreshed"
    assert second.cache.state == "cached"
    assert len(github.calls) == calls
    assert redis.values


@pytest.mark.asyncio
async def test_fresh_persisted_snapshot_avoids_github_reads_when_redis_is_empty():
    github = FakeGitHubClient()
    service, _redis = service_with(github)
    user_id = uuid4()
    first = await service.get(user_id)
    account = service.account_repository.get_by_user_id.return_value
    service.redis.values.clear()
    service.snapshot_repository.get.return_value = SimpleNamespace(
        payload=first.model_dump(mode="json"),
        fetched_at=datetime(2026, 10, 23, 11, tzinfo=timezone.utc),
        expires_at=datetime(2026, 10, 23, 13, tzinfo=timezone.utc),
        error_status=None,
    )
    github.calls.clear()

    second = await service.get(user_id)

    assert second.cache.state == "cached"
    assert github.calls == []
    service.snapshot_repository.get.assert_awaited_with(
        account.id, period_days=30, source="github-profile-v1"
    )


@pytest.mark.asyncio
async def test_explicit_refresh_bypasses_fresh_snapshot_and_saves_new_expiry():
    github = FakeGitHubClient()
    service, _redis = service_with(github)
    service.snapshot_repository.get.return_value = SimpleNamespace(
        payload=service._disconnected_response().model_dump(mode="json"),
        fetched_at=datetime(2026, 10, 23, 11, tzinfo=timezone.utc),
        expires_at=datetime(2026, 10, 23, 13, tzinfo=timezone.utc),
        error_status=None,
    )

    result = await service.get(uuid4(), force_refresh=True)

    assert result.cache.state == "refreshed"
    assert github.calls
    assert service.snapshot_repository.upsert.await_count == 1
    assert service.snapshot_repository.upsert.await_args.kwargs["expires_at"] == (
        datetime(2026, 10, 23, 12, tzinfo=timezone.utc) + timedelta(hours=1)
    )


@pytest.mark.asyncio
async def test_expired_snapshot_refreshes_from_provider():
    github = FakeGitHubClient()
    service, _redis = service_with(github)
    service.snapshot_repository.get.return_value = SimpleNamespace(
        payload=service._disconnected_response().model_dump(mode="json"),
        fetched_at=datetime(2026, 10, 23, 10, tzinfo=timezone.utc),
        expires_at=datetime(2026, 10, 23, 11, tzinfo=timezone.utc),
        error_status=None,
    )

    result = await service.get(uuid4())

    assert result.cache.state == "refreshed"
    assert github.calls.count(("GET", "/user")) == 1
    service.snapshot_repository.upsert.assert_awaited_once()


@pytest.mark.asyncio
async def test_provider_failure_returns_stale_saved_snapshot_without_overwriting_it():
    github = FakeGitHubClient()
    github.get = AsyncMock(side_effect=GitHubConnectionError("timeout"))
    service, _redis = service_with(github)
    saved = service._disconnected_response()
    saved.identity.metadata.status = "available"
    saved.identity.username = "owner"
    service.snapshot_repository.get.return_value = SimpleNamespace(
        payload=saved.model_dump(mode="json"),
        fetched_at=datetime(2026, 10, 22, 10, tzinfo=timezone.utc),
        expires_at=datetime(2026, 10, 22, 11, tzinfo=timezone.utc),
        error_status=None,
    )

    result = await service.get(uuid4())

    assert result.cache.state == "stale"
    assert result.identity.username == "owner"
    service.snapshot_repository.upsert.assert_not_awaited()
    service.snapshot_repository.mark_refresh_error.assert_awaited_once()


@pytest.mark.asyncio
async def test_account_identity_is_checked_before_redis_cache_lookup():
    service, redis = service_with(FakeGitHubClient(), account=False)
    redis.values["profile:analytics:stale-user"] = service._disconnected_response().model_dump_json()

    result = await service.get(uuid4())

    assert result.cache.state == "unavailable"
    assert result.identity.metadata.error_code == "GITHUB_NOT_CONNECTED"


@pytest.mark.asyncio
async def test_concurrent_profile_requests_share_one_provider_refresh():
    github = FakeGitHubClient()
    service, _redis = service_with(github)
    user_id = uuid4()

    first, second = await __import__("asyncio").gather(
        service.get(user_id), service.get(user_id)
    )

    assert first.identity.username == second.identity.username == "owner"
    assert github.calls.count(("GET", "/user")) == 1


@pytest.mark.asyncio
async def test_github_account_change_does_not_reuse_previous_account_cache():
    github = FakeGitHubClient()
    service, _redis = service_with(github)
    user_id = uuid4()
    first_account = service.account_repository.get_by_user_id.return_value
    await service.get(user_id)
    first_calls = len(github.calls)
    service.account_repository.get_by_user_id.return_value = SimpleNamespace(
        id=uuid4(), github_id=84, github_username="owner", access_token="replacement-token"
    )

    await service.get(user_id)

    assert service.account_repository.get_by_user_id.return_value.id != first_account.id
    assert len(github.calls) > first_calls


@pytest.mark.asyncio
async def test_profile_analytics_returns_independent_unavailable_sections_for_provider_errors():
    github = FakeGitHubClient()
    github.graphql = AsyncMock(side_effect=GitHubRateLimitError("limited"))
    original_get_response = github.get_response

    async def get_response(endpoint, *, params=None):
        if endpoint.endswith("/events/public"):
            raise GitHubConnectionError("timeout")
        return await original_get_response(endpoint, params=params)

    github.get_response = get_response
    service, _redis = service_with(github)

    result = await service.get(uuid4())

    assert result.identity.metadata.status == "available"
    assert result.repositories.metadata.status == "available"
    assert result.contributions.metadata.error_code == "GITHUB_RATE_LIMITED"
    assert result.activity.metadata.error_code == "GITHUB_UNAVAILABLE"


class ActivityGitHubClient:
    def __init__(self, events, commits_by_repository, failures=None):
        self.events = events
        self.commits_by_repository = commits_by_repository
        self.failures = failures or {}
        self.params: list[tuple[str, dict]] = []

    async def get_response(self, endpoint, *, params=None):
        self.params.append((endpoint, params or {}))
        if endpoint == "/users/owner/events/public":
            return httpx.Response(200, request=httpx.Request("GET", f"https://api.github.test{endpoint}"), json=self.events)
        if endpoint in self.failures:
            raise self.failures[endpoint]
        repository = endpoint.removeprefix("/repos/").removesuffix("/commits")
        payload = self.commits_by_repository.get(repository, [])
        return httpx.Response(200, request=httpx.Request("GET", f"https://api.github.test{endpoint}"), json=payload)

    @staticmethod
    def get_pagination(response):
        return parse_link_header(response.headers.get("link"))


def repository(name):
    return {"id": name, "full_name": name, "owner": {"login": "owner"}}


@pytest.mark.asyncio
async def test_activity_counts_identifiable_push_commits_and_deduplicates_multiple_pushes():
    github = ActivityGitHubClient(events=[
        {"id": "p1", "type": "PushEvent", "created_at": "2026-10-23T08:00:00Z", "repo": {"name": "owner/one"}, "payload": {"size": 8, "commits": [{"sha": "a"}, {"sha": "b"}]}},
        {"id": "p2", "type": "PushEvent", "created_at": "2026-10-23T09:00:00Z", "repo": {"name": "owner/one"}, "payload": {"size": 2, "commits": [{"sha": "b"}, {"sha": "c"}]}},
    ], commits_by_repository={"owner/one": []})
    service, _redis = service_with(github)

    result = await service._activity(github, "owner", [repository("owner/one")], None, datetime(2026, 10, 23, 12, tzinfo=timezone.utc))

    assert result.buckets[-1].commits == 3
    assert result.commit_metadata.status == "available"


@pytest.mark.asyncio
async def test_activity_commit_history_deduplicates_and_enforces_date_boundaries():
    github = ActivityGitHubClient(events=[], commits_by_repository={"owner/one": [
        {"sha": "start", "commit": {"committer": {"date": "2026-09-24T00:00:00Z"}}},
        {"sha": "start", "commit": {"committer": {"date": "2026-09-24T00:00:00Z"}}},
        {"sha": "end", "commit": {"author": {"date": "2026-10-23T23:59:59Z"}}},
        {"sha": "before", "commit": {"committer": {"date": "2026-09-23T23:59:59Z"}}},
        {"sha": "after", "commit": {"committer": {"date": "2026-10-24T00:00:00Z"}}},
        {"sha": "missing-date", "commit": {}},
    ]})
    service, _redis = service_with(github)

    result = await service._activity(github, "owner", [repository("owner/one")], None, datetime(2026, 10, 23, 12, tzinfo=timezone.utc))

    assert sum(bucket.commits for bucket in result.buckets) == 2
    assert result.buckets[0].commits == 1
    assert result.buckets[-1].commits == 1
    commit_request = next(params for endpoint, params in github.params if endpoint.endswith("/commits"))
    assert commit_request["since"].startswith("2026-09-24T00:00:00")
    assert commit_request["until"].startswith("2026-10-24T00:00:00")


@pytest.mark.asyncio
async def test_activity_preserves_empty_history_and_classifies_partial_commit_failures():
    rate_limit = GitHubRateLimitError("limited")
    github = ActivityGitHubClient(
        events=[], commits_by_repository={"owner/one": []},
        failures={"/repos/owner/two/commits": rate_limit},
    )
    service, _redis = service_with(github)

    result = await service._activity(
        github, "owner", [repository("owner/one"), repository("owner/two")], None,
        datetime(2026, 10, 23, 12, tzinfo=timezone.utc),
    )

    assert sum(bucket.commits for bucket in result.buckets) == 0
    assert result.commit_metadata.status == "partial"
    assert "1 of 2" in (result.commit_metadata.message or "")


@pytest.mark.asyncio
async def test_activity_marks_commit_series_unavailable_when_all_commit_reads_fail():
    github = ActivityGitHubClient(
        events=[{"id": "p1", "type": "PushEvent", "created_at": "2026-10-23T08:00:00Z", "repo": {"name": "owner/one"}, "payload": {"size": 4}}],
        commits_by_repository={},
        failures={"/repos/owner/one/commits": GitHubRateLimitError("limited")},
    )
    service, _redis = service_with(github)

    result = await service._activity(github, "owner", [repository("owner/one")], None, datetime(2026, 10, 23, 12, tzinfo=timezone.utc))

    assert sum(bucket.commits for bucket in result.buckets) == 0
    assert result.commit_metadata.status == "unavailable"
    assert result.commit_metadata.error_code == "GITHUB_RATE_LIMITED"


@pytest.mark.asyncio
async def test_profile_analytics_is_user_scoped_and_safe_when_github_is_disconnected():
    service, _redis = service_with(FakeGitHubClient(), account=False)
    user_id = uuid4()

    result = await service.get(user_id)

    service.account_repository.get_by_user_id.assert_awaited_once_with(user_id)
    assert result.identity.metadata.error_code == "GITHUB_NOT_CONNECTED"
    assert result.repositories.total_stars is None


@pytest.mark.asyncio
async def test_github_graphql_helper_allows_queries_and_rejects_mutations():
    client = object.__new__(GitHubClient)
    client._request = AsyncMock(return_value={"data": {"viewer": {"login": "owner"}}})

    data = await client.graphql("query Viewer { viewer { login } }")

    assert data["viewer"]["login"] == "owner"
    client._request.assert_awaited_once()
    with pytest.raises(ValueError, match="read-only"):
        await client.graphql("mutation Update { updateUserStatus(input: {}) { clientMutationId } }")


@pytest.mark.asyncio
async def test_github_graphql_helper_classifies_graphql_errors_without_exposing_payload():
    client = object.__new__(GitHubClient)
    client._request = AsyncMock(return_value={"errors": [{"message": "sensitive provider detail"}]})

    with pytest.raises(GitHubError, match="could not complete") as raised:
        await client.graphql("query Viewer { viewer { login } }")

    assert "sensitive" not in str(raised.value)

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import create_access_token
from app.main import app


@pytest.mark.asyncio
async def test_auth_me_requires_authentication() -> None:
    """Unauthenticated request should return 401."""

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_auth_me_rejects_invalid_token() -> None:
    """Invalid JWT should return 401."""

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/auth/me",
            headers={
                "Authorization": "Bearer invalid-token",
            },
        )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_invalid_token() -> None:
    """Invalid refresh token should return 401."""

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/refresh",
            json={
                "refresh_token": "invalid-refresh-token",
            },
        )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_empty_token() -> None:
    """Empty refresh token should fail Pydantic validation."""

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/refresh",
            json={
                "refresh_token": "",
            },
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_logout_rejects_invalid_token() -> None:
    """Invalid refresh token should return 401 during logout."""

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/logout",
            json={
                "refresh_token": "invalid-refresh-token",
            },
        )

    assert response.status_code == 401



@pytest.mark.asyncio
async def test_github_callback_requires_code() -> None:
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/auth/github/callback",
            params={"state": "test-state"},
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith(
        "?error=oauth_state_invalid&purpose=identity"
    )


@pytest.mark.asyncio
async def test_github_callback_requires_state() -> None:
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/auth/github/callback",
            params={"code": "test-code"},
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith(
        "?error=oauth_state_invalid&purpose=identity"
    )


@pytest.mark.asyncio
async def test_github_callback_rejects_invalid_state() -> None:
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/auth/github/callback",
            params={
                "code": "test-code",
                "state": "invalid-state",
            },
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith(
        "?error=oauth_state_invalid&purpose=identity"
    )

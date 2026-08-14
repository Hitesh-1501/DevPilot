import httpx

from app.core.config import settings
from app.core.exceptions import AppException


GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"


class GitHubOAuthService:
    """Handle communication with GitHub OAuth APIs."""

    async def exchange_code_for_token(
        self,
        code: str,
    ) -> str:
        """Exchange a GitHub authorization code for an access token."""

        if not code:
            raise AppException(
                message="GitHub authorization code is required.",
                status_code=400,
                code="GITHUB_CODE_MISSING",
            )

        payload = {
            "client_id": settings.GITHUB_CLIENT_ID,
            "client_secret": settings.GITHUB_CLIENT_SECRET,
            "code": code,
            "redirect_uri": settings.GITHUB_REDIRECT_URI,
        }

        headers = {
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
            ) as client:
                response = await client.post(
                    GITHUB_TOKEN_URL,
                    data=payload,
                    headers=headers,
                )

        except httpx.RequestError as exc:
            raise AppException(
                message="Unable to communicate with GitHub.",
                status_code=502,
                code="GITHUB_CONNECTION_ERROR",
            ) from exc

        if response.status_code != 200:
            raise AppException(
                message="GitHub token exchange failed.",
                status_code=502,
                code="GITHUB_TOKEN_EXCHANGE_ERROR",
            )

        data = response.json()

        access_token = data.get("access_token")

        if not access_token:
            raise AppException(
                message="GitHub did not return an access token.",
                status_code=502,
                code="GITHUB_ACCESS_TOKEN_MISSING",
            )

        return access_token
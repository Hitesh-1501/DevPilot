import httpx
from dataclasses import dataclass

from app.core.config import settings
from app.core.exceptions import AppException
from app.schemas.github import GitHubUser


GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"


@dataclass(frozen=True)
class GitHubOAuthToken:
    access_token: str
    granted_scopes: list[str]


class GitHubOAuthService:
    """Handle communication with GitHub OAuth APIs."""

    async def exchange_code_for_token(
        self,
        code: str,
    ) -> GitHubOAuthToken:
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

        raw_scope = data.get("scope")
        scopes = [item.strip() for item in str(raw_scope or "").replace(",", " ").split() if item.strip()]
        return GitHubOAuthToken(access_token=access_token, granted_scopes=sorted(set(scopes)))
    

    async def get_github_user(
    self,
    access_token: str,
    ) -> GitHubUser:
        """Retrieve the authenticated GitHub user."""

        if not access_token:
            raise AppException(
                message="GitHub access token is required.",
                status_code=400,
                code="GITHUB_ACCESS_TOKEN_MISSING",
            )

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
            ) as client:
                response = await client.get(
                    GITHUB_USER_URL,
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
                message="Failed to retrieve GitHub user.",
                status_code=502,
                code="GITHUB_USER_API_ERROR",
            )

        try:
            return GitHubUser.model_validate(response.json())
        except Exception as exc:
            raise AppException(
                message="Invalid GitHub user response.",
                status_code=502,
                code="GITHUB_USER_RESPONSE_ERROR",
            ) from exc

    async def get_primary_github_email(
    self,
    access_token: str,
    ) -> str | None:
        """Retrieve the primary verified GitHub email."""

        if not access_token:
            raise AppException(
                message="GitHub access token is required.",
                status_code=400,
                code="GITHUB_ACCESS_TOKEN_MISSING",
            )

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
            ) as client:
                response = await client.get(
                    GITHUB_EMAILS_URL,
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
                message="Failed to retrieve GitHub email.",
                status_code=502,
                code="GITHUB_EMAIL_API_ERROR",
            )

        emails = response.json()

        for email_data in emails:
            if (
                email_data.get("primary") is True
                and email_data.get("verified") is True
            ):
                return email_data.get("email")

        return None

import secrets
from urllib.parse import urlencode

from app.core.config import settings


GITHUB_AUTHORIZE_URL = (
    "https://github.com/login/oauth/authorize"
)


def generate_oauth_state() -> str:
    """Generate a secure random OAuth state value."""

    return secrets.token_urlsafe(32)


def build_github_authorization_url(
    state: str,
) -> str:
    """Build the GitHub OAuth authorization URL."""

    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
        "scope": settings.GITHUB_OAUTH_SCOPES,
        "state": state,
    }

    return f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"
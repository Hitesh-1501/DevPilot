import secrets
from urllib.parse import urlencode

from app.core.config import settings
from app.core.exceptions import AuthenticationError


GITHUB_AUTHORIZE_URL = (
    "https://github.com/login/oauth/authorize"
)


def generate_oauth_state() -> str:
    """Generate a secure random OAuth state value."""

    return secrets.token_urlsafe(32)


def build_github_authorization_url(
    state: str,
    *,
    scopes: str | None = None,
) -> str:
    """Build the GitHub OAuth authorization URL."""

    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
        "scope": scopes or settings.GITHUB_OAUTH_SCOPES,
        "state": state,
    }

    return f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"


def validate_oauth_state(
    expected_state: str,
    received_state: str,
) -> None:
    """Validate the OAuth state value."""

    if not expected_state or expected_state != received_state:
        raise AuthenticationError(
            "Invalid OAuth state."
        )

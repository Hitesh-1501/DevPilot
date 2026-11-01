from datetime import datetime

from pydantic import BaseModel, Field


class AuthTokenResponse(BaseModel):
    """Authentication tokens returned to the client."""

    access_token: str = Field(
        ...,
        description="Short-lived JWT access token.",
    )

    refresh_token: str = Field(
        ...,
        description="Long-lived refresh token.",
    )

    token_type: str = Field(
        default="bearer",
        description="Authentication scheme used for the access token.",
    )
    expires_in: int = Field(
        ...,
        gt=0,
        description="Access token lifetime in seconds.",
    )

class RefreshTokenRequest(BaseModel):
    """Request body used to refresh an access token."""

    refresh_token: str = Field(
        ...,
        min_length=1,
        description="Refresh token associated with the user session.",
    )

class MessageResponse(BaseModel):
    """Generic API message response."""

    message: str

class GitHubOAuthExchangeRequest(BaseModel):
    """Request payload for exchanging a GitHub OAuth handoff code."""

    code: str


class GitHubPrivateAuthorizationResponse(BaseModel):
    authorization_url: str


class GitHubConnectionStatusResponse(BaseModel):
    connected: bool
    github_username: str | None = None
    private_access_status: str
    granted_scopes: list[str] = Field(default_factory=list)
    last_access_verified_at: datetime | None = None
    last_sync_completed_at: datetime | None = None
    last_sync_status: str | None = None
    last_sync_error_category: str | None = None

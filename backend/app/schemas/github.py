from pydantic import BaseModel


class GitHubOAuthCallback(BaseModel):
    """GitHub OAuth callback parameters."""

    code: str
    state: str


class GitHubUser(BaseModel):
    """Authenticated GitHub user information."""

    id: int
    login: str
    name: str | None = None
    email: str | None = None
    avatar_url: str | None = None
    html_url: str
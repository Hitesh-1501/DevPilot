from pydantic import BaseModel


class GitHubOAuthCallback(BaseModel):
    """GitHub OAuth callback parameters."""

    code: str
    state: str
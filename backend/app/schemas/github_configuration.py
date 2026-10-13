from __future__ import annotations
import uuid

from pydantic import BaseModel, Field


class GitHubConfigurationResponse(BaseModel):
    repository_owner: str
    repository_name: str
    configured_branch: str | None = None

    ai_analysis_enabled: bool
    automatic_issue_analysis_enabled: bool
    draft_pull_requests_enabled: bool
    workflow_notifications_enabled: bool



class GitHubRepositoryPermissionsResponse(BaseModel):
    repository_id: uuid.UUID
    permissions: dict[str, bool]



class ConfigurationValidationRequest(BaseModel):
    repository_id: uuid.UUID
    configured_branch: str = Field(min_length=1)
    draft_pull_requests_enabled: bool = False

class ConfigurationValidationResponse(BaseModel):
    valid: bool
    repository_id: uuid.UUID
    configured_branch: str
    permissions: dict[str, bool]
    errors: list[str]


class ConfigurationSaveRequest(BaseModel):
    repository_id: uuid.UUID
    configured_branch: str = Field(min_length=1)
    ai_analysis_enabled: bool
    automatic_issue_analysis_enabled: bool
    draft_pull_requests_enabled: bool
    workflow_notifications_enabled: bool = True

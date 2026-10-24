from __future__ import annotations

import uuid
from datetime import date as Date
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DashboardRepository(BaseModel):
    id: uuid.UUID
    full_name: str
    description: str | None
    visibility: str
    default_branch: str
    language: str | None
    updated_at: datetime


class DashboardIssue(BaseModel):
    repository_id: uuid.UUID
    repository_full_name: str
    number: int
    title: str
    state: str
    updated_at: datetime


class WorkflowSummary(BaseModel):
    id: uuid.UUID
    repository_id: uuid.UUID
    repository_full_name: str
    issue_number: int
    issue_title: str
    plan_id: uuid.UUID
    status: str
    current_stage: str | None
    task_count: int
    completed_tasks: int
    failed_tasks: int
    code_changes: int
    validation_status: str | None
    test_status: str | None
    review_findings: int | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


class DashboardResponse(BaseModel):
    repository_count: int
    issue_count: int
    open_issue_count: int
    closed_issue_count: int
    workflow_count: int
    workflow_status_counts: dict[str, int]
    recent_repositories: list[DashboardRepository]
    recent_issues: list[DashboardIssue]
    recent_workflows: list[WorkflowSummary]


class Pagination(BaseModel):
    page: int
    per_page: int
    total_count: int
    total_pages: int
    has_next: bool
    has_previous: bool


class ReportListResponse(BaseModel):
    runs: list[WorkflowSummary]
    status_counts: dict[str, int]
    successful_run_count: int
    terminal_run_count: int
    success_rate_percent: float | None
    failed_run_count: int
    average_duration_seconds: float | None
    last_updated_at: datetime | None
    stage_counts: dict[str, int]
    trend: list["ReportTrendPoint"]
    pagination: Pagination


class ReportTrendPoint(BaseModel):
    date: Date
    total: int
    successful: int


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    title: str
    message: str
    resource_url: str | None
    is_read: bool
    created_at: datetime
    read_at: datetime | None


class NotificationSummary(BaseModel):
    total: int
    unread: int
    failures: int
    approvals: int
    categories: dict[str, int]


class NotificationListResponse(BaseModel):
    notifications: list[NotificationResponse]
    unread_count: int
    summary: NotificationSummary
    pagination: Pagination


class SettingsRepository(BaseModel):
    id: uuid.UUID
    full_name: str
    default_branch: str
    configured_branch: str | None
    ai_analysis_enabled: bool | None
    automatic_issue_analysis_enabled: bool | None
    draft_pull_requests_enabled: bool | None
    workflow_notifications_enabled: bool | None


class SettingsResponse(BaseModel):
    github_connected: bool
    github_username: str | None
    github_avatar_url: str | None
    github_connected_at: datetime | None
    repositories: list[SettingsRepository]


class ProfileSectionMetadata(BaseModel):
    status: str
    scope: str
    message: str | None = None
    error_code: str | None = None


class ProfileIdentityAnalytics(BaseModel):
    metadata: ProfileSectionMetadata
    username: str | None = None
    name: str | None = None
    avatar_url: str | None = None
    profile_url: str | None = None
    public_repositories: int | None = None
    followers: int | None = None
    following: int | None = None


class ProfileContributionDay(BaseModel):
    date: Date
    count: int
    level: str


class ProfileContributionWeek(BaseModel):
    days: list[ProfileContributionDay]


class ProfileContributionAnalytics(BaseModel):
    metadata: ProfileSectionMetadata
    total: int | None = None
    starts_at: Date | None = None
    ends_at: Date | None = None
    weeks: list[ProfileContributionWeek] = Field(default_factory=list)


class ProfileRepositoryAnalytics(BaseModel):
    metadata: ProfileSectionMetadata
    owned_repository_count: int | None = None
    total_stars: int | None = None


class ProfileLanguageShare(BaseModel):
    name: str
    bytes: int
    percentage: float


class ProfileLanguageAnalytics(BaseModel):
    metadata: ProfileSectionMetadata
    total_bytes: int | None = None
    languages: list[ProfileLanguageShare] = Field(default_factory=list)


class ProfileActivityBucket(BaseModel):
    date: Date
    commits: int = 0
    pull_requests: int = 0
    issues: int = 0


class ProfileActivityAnalytics(BaseModel):
    metadata: ProfileSectionMetadata
    commit_metadata: ProfileSectionMetadata
    starts_at: Date | None = None
    ends_at: Date | None = None
    buckets: list[ProfileActivityBucket] = Field(default_factory=list)


class ProfileAnalyticsCacheMetadata(BaseModel):
    state: Literal["refreshed", "cached", "stale", "unavailable"] = "unavailable"
    fetched_at: datetime | None = None
    expires_at: datetime | None = None
    source: str = "github"
    message: str | None = None


class ProfileAnalyticsResponse(BaseModel):
    identity: ProfileIdentityAnalytics
    contributions: ProfileContributionAnalytics
    repositories: ProfileRepositoryAnalytics
    languages: ProfileLanguageAnalytics
    activity: ProfileActivityAnalytics
    cache: ProfileAnalyticsCacheMetadata = Field(default_factory=ProfileAnalyticsCacheMetadata)

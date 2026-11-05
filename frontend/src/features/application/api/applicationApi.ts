import { authenticatedClient } from "../../auth/api/authenticatedClient";

export interface WorkflowSummary {
  id: string;
  repository_id: string;
  repository_full_name: string;
  issue_number: number;
  issue_title: string;
  plan_id: string;
  status: string;
  current_stage: string | null;
  task_count: number;
  completed_tasks: number;
  failed_tasks: number;
  code_changes: number;
  validation_status: string | null;
  test_status: string | null;
  review_findings: number | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface DashboardData {
  repository_count: number;
  issue_count: number;
  open_issue_count: number;
  closed_issue_count: number;
  workflow_count: number;
  workflow_status_counts: Record<string, number>;
  recent_repositories: Array<{
    id: string; full_name: string; description: string | null; visibility: string;
    default_branch: string; language: string | null; updated_at: string;
  }>;
  recent_issues: Array<{
    repository_id: string; repository_full_name: string; number: number;
    title: string; state: string; updated_at: string;
  }>;
  recent_workflows: WorkflowSummary[];
}

export interface Pagination {
  page: number; per_page: number; total_count: number; total_pages: number;
  has_next: boolean; has_previous: boolean;
}

export interface ReportsResponse {
  runs: WorkflowSummary[];
  status_counts: Record<string, number>;
  successful_run_count: number;
  terminal_run_count: number;
  success_rate_percent: number | null;
  failed_run_count: number;
  average_duration_seconds: number | null;
  last_updated_at: string | null;
  stage_counts: Record<string, number>;
  trend: Array<{ date: string; total: number; successful: number }>;
  pagination: Pagination;
}

export interface WorkflowReportArtifact {
  id: string;
  workflow_id: string;
  repository_id: string;
  version: number;
  schema_version: number;
  evidence_digest: string;
  source_branch: string | null;
  source_revision: string | null;
  outcome: string;
  artifact: {
    pending_steps?: string[];
    provenance?: Array<{ kind: string; id: string }>;
  } & Record<string, unknown>;
  created_at: string;
}

export interface Notification {
  id: string;
  kind: string;
  title: string;
  message: string;
  resource_url: string | null;
  is_read: boolean;
  created_at: string;
  read_at: string | null;
}

export interface NotificationsResponse {
  notifications: Notification[];
  unread_count: number;
  summary: {
    total: number;
    unread: number;
    failures: number;
    approvals: number;
    categories: Record<string, number>;
  };
  pagination: Pagination;
}

export interface SettingsData {
  github_connected: boolean;
  github_username: string | null;
  github_avatar_url: string | null;
  github_connected_at: string | null;
  repositories: Array<{
    id: string; full_name: string; default_branch: string; configured_branch: string | null;
    ai_analysis_enabled: boolean | null; automatic_issue_analysis_enabled: boolean | null;
    draft_pull_requests_enabled: boolean | null;
    workflow_notifications_enabled: boolean | null;
  }>;
}

export interface ProfileSectionMetadata {
  status: "available" | "partial" | "unavailable";
  scope: string;
  message: string | null;
  error_code: string | null;
}

export interface ProfileAnalyticsData {
  identity: {
    metadata: ProfileSectionMetadata;
    username: string | null;
    name: string | null;
    avatar_url: string | null;
    profile_url: string | null;
    public_repositories: number | null;
    followers: number | null;
    following: number | null;
  };
  contributions: {
    metadata: ProfileSectionMetadata;
    total: number | null;
    starts_at: string | null;
    ends_at: string | null;
    weeks: Array<{ days: Array<{ date: string; count: number; level: string }> }>;
  };
  repositories: {
    metadata: ProfileSectionMetadata;
    owned_repository_count: number | null;
    total_stars: number | null;
  };
  languages: {
    metadata: ProfileSectionMetadata;
    total_bytes: number | null;
    languages: Array<{ name: string; bytes: number; percentage: number }>;
  };
  activity: {
    metadata: ProfileSectionMetadata;
    commit_metadata: ProfileSectionMetadata;
    starts_at: string | null;
    ends_at: string | null;
    buckets: Array<{ date: string; commits: number; pull_requests: number; issues: number }>;
  };
  cache: {
    state: "refreshed" | "cached" | "stale" | "unavailable";
    fetched_at: string | null;
    expires_at: string | null;
    source: string;
    message: string | null;
  };
}

export const getDashboard = async () =>
  (await authenticatedClient.get<DashboardData>("/dashboard")).data;

export const getProfileAnalytics = async (refresh = false) =>
  (await authenticatedClient.get<ProfileAnalyticsData>("/profile/analytics", {
    params: refresh ? { refresh: true } : undefined,
  })).data;

export const getReports = async (params: {
  status?: string; repository_id?: string; date_from?: string; date_to?: string;
  search?: string; sort_by?: "started" | "updated" | "status" | "issue";
  sort_direction?: "asc" | "desc";
  page?: number; per_page?: number;
}) => (await authenticatedClient.get<ReportsResponse>("/reports", { params })).data;

export const getWorkflowReportArtifact = async (runId: string) =>
  (await authenticatedClient.get<WorkflowReportArtifact>(`/reports/${runId}/artifact`)).data;

export const generateWorkflowReportArtifact = async (runId: string) =>
  (await authenticatedClient.post<WorkflowReportArtifact>(`/reports/${runId}/artifact`)).data;

export const getNotifications = async (params: {
  unread_only?: boolean; category?: "workflow" | "plan" | "publication";
  date_from?: string; date_to?: string; page?: number; per_page?: number;
} = {}) =>
  (await authenticatedClient.get<NotificationsResponse>("/notifications", { params })).data;

export const markNotificationRead = async (id: string) =>
  (await authenticatedClient.post<Notification>(`/notifications/${id}/read`)).data;

export const markAllNotificationsRead = async () => {
  await authenticatedClient.post("/notifications/read-all");
};

export const getSettings = async () =>
  (await authenticatedClient.get<SettingsData>("/settings")).data;

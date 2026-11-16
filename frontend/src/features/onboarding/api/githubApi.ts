import { authenticatedClient } from "../../auth/api/authenticatedClient";
import { getApiErrorCode } from "../../../api/errorMessage";

export interface GitHubRepositoryPermissions {
  admin?: boolean;
  maintain?: boolean;
  push?: boolean;
  triage?: boolean;
  pull?: boolean;
}

export interface GitHubConnectionStatus {
  connected: boolean;
  github_username?: string | null;
  private_access_status: string;
  granted_scopes: string[];
  last_access_verified_at?: string | null;
  last_sync_completed_at?: string | null;
  last_sync_status?: string | null;
  last_sync_error_category?: string | null;
}

export const startPrivateRepositoryAuthorization = async (): Promise<void> => {
  const { data } = await authenticatedClient.post<{ authorization_url: string }>(
    "/auth/github/private",
  );
  window.location.assign(data.authorization_url);
};

export const getGitHubConnectionStatus = async (): Promise<GitHubConnectionStatus> => {
  const { data } = await authenticatedClient.get<GitHubConnectionStatus>(
    "/auth/github/connection",
  );
  return data;
};

export interface GitHubRepository {
  id: string;
  github_id: number;
  name: string;
  full_name?: string;
  description?: string | null;
  owner: string;
  visibility: "Private" | "Public" | string;
  default_branch?: string;
  html_url?: string;
  language?: string | null;
  github_updated_at?: string | null;
  availability_status?: "available" | "unavailable" | string;
  last_access_verified_at?: string | null;
  unavailable_at?: string | null;
  permissions?: GitHubRepositoryPermissions;
}

export interface RepositoryPagination {
  page?: number;
  per_page?: number;
  total_count?: number;
  total_pages?: number;
  has_next: boolean;
  has_previous: boolean;
  next?: string | null;
  previous?: string | null;
  first?: string | null;
  last?: string | null;
}

export interface RepositoriesResponse {
  repositories: GitHubRepository[];
  pagination: RepositoryPagination;
}

export interface GitHubBranch {
  name: string;
  commit?: { sha?: string; url?: string };
  protected?: boolean;
}

export interface BranchesResponse {
  repository_id: string;
  branches: GitHubBranch[];
  pagination: RepositoryPagination;
}

export interface RepositoryPermissionsResponse {
  repository_id: string;
  permissions: {
    read_repository_code: boolean;
    read_issues: boolean;
    read_pull_requests: boolean;
    read_branches: boolean;
    create_draft_pull_requests: boolean;
  };
}

export interface ConfigurationRequest {
  repository_id: string;
  configured_branch: string;
  ai_analysis_enabled: boolean;
  automatic_issue_analysis_enabled: boolean;
  draft_pull_requests_enabled: boolean;
  workflow_notifications_enabled: boolean;
}

export interface ConfigurationValidationResponse {
  valid: boolean;
  repository_id: string;
  configured_branch: string;
  permissions: Record<string, boolean>;
  errors: string[];
}

export interface GitHubConfigurationResponse {
  repository_owner: string;
  repository_name: string;
  configured_branch?: string | null;
  ai_analysis_enabled: boolean;
  automatic_issue_analysis_enabled: boolean;
  draft_pull_requests_enabled: boolean;
  workflow_notifications_enabled: boolean;
}

export interface RepositorySyncSummary {
  synced_count: number;
  pages_fetched: number;
  status: "complete" | "partial" | string;
  complete: boolean;
  next_page?: number | null;
  unavailable_count: number;
  completed_at: string;
}

export const syncRepositories = async (startPage = 1): Promise<RepositorySyncSummary> => {
  const { data } = await authenticatedClient.post<RepositorySyncSummary>(
    "/github/repositories/sync",
    undefined,
    { params: { start_page: startPage } },
  );
  return data;
};

export const getRepositories = async (
  page = 1,
  perPage = 100,
  search?: string,
  filters?: { visibility?: string; language?: string },
  request?: { signal?: AbortSignal; timeout?: number },
): Promise<RepositoriesResponse> => {
  const { data } = await authenticatedClient.get<RepositoriesResponse>(
    "/github/repositories",
    {
      params: { page, per_page: perPage, search: search || undefined, visibility: filters?.visibility, language: filters?.language },
      signal: request?.signal,
      timeout: request?.timeout,
    },
  );
  return data;
};

export const getRepository = async (
  repositoryId: string,
): Promise<GitHubRepository> => {
  const { data } = await authenticatedClient.get<GitHubRepository>(
    `/github/repositories/${repositoryId}`,
  );
  return data;
};

export const getAllStoredRepositories = async (
  search?: string,
  request?: { signal?: AbortSignal; timeout?: number },
): Promise<GitHubRepository[]> => {
  const repositories: GitHubRepository[] = [];
  let page = 1;

  while (true) {
    const response = await getRepositories(page, 100, search, undefined, request);
    repositories.push(...response.repositories);
    if (!response.pagination?.has_next) break;
    page += 1;
  }

  return repositories;
};

export const getAllRepositories = async (): Promise<GitHubRepository[]> => {
  // Read-only compatibility alias. GitHub synchronization is an explicit
  // user action and must never be hidden inside a page-entry read.
  return getAllStoredRepositories();
};

export const getRepositoryBranches = async (
  repositoryId: string,
  page = 1,
  perPage = 100,
): Promise<BranchesResponse> => {
  const { data } = await authenticatedClient.get<BranchesResponse>(
    `/github/repositories/${repositoryId}/branches`,
    { params: { page, per_page: perPage } },
  );
  return data;
};

export const getAllRepositoryBranches = async (
  repositoryId: string,
): Promise<GitHubBranch[]> => {
  const branches: GitHubBranch[] = [];
  let page = 1;

  while (true) {
    const response = await getRepositoryBranches(repositoryId, page, 100);
    branches.push(...response.branches);

    if (!response.pagination?.has_next) break;
    page += 1;
  }

  return branches;
};

export const getRepositoryPermissions = async (
  repositoryId: string,
): Promise<RepositoryPermissionsResponse> => {
  const { data } =
    await authenticatedClient.get<RepositoryPermissionsResponse>(
      `/github/repositories/${repositoryId}/permissions`,
    );
  return data;
};

export const getRepositoryConfiguration = async (
  repositoryId: string,
): Promise<GitHubConfigurationResponse | null> => {
  try {
    const { data } =
      await authenticatedClient.get<GitHubConfigurationResponse>(
        `/github/repositories/${repositoryId}/configuration`,
      );
    return data;
  } catch (error) {
    // A repository selected during first-time onboarding has no saved
    // configuration yet. Preserve every other error (ownership, session,
    // connectivity, and backend failures) for the page to report.
    if (getApiErrorCode(error) === "CONFIGURATION_NOT_FOUND") return null;
    throw error;
  }
};

export const validateRepositoryConfiguration = async (
  repositoryId: string,
  request: ConfigurationRequest,
): Promise<ConfigurationValidationResponse> => {
  const { data } =
    await authenticatedClient.post<ConfigurationValidationResponse>(
      `/github/repositories/${repositoryId}/configuration/validate`,
      request,
    );
  return data;
};

export const saveRepositoryConfiguration = async (
  repositoryId: string,
  request: ConfigurationRequest,
): Promise<GitHubConfigurationResponse> => {
  const { data } =
    await authenticatedClient.post<GitHubConfigurationResponse>(
      `/github/repositories/${repositoryId}/configuration`,
      request,
    );
  return data;
};

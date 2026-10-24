import { authenticatedClient } from "../../auth/api/authenticatedClient";

export interface GitHubRepositoryPermissions {
  admin?: boolean;
  maintain?: boolean;
  push?: boolean;
  triage?: boolean;
  pull?: boolean;
}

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
}

export const syncRepositories = async (): Promise<RepositorySyncSummary> => {
  const { data } = await authenticatedClient.post<RepositorySyncSummary>(
    "/github/repositories/sync",
  );
  return data;
};

export const getRepositories = async (
  page = 1,
  perPage = 100,
  search?: string,
  filters?: { visibility?: string; language?: string },
): Promise<RepositoriesResponse> => {
  const { data } = await authenticatedClient.get<RepositoriesResponse>(
    "/github/repositories",
    { params: { page, per_page: perPage, search: search || undefined, visibility: filters?.visibility, language: filters?.language } },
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
): Promise<GitHubRepository[]> => {
  const repositories: GitHubRepository[] = [];
  let page = 1;

  while (true) {
    const response = await getRepositories(page, 100, search);
    repositories.push(...response.repositories);
    if (!response.pagination?.has_next) break;
    page += 1;
  }

  return repositories;
};

export const getAllRepositories = async (): Promise<GitHubRepository[]> => {
  // Repositories are stored locally and only refreshed from GitHub via
  // an explicit sync — this brings in anything new before reading the
  // (fast, rate-limit-free) local list below.
  await syncRepositories();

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
): Promise<GitHubConfigurationResponse> => {
  const { data } =
    await authenticatedClient.get<GitHubConfigurationResponse>(
      `/github/repositories/${repositoryId}/configuration`,
    );
  return data;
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

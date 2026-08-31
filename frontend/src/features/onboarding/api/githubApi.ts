import { authenticatedClient } from "../../auth/api/authenticatedClient";

export interface GitHubRepositoryPermissions {
  admin?: boolean; maintain?: boolean; push?: boolean; triage?: boolean; pull?: boolean;
}
export interface GitHubRepository {
  id: number; name: string; full_name?: string; description?: string | null;
  private?: boolean; default_branch?: string; html_url?: string;
  permissions?: GitHubRepositoryPermissions; owner?: { login?: string; avatar_url?: string };
}
export interface RepositoryPagination { has_next: boolean; has_previous: boolean; next?: string | null; previous?: string | null; first?: string | null; last?: string | null; }
export interface RepositoriesResponse { repositories: GitHubRepository[]; pagination: RepositoryPagination; }
export const getRepositories = async (page = 1, perPage = 100): Promise<RepositoriesResponse> => {
  const { data } = await authenticatedClient.get<RepositoriesResponse>("/github/repositories", { params: { page, per_page: perPage } });
  return data;
};
export const getAllRepositories = async (): Promise<GitHubRepository[]> => {
  const repositories: GitHubRepository[] = []; let page = 1;
  while (true) { const response = await getRepositories(page, 100); repositories.push(...response.repositories); if (!response.pagination?.has_next) break; page += 1; }
  return repositories;
};

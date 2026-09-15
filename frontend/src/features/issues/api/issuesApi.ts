import { authenticatedClient } from "../../auth/api/authenticatedClient";

export type IssueState = "open" | "closed" | "all";

export interface Issue {
  id: string;
  repository_id: string;
  github_id: number;
  number: number;
  title: string;
  body: string | null;
  state: string;
  html_url: string;
  labels: string[];
  author_login: string | null;
  assignee_login: string | null;
  comments_count: number;
  github_created_at: string | null;
  github_updated_at: string | null;
  closed_at: string | null;
  synced_at: string;
}

export interface IssuePaginationMeta {
  page: number;
  per_page: number;
  total_count: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

export interface IssueListResponse {
  issues: Issue[];
  pagination: IssuePaginationMeta;
}

export interface IssueSyncSummary {
  synced_count: number;
  pages_fetched: number;
}

export interface IssueComment {
  id: number;
  body: string | null;
  author_login: string | null;
  html_url: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface IssueCommentListResponse {
  comments: IssueComment[];
  pagination: { has_next: boolean; has_previous: boolean };
}

export const listIssues = async (
  repositoryId: string,
  params: {
    state?: IssueState;
    search?: string;
    page?: number;
    per_page?: number;
  } = {},
): Promise<IssueListResponse> => {
  const { data } = await authenticatedClient.get<IssueListResponse>(
    `/github/repositories/${repositoryId}/issues`,
    { params },
  );
  return data;
};

export const getIssue = async (
  repositoryId: string,
  issueNumber: number,
): Promise<Issue> => {
  const { data } = await authenticatedClient.get<Issue>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}`,
  );
  return data;
};

export const syncIssues = async (
  repositoryId: string,
): Promise<IssueSyncSummary> => {
  const { data } = await authenticatedClient.post<IssueSyncSummary>(
    `/github/repositories/${repositoryId}/issues/sync`,
  );
  return data;
};

export const listIssueComments = async (
  repositoryId: string,
  issueNumber: number,
): Promise<IssueCommentListResponse> => {
  const { data } = await authenticatedClient.get<IssueCommentListResponse>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/comments`,
  );
  return data;
};

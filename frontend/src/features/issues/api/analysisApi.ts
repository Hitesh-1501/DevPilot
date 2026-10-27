import { authenticatedClient } from "../../auth/api/authenticatedClient";

export type AnalysisStatus = "pending" | "in_progress" | "completed" | "failed";
export type IssueSeverity = "low" | "medium" | "high" | "critical";

export interface IssueAnalysis {
  id: string;
  issue_id: string;
  status: AnalysisStatus;
  model_used: string;
  source_branch: string | null;
  source_revision: string | null;
  problem_summary: string | null;
  possible_cause: string | null;
  severity: IssueSeverity | null;
  affected_areas: string[];
  recommendations: string[];
  confidence: number | null;
  error_message: string | null;
  created_at: string;
}

export interface IssueAnalysisListResponse {
  analyses: IssueAnalysis[];
}

export const analyzeIssue = async (
  repositoryId: string,
  issueNumber: number,
): Promise<IssueAnalysis> => {
  const { data } = await authenticatedClient.post<IssueAnalysis>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/analyze`,
    null,
    { timeout: 70000 },
  );
  return data;
};

export const getLatestAnalysis = async (
  repositoryId: string,
  issueNumber: number,
): Promise<IssueAnalysis | null> => {
  try {
    const { data } = await authenticatedClient.get<IssueAnalysis>(
      `/github/repositories/${repositoryId}/issues/${issueNumber}/analysis`,
    );
    return data;
  } catch (error: any) {
    if (error?.response?.status === 404 && error?.response?.data?.error?.code === "ISSUE_ANALYSIS_NOT_FOUND") return null;
    throw error;
  }
};

export const listAnalyses = async (
  repositoryId: string,
  issueNumber: number,
): Promise<IssueAnalysis[]> => {
  const { data } = await authenticatedClient.get<IssueAnalysisListResponse>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/analyses`,
  );
  return data.analyses;
};

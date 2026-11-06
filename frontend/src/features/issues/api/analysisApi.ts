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
  private_ai_authorization_id: string | null;
  problem_summary: string | null;
  possible_cause: string | null;
  severity: IssueSeverity | null;
  affected_areas: string[];
  recommendations: string[];
  confidence: number | null;
  error_message: string | null;
  reusable_knowledge: Array<{
    knowledge_id?: string;
    issue_number?: number | null;
    issue_title?: string;
    score?: number;
    evidence_digest?: string;
  }>;
  created_at: string;
}

export interface IssueAnalysisListResponse {
  analyses: IssueAnalysis[];
}

export interface PrivateAIDataAuthorization {
  authorization_id: string | null;
  required: boolean;
  accepted: boolean;
  provider_identifier: string;
  external_provider: boolean;
  data_categories: string[];
  repository_visibility: string;
  accepted_at: string | null;
}

export const getPrivateAIDataAuthorization = async (
  repositoryId: string,
): Promise<PrivateAIDataAuthorization> => {
  const { data } = await authenticatedClient.get<PrivateAIDataAuthorization>(
    `/github/repositories/${repositoryId}/ai-disclosure`,
  );
  return data;
};

export const acceptPrivateAIDataAuthorization = async (
  repositoryId: string,
): Promise<PrivateAIDataAuthorization> => {
  const { data } = await authenticatedClient.post<PrivateAIDataAuthorization>(
    `/github/repositories/${repositoryId}/ai-disclosure`,
    { accepted: true },
  );
  return data;
};

export const analyzeIssue = async (
  repositoryId: string,
  issueNumber: number,
  privateAIAuthorizationId: string | null = null,
  reusableKnowledgeIds: string[] = [],
): Promise<IssueAnalysis> => {
  const { data } = await authenticatedClient.post<IssueAnalysis>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/analyze`,
    {
      private_ai_authorization_id: privateAIAuthorizationId,
      reusable_knowledge_ids: reusableKnowledgeIds,
    },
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

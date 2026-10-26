import { authenticatedClient } from "../../auth/api/authenticatedClient";

export type EngineeringPlanStatus = "pending" | "in_progress" | "completed" | "failed";
export type PlanApprovalStatus = "awaiting_approval" | "approved" | "rejected";
export type TaskType =
  | "backend"
  | "frontend"
  | "database"
  | "testing"
  | "documentation"
  | "devops"
  | "other";
export type TaskPriority = "low" | "medium" | "high" | "critical";
export type TaskComplexity = "small" | "medium" | "large" | "x_large";

export interface EngineeringTask {
  id: string;
  title: string;
  description: string;
  type: TaskType;
  priority: TaskPriority;
  dependencies: string[];
  estimated_complexity: TaskComplexity;
  proposed_files: string[];
}

export interface ProposedPlanFile {
  path: string;
  provenance: "ai_suggestion";
  rationale: string;
  action?: "create" | "modify" | "delete" | null;
  relevance?: "low" | "medium" | "high" | null;
  resolution_status?: "unverified" | "exact" | "unique_basename" | "ambiguous" | "missing" | "invalid" | "unavailable" | "absent_create";
  requested_path?: string | null;
  resolution_matches?: string[];
}

export interface EngineeringPlan {
  id: string;
  issue_id: string;
  analysis_id: string;
  status: EngineeringPlanStatus;
  approval_status: PlanApprovalStatus;
  model_used: string;
  source_branch: string | null;
  source_revision: string | null;
  summary: string | null;
  approach: string | null;
  tasks: EngineeringTask[];
  testing_strategy: string[];
  review_details: {
    business_impact: string;
    implementation_risk: "low" | "medium" | "high" | "unknown";
    risk_rationale: string;
    rollback_plan: string;
    required_files: ProposedPlanFile[];
    estimated_effort: string;
  } | null;
  error_message: string | null;
  created_at: string;
}

export interface EngineeringPlanListResponse {
  plans: EngineeringPlan[];
}

export const generateEngineeringPlan = async (
  repositoryId: string,
  issueNumber: number,
  analysisId?: string,
  regenerate = false,
): Promise<EngineeringPlan> => {
  const { data } = await authenticatedClient.post<EngineeringPlan>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/engineering-plan`,
    null,
    { params: { ...(analysisId ? { analysis_id: analysisId } : {}), regenerate }, timeout: 60000 },
  );
  return data;
};

export const getLatestEngineeringPlan = async (
  repositoryId: string,
  issueNumber: number,
): Promise<EngineeringPlan | null> => {
  try {
    const { data } = await authenticatedClient.get<EngineeringPlan>(
      `/github/repositories/${repositoryId}/issues/${issueNumber}/engineering-plan`,
    );
    return data;
  } catch (error: any) {
    if (error?.response?.status === 404 && error?.response?.data?.error?.code === "ENGINEERING_PLAN_NOT_FOUND") return null;
    throw error;
  }
};

export const listEngineeringPlans = async (
  repositoryId: string,
  issueNumber: number,
): Promise<EngineeringPlan[]> => {
  const { data } = await authenticatedClient.get<EngineeringPlanListResponse>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/engineering-plans`,
  );
  return data.plans;
};

export const approveEngineeringPlan = async (
  repositoryId: string,
  issueNumber: number,
  planId: string,
): Promise<EngineeringPlan> => {
  const { data } = await authenticatedClient.post<EngineeringPlan>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}` +
      `/engineering-plan/${planId}/approve`,
  );
  return data;
};

export const rejectEngineeringPlan = async (
  repositoryId: string,
  issueNumber: number,
  planId: string,
): Promise<EngineeringPlan> => {
  const { data } = await authenticatedClient.post<EngineeringPlan>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}` +
      `/engineering-plan/${planId}/reject`,
  );
  return data;
};

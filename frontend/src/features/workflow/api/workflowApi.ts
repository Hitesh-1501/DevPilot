import { authenticatedClient } from "../../auth/api/authenticatedClient";

export type WorkflowStatus =
  | "pending"
  | "running"
  | "ready_for_execution"
  | "failed"
  | "cancelled";
export type StageStatus = "pending" | "running" | "completed" | "failed";

export interface WorkflowStage {
  key: string;
  label: string;
  agent: string;
  status: StageStatus;
  started_at: string | null;
  finished_at: string | null;
}

export interface FileModification {
  path: string;
  action: "modify" | "create" | "delete";
  explanation: string;
  new_content?: string | null;
  patch?: string | null;
  original_content?: string | null;
}

export interface CodeChange {
  task_id: string;
  summary: string;
  files: FileModification[];
  risk_notes?: string | null;
  dependencies_added?: string[];
}

export interface WorkflowTask {
  id: string;
  title: string;
  description: string;
  type: string;
  priority: string;
  dependencies: string[];
  estimated_complexity: string;
  related_files: string[];
  related_files_verified: boolean;
  expected_outcome: string;
  status: "pending" | "ready" | "in_progress" | "completed" | "failed";
  order: number;
  agent: string;
  branch?: string | null;
  code_change?: CodeChange | null;
}


export interface WorkflowEvent {
  sequence: number;
  stage: string;
  agent: string;
  status: string;
  message: string;
  created_at: string;
}

export type FileRelevance = "high" | "medium" | "low";

export interface RelevantFile {
  path: string;
  relevance: FileRelevance;
  role: string;
  reason: string;
  confidence: number;
}

export interface FileRelationship {
  source: string;
  target: string;
  kind: string;
  description: string;
}

export interface RepositoryUnderstanding {
  summary: string;
  languages: Record<string, number>;
  frameworks: string[];
  modules: Record<string, number>;
  key_files: string[];
  total_files: number;
  truncated: boolean;
  degraded: boolean;
  /** "ai" = files were read and analysed; "heuristic" = structure only. */
  analysis_mode: "ai" | "heuristic";
  fallback_reason: string | null;
  model_used: string | null;
  relevant_files: RelevantFile[];
  relationships: FileRelationship[];
  affected_areas: string[];
  confidence: number | null;
  files_read: number;
  content_chars_sent: number;
}

export interface WorkflowRun {
  id: string;
  repository_id: string;
  repository_full_name: string;
  issue_id: string;
  issue_number: number;
  issue_title: string;
  plan_id: string;
  status: WorkflowStatus;
  current_stage: string | null;
  current_task_id: string | null;
  stages: WorkflowStage[];
  tasks: WorkflowTask[];
  repository_understanding: RepositoryUnderstanding | null;
  errors: string[];
  events: WorkflowEvent[];
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export const startWorkflow = async (
  repositoryId: string,
  issueNumber: number,
  planId?: string,
): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>("/workflows", {
    repository_id: repositoryId,
    issue_number: issueNumber,
    plan_id: planId ?? null,
  });
  return data;
};

export const getWorkflow = async (runId: string): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.get<WorkflowRun>(`/workflows/${runId}`);
  return data;
};

export const listWorkflows = async (
  repositoryId?: string,
  issueNumber?: number,
): Promise<WorkflowRun[]> => {
  const { data } = await authenticatedClient.get<{ runs: WorkflowRun[] }>("/workflows", {
    params: { repository_id: repositoryId, issue_number: issueNumber },
  });
  return data.runs;
};

export const cancelWorkflow = async (runId: string): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>(`/workflows/${runId}/cancel`);
  return data;
};

export const executeWorkflowTask = async (
  runId: string,
  taskId: string,
): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>(
    `/workflows/${runId}/tasks/${taskId}/execute`,
  );
  return data;
};


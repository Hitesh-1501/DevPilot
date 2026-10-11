import { authenticatedClient } from "../../auth/api/authenticatedClient";

export type WorkflowStatus =
  | "pending"
  | "running"
  | "ready_for_execution"
  | "failed"
  | "completed"
  | "cancelled";
export type StageStatus = "pending" | "running" | "completed" | "failed" | "skipped";

export interface WorkflowStage {
  key: string;
  label: string;
  agent: string;
  status: StageStatus;
  started_at: string | null;
  finished_at: string | null;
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
  branch: WorkflowBranch | null;
  code_change: CodeChange | null;
}

export interface WorkflowBranch {
  name: string;
  status: "created_remote" | "existing_remote" | "legacy_unverified";
  created: boolean;
  verified?: boolean;
  base_branch?: string;
  base_sha?: string;
  head_sha?: string;
}

export interface FileChange {
  path: string;
  action: "create" | "modify" | "delete";
  explanation: string;
  new_content: string | null;
  original_content: string | null;
  patch: string | null;
}

export interface CodeChange {
  task_id: string;
  summary: string;
  files: FileChange[];
  risk_notes: string | null;
  dependencies_added: string[];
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

export interface PostChangeResult {
  status: "completed" | "failed";
  error: string | null;
  impact: null | {
    modified_modules: string[];
    affected_components: Array<{
      component: string;
      changed_path: string;
      evidence_path: string;
      relationship: string;
    }>;
    dependency_changes: Array<{
      manifest: string;
      dependency: string;
      action: "added" | "removed" | "changed";
      before: string | null;
      after: string | null;
    }>;
    warnings: string[];
  };
  testing: null | {
    status: "not_run" | "passed" | "failed";
    summary: string;
    recommended_tests: string[];
    commands: Array<{
      command: string;
      status: "passed" | "failed" | "timed_out";
      exit_code: number | null;
      duration_ms: number;
      output: string;
    }>;
    coverage_percent: number | null;
    coverage_tool: string | null;
    regression_status: "not_run" | "passed" | "failed";
    execution_environment: string;
  };
  review: null | {
    summary: string;
    findings: Array<{
      category: "security" | "performance" | "maintainability";
      severity: "low" | "medium" | "high" | "critical";
      title: string;
      description: string;
      path: string;
      recommendation: string;
    }>;
    maintainability_score: number;
    maintainability_rationale: string;
    analysis_mode: "ai" | "mock";
    model_used: string;
    limitations: string[];
  };
  documentation: null | {
    pr_title: string;
    pr_description: string;
    changelog: string;
    model_used: string;
    publication_status: "preview_only";
  };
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
  post_change: PostChangeResult | null;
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

export const executeWorkflowTask = async (runId: string, taskId: string): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>(
    `/workflows/${runId}/tasks/${encodeURIComponent(taskId)}/execute`,
    undefined,
    { timeout: 70_000 },
  );
  return data;
};

export const runPostChangeAgents = async (runId: string): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>(
    `/workflows/${runId}/post-change`,
    undefined,
    { timeout: 100_000 },
  );
  return data;
};

import { authenticatedClient } from "../../auth/api/authenticatedClient";
import type { EngineeringPlan } from "../../issues/api/engineeringPlanApi";

export type WorkflowStatus =
  | "pending"
  | "running"
  | "ready_for_execution"
  | "coding_complete"
  | "validation_failed"
  | "awaiting_publication"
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
  authorized_create_files: string[];
  scope_resolutions?: Array<{
    requested_path: string;
    status: "exact" | "unique_basename" | "ambiguous" | "missing" | "invalid" | "unavailable";
    resolved_path?: string | null;
    matches: string[];
  }>;
  expected_outcome: string;
  status: "pending" | "ready" | "in_progress" | "completed" | "failed";
  order: number;
  agent: string;
  branch: WorkflowBranch | null;
  code_change: CodeChange | null;
  findings_artifact?: { task_id: string; plan_id: string; source_revision: string; status: "review_required" | "reviewed"; findings: Array<{ path: string; observation: string; provenance: string }>; limitations: string; reviewed_at: string | null } | null;
  verification?: {
    proposal?: string;
    patch?: string;
    implementation_acceptance?: string;
    tests?: string;
    human_review?: string;
    source_revision?: string;
    task_snapshot_sha256?: string;
    model_used?: string;
    validated_files?: string[];
    validation_warnings?: string[];
    proposal_sha256?: string;
    test_proposal_verification?: "verified" | "failed" | "not_run";
    test_workspace_digest?: string | null;
    test_source_revision?: string | null;
  } | null;
  diagnostic?: {
    code: string; message: string; phase: string; retryable: boolean; blocked: boolean;
    next_action?: string;
    path_resolution?: { requested_path: string; status: string; resolved_path?: string | null; matches: string[] };
  } | null;
}

export interface WorkflowBranch {
  name: string;
  status: "proposed_local" | "proposed" | "created_remote" | "existing_remote" | "legacy_unverified";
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
  outcome?: "proposal" | "clarification_required";
  requirement_evidence?: Array<{ requirement: string; paths: string[]; explanation: string }>;
}

export interface WorkflowEvent {
  task_id?: string | null;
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

export interface TestCommandEvidence {
  command: string;
  status: "passed" | "failed" | "timed_out" | "cancelled";
  exit_code: number | null;
  duration_ms: number;
  output: string;
  phase?: "compilation" | "pytest" | "syntax" | "node_test" | "typecheck" | "typescript_test" |
    "java_test" | "kotlin_test" | "go_test" | "rust_test" | "c_test" | "cpp_test" | null;
  language?: "python" | "javascript" | "typescript" | "java" | "kotlin" | "go" | "rust" | "c" | "cpp" | null;
  argv?: string[];
  selected_files?: string[];
  output_truncated?: boolean;
  output_bytes?: number | null;
  cleanup_attempted?: boolean;
  cleanup_succeeded?: boolean | null;
  cleanup_error?: string | null;
  passed_count?: number | null;
  failed_count?: number | null;
  skipped_count?: number | null;
}

export interface PostChangeResult {
  status: "completed" | "failed";
  error: string | null;
  error_code?: string | null;
  error_retryable?: boolean | null;
  error_http_status?: number | null;
  failed_stage?: "review" | "documentation" | null;
  impact: null | {
    changed_files?: string[];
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
    risk_level?: "low" | "medium" | "high";
    risk_rationale?: string;
    compatibility_assessment?: string;
    regression_recommendations?: string[];
    evidence?: Array<{
      fact: string;
      source: "validated_change" | "repository_relationship" | "manifest_diff";
      paths: string[];
    }>;
    unsupported_manifests?: string[];
    warnings: string[];
  };
  testing: null | {
    status: "not_run" | "passed" | "failed";
    summary: string;
    recommended_tests: string[];
    commands: TestCommandEvidence[];
    coverage_percent: number | null;
    coverage_tool: string | null;
    regression_status: "not_run" | "passed" | "failed";
    execution_environment: string;
    execution_availability?: "available" | "unavailable";
    proposal_verification?: "verified" | "failed" | "not_run";
    source_revision?: string | null;
    workspace_digest?: string | null;
    verified_files?: string[];
    limitations?: string[];
    evidence_schema_version?: number;
    runtime_profile_id?: string | null;
    runtime_profile_version?: string | null;
    verified_image_digest?: string | null;
    compile_phase?: TestCommandEvidence | null;
    test_phase?: TestCommandEvidence | null;
    runner_unavailable_reason?: string | null;
    cancellation_reason?: string | null;
    language_results?: Array<{
      language: string;
      status: "not_run" | "passed" | "failed";
      reason_code: "completed" | "compile_error" | "test_failure" | "runtime_error" | "runner_unavailable" | "unsupported_language" | "dependency_unavailable" | "timed_out" | "cancelled" | "no_tests" | "invalid_configuration" | "unsupported_project" | "budget_exceeded";
      summary: string;
      detected_files: string[];
      config_files: string[];
      runtime_profile_id: string | null;
      runtime_profile_version: string | null;
      verified_image_digest: string | null;
      toolchain?: string | null;
      runner_available: boolean;
      compile_status: "not_run" | "passed" | "failed" | "timed_out" | "cancelled";
      test_status: "not_run" | "passed" | "failed" | "timed_out" | "cancelled";
      phases: TestCommandEvidence[];
      limitations: string[];
    }>;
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
  source_branch: string | null;
  source_revision: string | null;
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
  lifecycle_phase: string;
  coding_status: string | null;
  downstream_status: string | null;
  publication_status: string | null;
  coding_completed_at: string | null;
  downstream_completed_at: string | null;
  publication_completed_at: string | null;
  lifecycle_legacy_derived: boolean;
}

export interface PublicationLifecycle {
  proposal_digest: string | null;
  ready: boolean;
  blockers: string[];
  changed_files: string[];
  testing_status: string | null;
  review: null | {
    id: string;
    decision: "approved" | "changes_requested" | "rejected";
    rationale: string;
    reviewer_user_id: string;
    proposal_digest: string;
    created_at: string;
    updated_at: string;
  };
  documentation: null | {
    id: string;
    version: number;
    proposal_digest: string;
    pr_title: string;
    pr_description: string;
    changelog: string;
    implementation_notes: string;
    testing_summary: string;
    review_summary: string;
    known_limitations: string;
    created_at: string;
    updated_at: string;
  };
  publication: null | {
    id: string;
    status: string;
    approval_digest: string;
    documentation_version: number;
    source_repository: string;
    base_branch: string;
    base_sha: string;
    head_branch: string;
    commit_message: string;
    tests_not_run_acknowledged: boolean;
    approved_at: string | null;
    commit_sha: string | null;
    branch_sha: string | null;
    pr_number: number | null;
    pr_url: string | null;
    error_code: string | null;
    error_message: string | null;
    created_at: string;
    updated_at: string;
  };
}

export const startWorkflow = async (
  repositoryId: string,
  issueNumber: number,
  planId?: string,
  requestId?: string,
): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>("/workflows", {
    repository_id: repositoryId,
    issue_number: issueNumber,
    plan_id: planId ?? null,
    request_id: requestId ?? null,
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
    { request_id: crypto.randomUUID() },
    { timeout: 70_000 },
  );
  return data;
};

export const createScopeRevision = async (
  runId: string,
  selections: Record<string, string> = {},
): Promise<EngineeringPlan> => {
  const { data } = await authenticatedClient.post<EngineeringPlan>(
    `/workflows/${runId}/scope-revision`,
    { selections },
  );
  return data;
};

export const runPostChangeAgents = async (runId: string, executeTests: boolean): Promise<WorkflowRun> => {
  const { data } = await authenticatedClient.post<WorkflowRun>(
    `/workflows/${runId}/post-change`,
    { execute_tests: executeTests, request_id: crypto.randomUUID() },
    { timeout: 100_000 },
  );
  return data;
};

export const getPublicationLifecycle = async (runId: string): Promise<PublicationLifecycle> =>
  (await authenticatedClient.get<PublicationLifecycle>(`/workflows/${runId}/publication`)).data;

export const savePublicationReview = async (
  runId: string,
  input: { decision: "approved" | "changes_requested" | "rejected"; rationale: string },
): Promise<PublicationLifecycle> =>
  (await authenticatedClient.put<PublicationLifecycle>(`/workflows/${runId}/publication/review`, input)).data;

export const savePublicationDocumentation = async (
  runId: string,
  input: {
    expected_version: number | null;
    pr_title: string;
    pr_description: string;
    changelog: string;
    implementation_notes: string;
    testing_summary: string;
    review_summary: string;
    known_limitations: string;
  },
): Promise<PublicationLifecycle> =>
  (await authenticatedClient.put<PublicationLifecycle>(`/workflows/${runId}/publication/documentation`, input)).data;

export const preparePublication = async (runId: string, commitMessage: string): Promise<PublicationLifecycle> =>
  (await authenticatedClient.post<PublicationLifecycle>(`/workflows/${runId}/publication/prepare`, {
    commit_message: commitMessage,
  })).data;

export const approvePublication = async (
  runId: string,
  approvalDigest: string,
  acknowledgeTestsNotRun: boolean,
): Promise<PublicationLifecycle> =>
  (await authenticatedClient.post<PublicationLifecycle>(`/workflows/${runId}/publication/approve`, {
    approval_digest: approvalDigest,
    acknowledge_tests_not_run: acknowledgeTestsNotRun,
  })).data;

export const executePublication = async (
  runId: string,
  approvalDigest: string,
): Promise<PublicationLifecycle> =>
  (await authenticatedClient.post<PublicationLifecycle>(`/workflows/${runId}/publication/execute`, {
    approval_digest: approvalDigest,
  }, { timeout: 100_000 })).data;

export const reconcilePublication = async (
  runId: string,
  approvalDigest: string,
): Promise<PublicationLifecycle> =>
  (await authenticatedClient.post<PublicationLifecycle>(`/workflows/${runId}/publication/reconcile`, {
    approval_digest: approvalDigest,
  }, { timeout: 30_000 })).data;

export async function reviewInspectionFindings(runId: string, taskId: string): Promise<WorkflowRun> {
  const { data } = await authenticatedClient.post<WorkflowRun>(`/workflows/${runId}/tasks/${taskId}/review-findings`);
  return data;
}

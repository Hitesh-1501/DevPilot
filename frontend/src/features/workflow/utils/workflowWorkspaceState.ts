import type { WorkflowRun } from "../api/workflowApi";

export type WorkflowWorkspaceView =
  | "overview"
  | "repository"
  | "coordinator"
  | "tasks"
  | "coding"
  | "changes"
  | "diff"
  | "completed"
  | "failed";

const WORKSPACE_VIEWS: WorkflowWorkspaceView[] = [
  "overview", "repository", "coordinator", "tasks", "coding", "changes",
  "diff", "completed", "failed",
];

export function isWorkspaceView(value: string | null): value is WorkflowWorkspaceView {
  return Boolean(value && WORKSPACE_VIEWS.includes(value as WorkflowWorkspaceView));
}

export function currentWorkspaceView(run: WorkflowRun): WorkflowWorkspaceView {
  // A terminal cancellation remains authoritative even if an earlier task failed.
  if (run.status === "cancelled") return "overview";
  if (
    run.status === "failed" ||
    run.tasks.some((task) => task.status === "failed") ||
    run.stages.some((stage) => stage.status === "failed")
  ) return "failed";
  if (run.status === "completed") return "completed";
  if (run.tasks.some((task) => task.status === "in_progress")) return "coding";
  if (run.status === "ready_for_execution") return "coding";
  if (run.current_stage === "repository_analysis") return "repository";
  if (run.current_stage === "task_breakdown") return "tasks";
  if (run.current_stage === "coordinator") return "coordinator";
  return "overview";
}

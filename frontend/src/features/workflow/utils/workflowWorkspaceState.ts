import type { StageStatus, WorkflowRun, WorkflowTask } from "../api/workflowApi";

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
  if (run.status === "completed") return "completed";
  if (
    run.status === "failed" ||
    run.tasks.some((task) => task.status === "failed") ||
    run.stages.some((stage) => stage.status === "failed")
  ) return "failed";
  if (run.tasks.some((task) => task.status === "in_progress")) return "coding";
  if (run.status === "ready_for_execution") return "coding";
  if (run.current_stage === "repository_analysis") return "repository";
  if (run.current_stage === "task_breakdown") return "tasks";
  if (run.current_stage === "coordinator") return "coordinator";
  return "overview";
}

export function codingProgress(run: WorkflowRun): { status: StageStatus; label: string; completed: number; total: number; active: boolean } {
  const total = run.tasks.length;
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  const active = run.status === "running" && run.tasks.some((task) => task.status === "in_progress");
  const base = { total, completed, active };
  if (run.status === "cancelled") return { ...base, status: "skipped", label: "Cancelled" };
  if (total > 0 && completed === total) return { ...base, status: "completed", label: "Completed" };
  if (run.tasks.some((task) => task.status === "failed") || run.stages.some((stage) => stage.key === "coding" && stage.status === "failed")) return { ...base, status: "failed", label: "Failed" };
  if (completed > 0 || active) return { ...base, status: "running", label: `In Progress (${completed}/${total})` };
  const ready = run.tasks.some((task) => isTaskEligible(run, task));
  if (!ready && run.tasks.some((task) => task.diagnostic?.blocked)) return { ...base, status: "pending", label: "Clarification required" };
  return { ...base, status: "pending", label: ready ? "Ready" : "Pending" };
}

export function isTaskEligible(run: WorkflowRun, task: WorkflowTask): boolean {
  const creates = task.authorized_create_files ?? [];
  const paths = task.related_files ?? [];
  const scope = paths.length > 0 && (task.related_files_verified || paths.every((path) => creates.includes(path)));
  const inspection = task.agent === "repository_inspection";
  const repair = inspection && task.diagnostic?.code === "NON_CODE_TASK_UNSUPPORTED";
  const agent = inspection || task.agent === "coding_agent" || (["testing_agent", "documentation_agent"].includes(task.agent) && ["testing", "documentation"].includes(task.type));
  return run.status === "ready_for_execution" && (repair || (task.diagnostic?.retryable !== false && !task.diagnostic?.blocked))
    && (repair || ["ready", "failed"].includes(task.status)) && agent && scope
    && task.dependencies.every((id) => run.tasks.some((dependency) => dependency.id === id && dependency.status === "completed"));
}

export function isWorkflowExecuting(run: WorkflowRun): boolean {
  if (run.status === "cancelled" || run.status === "completed" || run.status === "failed") return false;
  return run.status === "running" || (run.status === "pending" && run.stages.some((stage) => stage.status === "running"));
}

export function shouldShowCodingRequestError(run: WorkflowRun, taskId: string | undefined): boolean {
  const task = run.tasks.find((item) => item.id === taskId);
  return run.status !== "cancelled" && run.status !== "completed" && Boolean(task && task.status !== "completed" && !task.diagnostic);
}

export function proposalProgress(run: WorkflowRun): { status: StageStatus; label: string } {
  const count = run.tasks.filter((task) => task.code_change?.files.length).length;
  if (!count) return { status: "pending", label: "Pending" };
  const coding = codingProgress(run);
  return coding.completed === coding.total
    ? { status: "completed", label: "Completed" }
    : { status: "running", label: `Proposals available (${count}/${coding.total})` };
}

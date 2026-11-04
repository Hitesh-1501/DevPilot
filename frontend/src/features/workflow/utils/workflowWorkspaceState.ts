import type { FileChange, PublicationLifecycle, StageStatus, WorkflowRun, WorkflowTask } from "../api/workflowApi";

export type WorkflowWorkspaceView =
  | "overview"
  | "repository"
  | "coordinator"
  | "tasks"
  | "coding"
  | "changes"
  | "impact"
  | "testing"
  | "review"
  | "documentation"
  | "publication"
  | "diff"
  | "completed"
  | "failed";

const WORKSPACE_VIEWS: WorkflowWorkspaceView[] = [
  "overview", "repository", "coordinator", "tasks", "coding", "changes",
  "impact", "testing", "review", "documentation", "publication", "diff", "completed", "failed",
];

export const VIEW_STAGE_KEY: Partial<Record<WorkflowWorkspaceView, string>> = {
  repository: "repository_analysis",
  tasks: "task_breakdown",
  coordinator: "coordinator",
  coding: "coding",
  impact: "impact_analysis",
  testing: "testing",
  review: "review",
  documentation: "documentation",
};

const DOWNSTREAM_VIEWS: WorkflowWorkspaceView[] = ["impact", "testing", "review", "documentation"];

function viewForStage(key: string | null): WorkflowWorkspaceView | null {
  return (Object.entries(VIEW_STAGE_KEY).find(([, stage]) => stage === key)?.[0] as WorkflowWorkspaceView | undefined) ?? null;
}

export function isWorkspaceView(value: string | null): value is WorkflowWorkspaceView {
  return Boolean(value && WORKSPACE_VIEWS.includes(value as WorkflowWorkspaceView));
}

export function currentWorkspaceView(run: WorkflowRun, lifecycle?: PublicationLifecycle | null): WorkflowWorkspaceView {
  // A terminal cancellation remains authoritative even if an earlier task failed.
  if (run.status === "cancelled") return "overview";
  if (lifecycle?.publication?.status === "pr_created") return "completed";
  if (["publishing", "changes_committed", "needs_reconciliation"].includes(lifecycle?.publication?.status ?? "")) return "publication";
  const downstreamFailure = DOWNSTREAM_VIEWS.find((view) =>
    run.stages.some((stage) => stage.key === VIEW_STAGE_KEY[view] && stage.status === "failed"));
  if (downstreamFailure) return downstreamFailure;
  const currentStageView = viewForStage(run.current_stage);
  if (run.post_change?.status === "completed" && currentStageView && DOWNSTREAM_VIEWS.includes(currentStageView)) return currentStageView;
  if (run.status === "completed") return "completed";
  if (run.status === "awaiting_publication") return "publication";
  if (run.status === "coding_complete") return "changes";
  if (run.status === "running" && run.tasks.some((task) => task.status === "in_progress")) return "coding";
  if (run.status === "running") {
    const stage = run.stages.find((item) => item.status === "running")?.key ?? run.current_stage;
    const stageView = viewForStage(stage);
    if (stageView) return stageView;
    return "overview";
  }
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

/** Navigation only: retains the exact run and never invokes execution. */
export function workspaceSearch(params: URLSearchParams, runId: string, view?: WorkflowWorkspaceView, extras?: { task?: string; file?: string }) {
  const next = new URLSearchParams(params);
  next.delete("start");
  next.set("runId", runId);
  if (view) next.set("view", view); else next.delete("view");
  for (const key of ["task", "file"] as const) {
    if (extras?.[key]) next.set(key, extras[key]); else next.delete(key);
  }
  return next;
}

/** Select the backend-authoritative next task after an execution mutation. */
export function taskSelectionAfterMutation(run: WorkflowRun, executedTaskId: string): string | null {
  if (run.status === "completed") return null;
  return run.current_task_id && run.current_task_id !== executedTaskId
    ? run.current_task_id
    : executedTaskId;
}

/**
 * Resolves a persisted proposal without ever pairing a file from one task with
 * another task selected in the URL. An explicit task or file that is missing
 * returns an empty selection so the page can show a recoverable route error.
 */
export function selectDiffProposal(
  run: WorkflowRun,
  taskId: string | null,
  filePath: string | null,
): { task: WorkflowTask | null; file: FileChange | null } {
  const task = taskId
    ? run.tasks.find((item) => item.id === taskId) ?? null
    : filePath
      ? run.tasks.find((item) => item.code_change?.files.some((file) => file.path === filePath)) ?? null
      : run.tasks.find((item) => item.code_change?.files.length) ?? null;
  if (!task?.code_change?.files.length) return { task, file: null };
  const file = filePath
    ? task.code_change.files.find((item) => item.path === filePath) ?? null
    : task.code_change.files[0] ?? null;
  return { task, file };
}

/** Non-code inspection tasks are complete only after their saved findings are reviewed. */
export function canRunPostChange(run: WorkflowRun): boolean {
  if (!["coding_complete", "validation_failed"].includes(run.status) || run.tasks.length === 0) return false;
  let proposals = 0;
  const artifactsComplete = run.tasks.every((task) => {
    if (task.status !== "completed") return false;
    if (task.code_change?.files.length) {
      proposals += 1;
      return true;
    }
    return task.findings_artifact?.status === "reviewed";
  });
  return artifactsComplete && proposals > 0;
}

export function activeStageView(run: WorkflowRun, lifecycle?: PublicationLifecycle | null): WorkflowWorkspaceView | null {
  if (run.status === "cancelled" || run.status === "failed") return null;
  const publicationStatus = lifecycle?.publication?.status;
  if (["publishing", "changes_committed", "needs_reconciliation"].includes(publicationStatus ?? "")) return "publication";
  if (run.status === "completed") return null;
  const running = run.stages.find((stage) => stage.status === "running");
  const runningView = viewForStage(running?.key ?? null);
  if (runningView) return runningView;
  const view = currentWorkspaceView(run, lifecycle);
  return view === "failed" || view === "overview" ? null : view;
}

export function nextWorkflowTask(run: WorkflowRun): WorkflowTask | undefined {
  if (run.status !== "ready_for_execution") return undefined;
  return run.tasks.find((task) => task.findings_artifact?.status === "review_required"
      && task.dependencies.every((id) => run.tasks.some((dependency) => dependency.id === id && dependency.status === "completed")))
    ?? run.tasks.find((task) => isTaskEligible(run, task));
}

export function eventIndicator(status: string): "completed" | "running" | "failed" | "cancelled" | "blocked" | "pending" {
  if (["completed", "success"].includes(status)) return "completed";
  if (["running", "in_progress"].includes(status)) return "running";
  if (status === "failed") return "failed";
  if (status === "cancelled") return "cancelled";
  if (["blocked", "review_required", "rejected"].includes(status)) return "blocked";
  return "pending";
}

export function codingProgress(run: WorkflowRun): { status: StageStatus; label: string; completed: number; total: number; active: boolean } {
  const total = run.tasks.length;
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  const active = run.status === "running" && run.tasks.some((task) => task.status === "in_progress");
  const base = { total, completed, active };
  if (run.status === "cancelled") return { ...base, status: "skipped", label: "Cancelled" };
  if (total > 0 && completed === total) return { ...base, status: "completed", label: "Completed" };
  if (active) return { ...base, status: "running", label: `In Progress (${completed}/${total})` };
  if (run.tasks.some((task) => task.status === "failed") || run.stages.some((stage) => stage.key === "coding" && stage.status === "failed")) return { ...base, status: "failed", label: "Failed" };
  if (!run.tasks.some((task) => isTaskEligible(run, task)) && executionCounts(run).blocked > 0) return { ...base, status: "pending", label: run.tasks.some((task) => task.findings_artifact?.status === "review_required") ? "Findings await review" : "Clarification required" };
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
  return !task.code_change && !task.findings_artifact && run.status === "ready_for_execution" && (repair || (task.diagnostic?.retryable !== false && !task.diagnostic?.blocked))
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

/** The persisted completed enum includes reviewed inspections, not only code. */
export function taskProgress(run: WorkflowRun) {
  return {
    total: run.tasks.length,
    prepared: run.tasks.filter((task) => task.status === "completed").length,
    proposals: run.tasks.filter((task) => task.code_change?.files.length).length,
    inspections: run.tasks.filter((task) => task.status === "completed" && task.findings_artifact?.status === "reviewed").length,
  };
}

export function taskLabel(task: WorkflowTask): string {
  if (task.status === "failed") return task.diagnostic?.retryable ? "Retryable failure" : "Failed";
  if (task.findings_artifact) return task.findings_artifact.status === "reviewed" ? "Findings reviewed" : "Findings await review";
  if (task.diagnostic?.blocked) return "Clarification / repair required";
  if (task.code_change) return "Proposal saved";
  return ({pending: "Waiting", ready: "Ready", in_progress: "Executing", failed: "Failed", completed: "Prepared"})[task.status];
}

export type TaskExecutionState = "completed" | "executing" | "ready" | "waiting" | "blocked" | "failed" | "cancelled";

/** One truthful display category per task, derived from the saved run and task records. */
export function taskExecutionState(run: WorkflowRun, task: WorkflowTask): TaskExecutionState {
  if (task.status === "failed") return "failed";
  if (task.status === "completed" || task.code_change || task.findings_artifact?.status === "reviewed") return "completed";
  if (run.status === "cancelled") return "cancelled";
  if (run.status === "running" && task.status === "in_progress") return "executing";
  if (task.diagnostic?.blocked || task.diagnostic?.retryable === false || task.findings_artifact?.status === "review_required") return "blocked";
  if (task.dependencies.some((id) => !run.tasks.some((dependency) => dependency.id === id && dependency.status === "completed"))) return "waiting";
  if (isTaskEligible(run, task)) return "ready";
  return "blocked";
}

/** Mutually exclusive outstanding categories; terminal runs have no executable actions. */
export function executionCounts(run: WorkflowRun) {
  const counts = { ready: 0, waiting: 0, blocked: 0, running: 0, failed: 0 };
  for (const task of run.tasks) {
    const state = taskExecutionState(run, task);
    if (state === "failed") counts.failed++;
    else if (state === "executing") counts.running++;
    else if (state === "ready") counts.ready++;
    else if (state === "waiting") counts.waiting++;
    else if (state === "blocked") counts.blocked++;
  }
  return counts;
}


export type TimelineState = "neutral" | "completed" | "running" | "pending" | "failed" | "blocked" | "cancelled" | "available";

/** UI-only transition detection. Initial saved states never count as new completion. */
export function newlyCompletedTimelineViews(
  previous: Readonly<Record<string, TimelineState>>,
  current: Readonly<Record<string, TimelineState>>,
): string[] {
  return Object.keys(current).filter((key) => previous[key] !== "completed" && current[key] === "completed");
}

/** Presentation only: never advances a stage or upgrades a saved task result. */
export function timelineStage(run: WorkflowRun, view: WorkflowWorkspaceView, lifecycle?: PublicationLifecycle | null): { state: TimelineState; label: string; current: boolean } {
  const current = activeStageView(run, lifecycle) === view;
  if (view === "overview") return {state: "completed", label: "Run saved", current: false};
  if (view === "publication") {
    const status = lifecycle?.publication?.status;
    if (status === "pr_created") return { state: "completed", label: "Pull request created", current: false };
    if (["publishing", "changes_committed"].includes(status ?? "")) return { state: "running", label: status === "publishing" ? "Publishing" : "Commit saved · PR pending", current: true };
    if (["failed", "needs_reconciliation"].includes(status ?? "")) return { state: "failed", label: status === "needs_reconciliation" ? "Remote state needs review" : "Publication failed", current: false };
    if (["awaiting_approval", "approval_expired", "approved"].includes(status ?? "")) return { state: "available", label: status === "approved" ? "Approved · ready to publish" : "Human approval required", current: false };
    if (lifecycle?.ready) return { state: "available", label: "Ready to prepare", current: false };
    if (run.post_change?.status === "completed") return { state: "blocked", label: lifecycle?.blockers.length ? "Prerequisites required" : "Loading saved state", current: false };
    return { state: "pending", label: "Not started", current: false };
  }
  if (view === "changes") {
    const count = run.tasks.filter((task) => task.code_change?.files.length).length;
    return {state: count ? "completed" : "pending", label: count ? `${count} proposal${count === 1 ? "" : "s"} saved` : "No proposals yet", current: false};
  }
  const key = VIEW_STAGE_KEY[view];
  const persisted = run.stages.find((stage) => stage.key === key)?.status ?? "pending";
  const coding = view === "coding" ? codingProgress(run) : null;
  if ((coding?.status ?? persisted) === "completed" || run.status === "cancelled" && view === "coding" && (persisted === "completed" || Boolean(coding?.total && coding.completed === coding.total))) return {state: "completed", label: "Completed", current};
  if (run.status === "cancelled") {
    return {state: run.current_stage === key ? "cancelled" : "pending", label: run.current_stage === key ? "Cancelled" : persisted === "running" ? "Stopped · run cancelled" : "Not started", current: false};
  }
  const status = coding?.status ?? persisted;
  if (status === "failed") return {state: "failed", label: "Failed", current: false};
  if (DOWNSTREAM_VIEWS.includes(view)) {
    const index = DOWNSTREAM_VIEWS.indexOf(view);
    const failedPrerequisite = DOWNSTREAM_VIEWS.slice(0, index).find((candidate) =>
      run.stages.some((stage) => stage.key === VIEW_STAGE_KEY[candidate] && stage.status === "failed"));
    if (failedPrerequisite) return {state: "blocked", label: `Blocked by ${failedPrerequisite === "impact" ? "Impact Analysis" : failedPrerequisite === "testing" ? "Testing Agent" : failedPrerequisite === "review" ? "Review Agent" : "Documentation Agent"}`, current: false};
    if (status === "skipped") return {state: "pending", label: "Not run", current: false};
    if (status === "pending") return {state: "pending", label: view === "impact" && run.status === "coding_complete" ? "Not started · manual action" : "Not started", current: false};
  }
  if (view === "coding" && status === "pending" && executionCounts(run).blocked > 0) return {state: "blocked", label: coding!.label, current};
  if (status === "running") return {state: "running", label: coding?.label ?? "In progress", current};
  return {state: "pending", label: coding?.label ?? (status === "skipped" ? "Skipped" : "Pending"), current};
}

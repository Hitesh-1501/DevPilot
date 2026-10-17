import { useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, ArrowLeft, Bot, ChevronRight, ShieldCheck, XCircle } from "lucide-react";

import { WorkflowStart } from "../components/WorkflowStart";
import { getApiErrorMessage } from "../../../api/errorMessage";
import "../styles/workflow-start.css";

import { Badge } from "../../issues/components/Badge";
import { ErrorState, LoadingState } from "../../issues/components/AsyncState";
import { PostChangePanel } from "../components/PostChangePanel";
import { PublicationPanel } from "../components/PublicationPanel";
import {
  CompletedView, CoordinatorView,
  FailedView, RepositoryView, TasksView,
  WorkflowActivityPanel, WorkflowOverview, WorkflowStageRail,
} from "../components/WorkflowWorkspace";
import { CodingView } from "../components/WorkflowCoding";
import { ChangesView, DiffView } from "../components/WorkflowCodeReview";
import { currentWorkspaceView, isWorkspaceView, workspaceSearch, shouldShowCodingRequestError, type WorkflowWorkspaceView } from "../utils/workflowWorkspaceState";
import type { FileChange, WorkflowTask } from "../api/workflowApi";
import {
  useCancelWorkflow, useExecuteWorkflowTask, useIssueWorkflows, useWorkflowPlan,
  usePostChangeAgents, usePublicationLifecycle, useStartWorkflow, useWorkflowById,
} from "../hooks/useWorkflows";
import { RUN_LABEL, RUN_TONE } from "../utils/runStatus";
import { isCurrentApprovedPlan, isWorkflowLaunchRequested } from "../utils/workflowBinding";

import "../../issues/styles/issues-shared.css";
import "../../issues/styles/ai-analysis.css";
import "../styles/workflow.css";
import "../styles/section-06.css";
import "../styles/section-06-1.css";
import "../styles/workflow-workspace.css";
import "../styles/workflow-coding.css";

const VIEW_TITLES: Record<WorkflowWorkspaceView, string> = {
  overview: "Workflow Overview", repository: "Repository Understanding",
  coordinator: "Coordinator Execution", tasks: "Task Breakdown",
  coding: "Coding Agent Execution", changes: "Code Changes", diff: "Code Diff Viewer",
  completed: "Task Preparation Completed", failed: "Workflow Action Failed",
};

export default function WorkflowPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const issueNo = Number(issueNumber);
  const selectedRunId = searchParams.get("runId");
  const selectedPlanId = searchParams.get("plan");
  const requestedView = searchParams.get("view");
  const selectedTaskId = searchParams.get("task");
  const selectedFilePath = searchParams.get("file");

  const runsQuery = useIssueWorkflows(repositoryId, issueNo);
  const planQuery = useWorkflowPlan(repositoryId, issueNo, selectedPlanId);
  const selectedRunQuery = useWorkflowById(selectedRunId);
  const startLock = useRef(false);
  const taskLock = useRef(false);
  const start = useStartWorkflow(repositoryId, issueNo);
  const cancel = useCancelWorkflow(repositoryId, issueNo);
  const executeTask = useExecuteWorkflowTask(repositoryId, issueNo);
  const postChange = usePostChangeAgents(repositoryId, issueNo);
  const candidateRun = selectedRunId ? selectedRunQuery.data : runsQuery.data?.[0];
  const publicationQuery = usePublicationLifecycle(candidateRun?.id ?? null, candidateRun?.post_change?.status === "completed");
  const [executingTaskId, setExecutingTaskId] = useState<string | null>(null);
  const [executeIsolatedTests, setExecuteIsolatedTests] = useState(false);
  const [showPostCodingRunId, setShowPostCodingRunId] = useState<string | null>(null);

  const run = isWorkflowLaunchRequested(searchParams) ? null : selectedRunId ? selectedRunQuery.data ?? null : runsQuery.data?.[0] ?? null;

  const plan = planQuery.data?.plan ?? null;
  const planApproved = isCurrentApprovedPlan(planQuery.data);
  const hasRecordedFailure = Boolean(run && !["cancelled", "completed", "running"].includes(run.status) &&
    (run.stages.some((stage) => stage.status === "failed") || run.tasks.some((task) => task.status === "failed")));
  const canCancel = run?.status === "running" || run?.status === "ready_for_execution";
  const canRetryRun = run?.status === "failed" && planApproved;
  const view: WorkflowWorkspaceView = run && isWorkspaceView(requestedView) ? requestedView : run ? currentWorkspaceView(run) : "overview";
  const isManualView = Boolean(requestedView && isWorkspaceView(requestedView) && run && requestedView !== currentWorkspaceView(run));

  const selectedTask = useMemo(() => {
    if (!run) return null;
    return run.tasks.find((task) => task.id === selectedTaskId)
      ?? run.tasks.find((task) => task.id === run.current_task_id)
      ?? run.tasks.find((task) => ["failed", "in_progress", "ready"].includes(task.status))
      ?? run.tasks.find((task) => task.code_change) ?? run.tasks[0] ?? null;
  }, [run, selectedTaskId]);
  const selectedFile = useMemo(() => {
    if (!run) return null;
    const task = selectedTask?.code_change ? selectedTask : run.tasks.find((item) => item.code_change?.files.length);
    return task?.code_change?.files.find((file) => file.path === selectedFilePath) ?? task?.code_change?.files[0] ?? null;
  }, [run, selectedFilePath, selectedTask]);

  if (runsQuery.isPending || planQuery.isPending || (selectedRunId && selectedRunQuery.isPending)) return <LoadingState label="Loading AI workflow…" />;
  if (planQuery.isError) return <ErrorState message={getApiErrorMessage(planQuery.error, "Couldn't load the current plan.")} onRetry={() => void planQuery.refetch()} />;
  if (runsQuery.isError || (selectedRunId && selectedRunQuery.isError)) return <ErrorState message={getApiErrorMessage(selectedRunId ? selectedRunQuery.error : runsQuery.error, "Couldn't load the AI workflow. Try again in a moment.")} onRetry={() => void (selectedRunId ? selectedRunQuery.refetch() : runsQuery.refetch())} />;
  if (selectedPlanId && planQuery.data && !planQuery.data.plan) return <ErrorState message="The selected saved plan does not belong to this issue or is no longer available." onRetry={() => void planQuery.refetch()} />;
  if (selectedRunId && run && (run.repository_id !== repositoryId || run.issue_number !== issueNo)) return <ErrorState message="This workflow run does not belong to the repository and issue in the current route." onRetry={() => setSearchParams({})} />;
  if (run && selectedTaskId && !run.tasks.some((task) => task.id === selectedTaskId)) return <ErrorState message="This task was not found in the selected saved workflow run." onRetry={() => setSearchParams(workspaceSearch(searchParams, run.id, "tasks"))} />;
  if (run && view === "diff" && selectedFilePath && !selectedTask?.code_change?.files.some((file) => file.path === selectedFilePath)) return <ErrorState message="This file was not found in the selected task's saved proposal." onRetry={() => setSearchParams(workspaceSearch(searchParams, run.id, "changes", selectedTask ? {task: selectedTask.id} : undefined))} />;

  const actionError = start.isError ? getApiErrorMessage(start.error, "Couldn't start the AI workflow. Try again.")
    : cancel.isError ? "Couldn't cancel this workflow. Refresh before trying again."
      : postChange.isError ? "Post-coding validation failed. The persisted coding proposals remain unchanged." : null;

  const setView = (nextView: WorkflowWorkspaceView, extras?: { task?: string; file?: string }) => {
    if (run) setSearchParams(workspaceSearch(searchParams, run.id, nextView, extras));
  };
  const returnToCurrent = () => { if (run) setSearchParams(workspaceSearch(searchParams, run.id)); };
  const handleStart = () => {
    if (startLock.current || !planApproved) return;
    startLock.current = true;
    start.mutate(plan?.id, { onSuccess: (created) => setSearchParams({ runId: created.id }), onSettled: () => { startLock.current = false; } });
  };
  const handleExecuteTask = (taskId: string, review = false) => {
    if (!run || taskLock.current || executeTask.isPending) return;
    taskLock.current = true;
    setExecutingTaskId(taskId);
    executeTask.reset();
    executeTask.mutate({ runId: run.id, taskId, review }, {
      onSuccess: (updated) => { const task = updated.tasks.find((item) => item.id === taskId); setView(task?.status === "failed" ? "failed" : updated.status === "completed" ? "completed" : "coding", { task: taskId }); },
      onSettled: () => { taskLock.current = false; setExecutingTaskId(null); },
    });
  };
  const openTask = (task: WorkflowTask) => setView("coding", { task: task.id });
  const openDiff = (task: WorkflowTask, file: FileChange) => setView("diff", { task: task.id, file: file.path });

  return <div className="ai-analysis-page workflow-workspace">
    <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb"><Link to="/issues">Issues</Link><ChevronRight size={14} /><Link to={`/issues/${repositoryId}/${issueNumber}`}>#{issueNumber}</Link><ChevronRight size={14} />{run ? <button type="button" className="workflow-breadcrumb-button" onClick={() => setView("overview")}>AI Workflow</button> : <span>AI Workflow</span>}<ChevronRight size={14} /><span>{VIEW_TITLES[view]}</span></nav>
    <header className="workflow-workspace__header">
      <div><span className="workflow-kicker">Approved plan execution</span><h1>{run ? VIEW_TITLES[view] : "AI Workflow"}</h1><p>{run ? `${run.repository_full_name} · #${run.issue_number} ${run.issue_title}` : "Orchestrated execution of the approved engineering plan."}</p></div>
      <div className="workflow-workspace__header-actions">
        {run && runsQuery.data.length > 1 && <select aria-label="Workflow run" value={run.id} onChange={(event) => setSearchParams({ runId: event.target.value })}>{runsQuery.data.map((item) => <option key={item.id} value={item.id}>{new Date(item.created_at).toLocaleString()} · {RUN_LABEL[item.status]}</option>)}</select>}
        {run && <Badge tone={hasRecordedFailure ? "red" : RUN_TONE[run.status]}>{hasRecordedFailure ? "Action required" : run.status === "completed" ? "Task preparation complete" : RUN_LABEL[run.status]}</Badge>}
        {run && planApproved && ["cancelled", "failed", "completed"].includes(run.status) && <button className="workflow-button" onClick={() => setSearchParams({ start: "1" })}>Prepare new workflow</button>}
        <button type="button" className="workflow-button" onClick={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan${run?.plan_id ? `?plan=${encodeURIComponent(run.plan_id)}` : ""}`)}><ArrowLeft size={14} />View Plan</button>
        {canCancel && <button type="button" className="workflow-button workflow-button--danger" onClick={() => run && cancel.mutate(run.id)} disabled={cancel.isPending}><XCircle size={14} />{cancel.isPending ? "Cancelling…" : "Cancel run"}</button>}
      </div>
    </header>
    {isManualView && run && <div className="workflow-inspection-banner"><span><Bot size={16} />You are inspecting a saved view. <strong>{run.status === "cancelled" ? "This workflow was cancelled." : `The current view is ${VIEW_TITLES[currentWorkspaceView(run)]}.`}</strong></span><button type="button" onClick={returnToCurrent}>{run.status === "cancelled" ? "Return to Run Overview" : "Return to Current Stage"} <ChevronRight size={14} /></button></div>}
    {actionError && <div className="ai-analysis-alert"><AlertCircle size={16} /><span>{actionError}</span></div>}

    {!run && <WorkflowStart plan={plan} isLatest={Boolean(plan && plan.id === planQuery.data?.latestPlanId)} repositoryId={repositoryId} issueNo={issueNo} pending={start.isPending} onStart={handleStart} onPlan={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan${plan?.id ? `?plan=${encodeURIComponent(plan.id)}` : ""}`)} />}

    {run && <div className="workflow-workspace__layout">
      <WorkflowStageRail run={run} view={view} onSelect={setView} />
      <main className="workflow-workspace__main">
        {view === "overview" && <WorkflowOverview run={run} onSelect={setView} onOpen={openTask} />}
        {view === "repository" && <RepositoryView run={run} />}
        {view === "coordinator" && <CoordinatorView run={run} onOpen={openTask} onSelect={setView} />}
        {view === "tasks" && <TasksView run={run} onOpen={openTask} />}
        {view === "coding" && <CodingView run={run} task={selectedTask} isExecuting={executeTask.isPending && executingTaskId === selectedTask?.id} requestError={executeTask.isError && executeTask.variables?.runId === run.id && executeTask.variables?.taskId === selectedTask?.id && shouldShowCodingRequestError(run, selectedTask?.id) ? getApiErrorMessage(executeTask.error, "Unable to prepare this task.") : null} onExecute={handleExecuteTask} onSelect={setView} onPlan={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan?plan=${encodeURIComponent(run.plan_id)}`)} onRefresh={() => void (selectedRunId ? selectedRunQuery.refetch() : runsQuery.refetch())} />}
        {view === "changes" && <ChangesView run={run} taskId={selectedTaskId} onDiff={openDiff} onAll={() => setView("changes")} />}
        {view === "diff" && <DiffView onTask={openTask} run={run} task={selectedTask} file={selectedFile} onSelect={openDiff} onBack={() => setView("changes", selectedTask ? {task: selectedTask.id} : undefined)} />}
        {view === "completed" && <CompletedView run={run} onSelect={setView} onContinue={() => setShowPostCodingRunId(run.id)} />}
        {view === "failed" && <FailedView run={run} task={run.tasks.find((task) => task.status === "failed") ?? null} canRetry={Boolean(canRetryRun)} isRetrying={start.isPending || executeTask.isPending} onRetryTask={handleExecuteTask} onRetryRun={handleStart} />}
        {showPostCodingRunId === run.id && view === "completed" && <section className="workflow-panel workflow-post-coding" id="post-coding"><div className="workflow-panel__heading"><div><ShieldCheck size={18} /><span><strong>Post-coding review handoff</strong><small>Separate impact, testing, review, and documentation stage</small></span></div></div>{run.post_change ? <PostChangePanel result={run.post_change} /> : <><p>Coding is complete. Running these agents does not publish or create a pull request. Executable tests remain opt-in and use the existing allowlisted isolated runner.</p><label><input type="checkbox" checked={executeIsolatedTests} onChange={(event) => setExecuteIsolatedTests(event.target.checked)} />Execute applicable allowlisted tests in the isolated runner</label><button type="button" className="workflow-button workflow-button--primary" onClick={() => postChange.mutate({ runId: run.id, executeTests: executeIsolatedTests })} disabled={postChange.isPending}><ShieldCheck size={15} />{postChange.isPending ? "Running post-coding agents…" : "Run post-coding review agents"}</button></>}</section>}
        {showPostCodingRunId === run.id && view === "completed" && run.post_change?.status === "completed" && publicationQuery.data && <PublicationPanel runId={run.id} generated={run.post_change} lifecycle={publicationQuery.data} />}
      </main>
      <WorkflowActivityPanel run={run} />
    </div>}
  </div>;
}

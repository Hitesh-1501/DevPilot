import { useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, ArrowLeft, Bot, CheckCircle2, ChevronRight, FileText, FlaskConical, RotateCcw, ScanSearch, ShieldCheck, XCircle } from "lucide-react";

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
import { canRunPostChange, currentWorkspaceView, isWorkspaceView, selectDiffProposal, workspaceSearch, shouldShowCodingRequestError, taskSelectionAfterMutation, timelineStage, type WorkflowWorkspaceView } from "../utils/workflowWorkspaceState";
import type { FileChange, WorkflowRun, WorkflowTask } from "../api/workflowApi";
import {
  useCancelWorkflow, useExecuteWorkflowTask, useIssueWorkflows, useWorkflowPlan,
  usePostChangeAgents, usePublicationLifecycle, useStartWorkflow, useWorkflowById,
  useScopeRevision,
} from "../hooks/useWorkflows";
import { RUN_LABEL, RUN_TONE } from "../utils/runStatus";
import { isCurrentApprovedPlan, isWorkflowLaunchRequested } from "../utils/workflowBinding";
import { AIWorkingState } from "../../../components/AIWorkingState";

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
  impact: "Impact Analysis", testing: "Testing Agent", review: "Review Agent", documentation: "Documentation Agent",
  publication: "Publication Agent", completed: "Workflow Completed", failed: "Workflow Action Failed",
};

type DownstreamView = "impact" | "testing" | "review" | "documentation";

const DOWNSTREAM_META = {
  impact: { title: "Impact Analysis", icon: ScanSearch, description: "Repository impact derived from the saved, validated code proposals." },
  testing: { title: "Testing Agent", icon: FlaskConical, description: "Saved test analysis and any explicitly executed isolated commands." },
  review: { title: "Review Agent", icon: ShieldCheck, description: "Evidence-linked review findings from the persisted proposal." },
  documentation: { title: "Documentation Agent", icon: FileText, description: "Editable publication preview. Nothing is published from this stage." },
} as const;

function DownstreamStagePanel({ run, stage, executeTests, running, onExecuteTests, onRun, onOpenImpact, onOpenTesting }: {
  run: WorkflowRun;
  stage: DownstreamView;
  executeTests: boolean;
  running: boolean;
  onExecuteTests: (value: boolean) => void;
  onRun: () => void;
  onOpenImpact: () => void;
  onOpenTesting: () => void;
}) {
  const meta = DOWNSTREAM_META[stage];
  const Icon = meta.icon;
  const timeline = timelineStage(run, stage);
  const result = run.post_change;
  const saved = stage === "impact" ? result?.impact : stage === "testing" ? result?.testing : stage === "review" ? result?.review : result?.documentation;
  const eligible = canRunPostChange(run);
  return <div className="workflow-downstream">
    <section className="workflow-panel workflow-downstream__hero">
      <span className={`workflow-downstream__icon is-${timeline.state}`}><Icon size={24} /></span>
      <div><span className="workflow-kicker">Post-change agent</span><h2>{meta.title}</h2><p>{meta.description}</p></div>
      <span className={`workflow-downstream__state is-${timeline.state}`}>{timeline.label}</span>
    </section>
    {stage === "impact" && <section className="workflow-panel workflow-downstream__purpose"><ScanSearch size={19} /><div><strong>What this stage does</strong><p>Analyzes the validated proposals to identify affected paths, repository relationships, dependency changes and regression areas. Saved findings guide later agents without changing repository files.</p></div></section>}
    {running ? <AIWorkingState heading="Processing post-change validation" description="The backend is evaluating the exact saved proposals through the approved downstream workflow." detail="Individual agent progress is not streamed. Results appear only after they are persisted; no GitHub write occurs." /> : saved && result ? <PostChangePanel result={result} focus={stage} onNext={stage === "impact" ? onOpenTesting : undefined} /> : timeline.state === "failed" ?
      <section className="workflow-empty-panel workflow-empty-panel--failed downstream-failure"><span className="downstream-failure__icon"><AlertCircle /></span><span className="workflow-kicker">Saved failure</span><h2>{meta.title} could not finish</h2><p>{result?.error ?? "The persisted workflow records a failure without a safe detail."}</p>{result?.error_code && <div className="downstream-failure__diagnostic"><span>Error code</span><strong>{result.error_code}</strong>{result.error_http_status && <small>Provider status {result.error_http_status}</small>}</div>}<div className="downstream-failure__actions"><button type="button" className="workflow-button workflow-button--primary" onClick={onRun} disabled={result?.error_retryable === false}><RotateCcw size={15} />{result?.error_retryable === false ? "Retry unavailable" : `Retry ${meta.title}`}</button>{stage !== "impact" && <button type="button" className="workflow-button" onClick={onOpenImpact}>Inspect saved Impact Analysis</button>}</div><small>{result?.error_retryable === false ? "This failure is not transient. Correct the provider configuration or quota before retry becomes available." : "Retry uses the same validated proposals. Previously saved evidence and failure events remain in Activity History."}</small></section>
      : stage === "impact" ? <section className={`workflow-panel workflow-downstream__start ${eligible ? "is-ready" : "is-blocked"}`}><div className="workflow-downstream__start-heading"><ShieldCheck size={21} /><span><strong>{eligible ? "Ready for explicit handoff" : "Downstream analysis is not ready"}</strong><small>{eligible ? "Impact, test analysis, review and documentation run in order. Publication remains a separate human-approved step." : "This saved run has no eligible complete code proposal for downstream analysis."}</small></span></div><div className="workflow-downstream__rules"><div><CheckCircle2 size={16} /><span><strong>Use validated proposals</strong><small>Only saved task proposals enter the analysis.</small></span></div><div><CheckCircle2 size={16} /><span><strong>Preserve repository state</strong><small>No stage navigation writes to GitHub.</small></span></div><div><CheckCircle2 size={16} /><span><strong>Save every result</strong><small>Later screens display the persisted agent evidence.</small></span></div></div>{eligible && <div className="workflow-downstream__start-actions"><label><input type="checkbox" checked={executeTests} onChange={(event) => onExecuteTests(event.target.checked)} />Execute applicable allowlisted tests in the isolated runner</label><button type="button" className="workflow-button workflow-button--primary" onClick={onRun} disabled={running}><ShieldCheck size={15} />{running ? "Running downstream agents…" : "Run downstream agents"}</button></div>}</section>
      : <section className={`workflow-panel downstream-unavailable is-${timeline.state}`}>
        <span className="downstream-unavailable__icon"><Icon size={24} /></span>
        <div className="downstream-unavailable__copy"><span className="workflow-kicker">{timeline.state === "blocked" ? "Prerequisite required" : "Saved stage result"}</span><h2>{timeline.state === "blocked" ? timeline.label : `${meta.title} has not started`}</h2><p>{timeline.state === "blocked" ? "A persisted prerequisite failure prevents this agent from running. Resolve and retry the failed stage first; opening this screen never starts an agent." : `No saved ${meta.title} result exists for this workflow run. Visiting this screen does not execute an agent or change repository state.`}</p></div>
        <div className="downstream-unavailable__boundary"><ShieldCheck size={17} /><span><strong>Execution remains explicit</strong><small>Validated proposals and existing history remain unchanged.</small></span></div>
        <button type="button" className="workflow-button" onClick={onOpenImpact}>Inspect saved Impact Analysis</button>
      </section>}
  </div>;
}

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
  const cancelLock = useRef(false);
  const postChangeLock = useRef(false);
  const start = useStartWorkflow(repositoryId, issueNo);
  const cancel = useCancelWorkflow(repositoryId, issueNo);
  const executeTask = useExecuteWorkflowTask(repositoryId, issueNo);
  const scopeRevision = useScopeRevision(repositoryId, issueNo);
  const postChange = usePostChangeAgents(repositoryId, issueNo);
  const candidateRun = selectedRunId ? selectedRunQuery.data : runsQuery.data?.[0];
  const publicationQuery = usePublicationLifecycle(candidateRun?.id ?? null, candidateRun?.post_change?.status === "completed");
  const [executingTaskId, setExecutingTaskId] = useState<string | null>(null);
  const [executeIsolatedTests, setExecuteIsolatedTests] = useState(false);

  const run = isWorkflowLaunchRequested(searchParams) ? null : selectedRunId ? selectedRunQuery.data ?? null : runsQuery.data?.[0] ?? null;

  const plan = planQuery.data?.plan ?? null;
  const planApproved = isCurrentApprovedPlan(planQuery.data);
  const hasRecordedFailure = Boolean(run && run.status !== "cancelled" &&
    (run.stages.some((stage) => stage.status === "failed") || run.tasks.some((task) => task.status === "failed")));
  const canCancel = run?.status === "running" || run?.status === "ready_for_execution";
  const canRetryRun = run?.status === "failed" && planApproved;
  const view: WorkflowWorkspaceView = run && isWorkspaceView(requestedView) ? requestedView : run ? currentWorkspaceView(run, publicationQuery.data) : "overview";
  const isManualView = Boolean(requestedView && isWorkspaceView(requestedView) && run && requestedView !== currentWorkspaceView(run, publicationQuery.data));

  const selectedTask = useMemo(() => {
    if (!run) return null;
    return run.tasks.find((task) => task.id === selectedTaskId)
      ?? run.tasks.find((task) => task.id === run.current_task_id)
      ?? run.tasks.find((task) => ["failed", "in_progress", "ready"].includes(task.status))
      ?? run.tasks.find((task) => task.code_change) ?? run.tasks[0] ?? null;
  }, [run, selectedTaskId]);
  const selectedProposal = useMemo(
    () => run ? selectDiffProposal(run, selectedTaskId, selectedFilePath) : { task: null, file: null },
    [run, selectedFilePath, selectedTaskId],
  );
  const selectedDiffTask = selectedProposal.task;
  const selectedFile = selectedProposal.file;

  if (runsQuery.isPending || planQuery.isPending || (selectedRunId && selectedRunQuery.isPending)) return <LoadingState label="Loading AI workflow…" />;
  if (planQuery.isError) return <ErrorState message={getApiErrorMessage(planQuery.error, "Couldn't load the current plan.")} onRetry={() => void planQuery.refetch()} />;
  if (runsQuery.isError || (selectedRunId && selectedRunQuery.isError)) return <ErrorState message={getApiErrorMessage(selectedRunId ? selectedRunQuery.error : runsQuery.error, "Couldn't load the AI workflow. Try again in a moment.")} onRetry={() => void (selectedRunId ? selectedRunQuery.refetch() : runsQuery.refetch())} />;
  if (selectedPlanId && planQuery.data && !planQuery.data.plan) return <ErrorState message="The selected saved plan does not belong to this issue or is no longer available." onRetry={() => void planQuery.refetch()} />;
  if (selectedRunId && run && (run.repository_id !== repositoryId || run.issue_number !== issueNo)) return <ErrorState message="This workflow run does not belong to the repository and issue in the current route." onRetry={() => setSearchParams({})} />;
  if (run && selectedTaskId && !run.tasks.some((task) => task.id === selectedTaskId)) return <ErrorState message="This task was not found in the selected saved workflow run." onRetry={() => setSearchParams(workspaceSearch(searchParams, run.id, "tasks"))} />;
  if (run && view === "diff" && !selectedDiffTask?.code_change?.files.length) return <ErrorState message="The selected task has no saved code proposal." onRetry={() => setSearchParams(workspaceSearch(searchParams, run.id, "changes", selectedDiffTask ? {task: selectedDiffTask.id} : undefined))} />;
  if (run && view === "diff" && selectedFilePath && !selectedFile) return <ErrorState message="This file was not found in the selected task's saved proposal." onRetry={() => setSearchParams(workspaceSearch(searchParams, run.id, "changes", selectedDiffTask ? {task: selectedDiffTask.id} : undefined))} />;

  const actionError = start.isError ? getApiErrorMessage(start.error, "Couldn't start the AI workflow. Try again.")
    : cancel.isError ? "Couldn't cancel this workflow. Refresh before trying again."
      : postChange.isError ? getApiErrorMessage(postChange.error, "Post-coding validation failed. The persisted coding proposals remain unchanged.") : null;
  const repairScope = (selections: Record<string, string>) => {
    if (!run || scopeRevision.isPending) return;
    scopeRevision.mutate({ runId: run.id, selections }, {
      onSuccess: (revised) => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan?plan=${encodeURIComponent(revised.id)}&view=review`),
    });
  };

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
      onSuccess: (updated) => {
        const task = updated.tasks.find((item) => item.id === taskId);
        const nextTaskId = taskSelectionAfterMutation(updated, taskId);
        setView(
          task?.status === "failed" ? "failed" : updated.status === "completed" ? "completed" : "coding",
          nextTaskId ? { task: nextTaskId } : undefined,
        );
      },
      onSettled: () => { taskLock.current = false; setExecutingTaskId(null); },
    });
  };
  const openTask = (task: WorkflowTask) => setView("coding", { task: task.id });
  const openDiff = (task: WorkflowTask, file: FileChange) => setView("diff", { task: task.id, file: file.path });
  const handleCancel = () => {
    if (!run || cancelLock.current || cancel.isPending) return;
    cancelLock.current = true;
    cancel.mutate(run.id, { onSettled: () => { cancelLock.current = false; } });
  };
  const runDownstream = () => {
    if (!run || postChangeLock.current || postChange.isPending) return;
    postChangeLock.current = true;
    postChange.mutate({ runId: run.id, executeTests: executeIsolatedTests }, {
      onSuccess: (updated) => setView(currentWorkspaceView(updated)),
      onSettled: () => { postChangeLock.current = false; },
    });
  };

  return <div className="ai-analysis-page workflow-workspace">
    <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb"><Link to="/issues">Issues</Link><ChevronRight size={14} /><Link to={`/issues/${repositoryId}/${issueNumber}`}>#{issueNumber}</Link><ChevronRight size={14} />{run ? <button type="button" className="workflow-breadcrumb-button" onClick={() => setView("overview")}>AI Workflow</button> : <span>AI Workflow</span>}<ChevronRight size={14} /><span>{VIEW_TITLES[view]}</span></nav>
    <header className="workflow-workspace__header">
      <div><span className="workflow-kicker">Approved plan execution</span><h1>{run ? VIEW_TITLES[view] : "AI Workflow"}</h1><p>{run ? `${run.repository_full_name} · #${run.issue_number} ${run.issue_title}` : "Orchestrated execution of the approved engineering plan."}</p></div>
      <div className="workflow-workspace__header-actions">
        {run && runsQuery.data.length > 1 && <select aria-label="Workflow run" value={run.id} onChange={(event) => setSearchParams({ runId: event.target.value })}>{runsQuery.data.map((item) => <option key={item.id} value={item.id}>{new Date(item.created_at).toLocaleString()} · {RUN_LABEL[item.status]}</option>)}</select>}
        {run && <Badge tone={hasRecordedFailure ? "red" : RUN_TONE[run.status]}>{hasRecordedFailure ? "Action required" : run.post_change?.status === "completed" ? "Post-change review complete" : run.status === "completed" ? "Coding complete" : RUN_LABEL[run.status]}</Badge>}
        {run && planApproved && ["cancelled", "failed", "completed"].includes(run.status) && <button className="workflow-button" onClick={() => setSearchParams({ start: "1" })}>Prepare new workflow</button>}
        <button type="button" className="workflow-button" onClick={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan${run?.plan_id ? `?plan=${encodeURIComponent(run.plan_id)}` : ""}`)}><ArrowLeft size={14} />View Plan</button>
        {canCancel && <button type="button" className="workflow-button workflow-button--danger" onClick={handleCancel} disabled={cancel.isPending}><XCircle size={14} />{cancel.isPending ? "Cancelling…" : "Cancel run"}</button>}
      </div>
    </header>
    {isManualView && run && <div className="workflow-inspection-banner"><span><Bot size={16} />You are inspecting a saved view. <strong>{run.status === "cancelled" ? "This workflow was cancelled." : `The current view is ${VIEW_TITLES[currentWorkspaceView(run, publicationQuery.data)]}.`}</strong></span><button type="button" onClick={returnToCurrent}>{run.status === "cancelled" ? "Return to Run Overview" : "Return to Current Stage"} <ChevronRight size={14} /></button></div>}
    {actionError && <div className="ai-analysis-alert"><AlertCircle size={16} /><span>{actionError}</span></div>}

    {!run && <WorkflowStart plan={plan} isLatest={Boolean(plan && plan.id === planQuery.data?.latestPlanId)} repositoryId={repositoryId} issueNo={issueNo} pending={start.isPending} onStart={handleStart} onPlan={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan${plan?.id ? `?plan=${encodeURIComponent(plan.id)}` : ""}`)} />}

    {run && <div className="workflow-workspace__layout">
      <WorkflowStageRail run={run} view={view} publication={publicationQuery.data} onSelect={setView} />
      <main className="workflow-workspace__main">
        {view === "overview" && <WorkflowOverview run={run} onSelect={setView} onOpen={openTask} />}
        {view === "repository" && <RepositoryView run={run} />}
        {view === "coordinator" && <CoordinatorView run={run} onOpen={openTask} onSelect={setView} />}
        {view === "tasks" && <TasksView run={run} onOpen={openTask} />}
        {view === "coding" && <CodingView run={run} task={selectedTask} isExecuting={executeTask.isPending && executingTaskId === selectedTask?.id} requestError={executeTask.isError && executeTask.variables?.runId === run.id && executeTask.variables?.taskId === selectedTask?.id && shouldShowCodingRequestError(run, selectedTask?.id) ? getApiErrorMessage(executeTask.error, "Unable to prepare this task.") : null} scopeRepairError={scopeRevision.isError ? getApiErrorMessage(scopeRevision.error, "Unable to create a corrected plan version.") : null} isRepairingScope={scopeRevision.isPending} onRepairScope={repairScope} onExecute={handleExecuteTask} onSelect={setView} onPlan={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan?plan=${encodeURIComponent(run.plan_id)}`)} onRefresh={() => void (selectedRunId ? selectedRunQuery.refetch() : runsQuery.refetch())} />}
        {view === "changes" && <ChangesView run={run} taskId={selectedTaskId} onDiff={openDiff} onAll={() => setView("changes")} />}
        {view === "diff" && <DiffView onTask={openTask} run={run} task={selectedDiffTask} file={selectedFile} onSelect={openDiff} onBack={() => setView("changes", selectedDiffTask ? {task: selectedDiffTask.id} : undefined)} />}
        {view === "completed" && <CompletedView run={run} publication={publicationQuery.data} onSelect={setView} onContinue={() => setView("impact")} />}
        {view === "failed" && <FailedView run={run} task={run.tasks.find((task) => task.status === "failed") ?? null} canRetry={Boolean(canRetryRun)} isRetrying={start.isPending || executeTask.isPending} onRetryTask={handleExecuteTask} onRetryRun={handleStart} />}
        {["impact", "testing", "review", "documentation"].includes(view) && <DownstreamStagePanel run={run} stage={view as DownstreamView} executeTests={executeIsolatedTests} running={postChange.isPending} onExecuteTests={setExecuteIsolatedTests} onRun={runDownstream} onOpenImpact={() => setView("impact")} onOpenTesting={() => setView("testing")} />}
        {view === "documentation" && run.post_change?.status === "completed" && publicationQuery.data && <PublicationPanel key={`${run.id}:documentation`} mode="documentation" runId={run.id} generated={run.post_change} lifecycle={publicationQuery.data} onOpenPublication={() => setView("publication")} />}
        {view === "publication" && run.post_change?.status === "completed" && publicationQuery.data && <PublicationPanel key={`${run.id}:publication`} mode="publication" runId={run.id} generated={run.post_change} lifecycle={publicationQuery.data} onComplete={() => setView("completed")} />}
        {view === "publication" && run.post_change?.status === "completed" && publicationQuery.isPending && <section className="workflow-empty-panel"><Bot /><h2>Loading saved publication state</h2><p>Reading review, documentation and publication records for this exact workflow run.</p></section>}
        {view === "publication" && run.post_change?.status === "completed" && publicationQuery.isError && <section className="workflow-empty-panel workflow-empty-panel--failed"><AlertCircle /><h2>Publication state unavailable</h2><p>{getApiErrorMessage(publicationQuery.error, "The saved publication state could not be loaded.")}</p><button type="button" className="workflow-button" onClick={() => void publicationQuery.refetch()}>Retry</button></section>}
        {view === "publication" && (!run.post_change || run.post_change.status !== "completed") && <section className="workflow-empty-panel"><FileText /><h2>Publication has not started</h2><p>Complete the saved post-change agents before preparing a separately approved GitHub publication.</p><button type="button" className="workflow-button" onClick={() => setView("impact")}>Open Impact Analysis</button></section>}
      </main>
      <WorkflowActivityPanel run={run} />
    </div>}
  </div>;
}

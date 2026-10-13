import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, Bot, ChevronRight, Play, RotateCcw, ShieldCheck, XCircle } from "lucide-react";

import { Badge } from "../../issues/components/Badge";
import { ErrorState, LoadingState } from "../../issues/components/AsyncState";
import { RepositoryUnderstandingCard } from "../components/RepositoryUnderstandingCard";
import { WorkflowTasks } from "../components/WorkflowTasks";
import { WorkflowTimeline } from "../components/WorkflowTimeline";
import { PostChangePanel } from "../components/PostChangePanel";
import { PublicationPanel } from "../components/PublicationPanel";
import {
  useCancelWorkflow,
  useExecuteWorkflowTask,
  useIssueWorkflows,
  useLatestPlan,
  usePostChangeAgents,
  usePublicationLifecycle,
  useStartWorkflow,
  useWorkflowById,
} from "../hooks/useWorkflows";

import { RUN_LABEL, RUN_TONE } from "../utils/runStatus";
import "../../issues/styles/issues-shared.css";
import "../../issues/styles/ai-analysis.css";
import "../styles/workflow.css";

const formatDateTime = (value: string) => new Date(value).toLocaleString();

export default function WorkflowPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const issueNo = Number(issueNumber);
  const selectedRunId = searchParams.get("runId");

  const runsQuery = useIssueWorkflows(repositoryId, issueNo);
  const planQuery = useLatestPlan(repositoryId, issueNo);
  const selectedRunQuery = useWorkflowById(selectedRunId);
  const start = useStartWorkflow(repositoryId, issueNo);
  const cancel = useCancelWorkflow(repositoryId, issueNo);
  const executeTask = useExecuteWorkflowTask(repositoryId, issueNo);
  const postChange = usePostChangeAgents(repositoryId, issueNo);
  const candidateRun = selectedRunId ? selectedRunQuery.data : runsQuery.data?.[0];
  const publicationQuery = usePublicationLifecycle(
    candidateRun?.id ?? null,
    candidateRun?.post_change?.status === "completed",
  );
  const [executingTaskId, setExecutingTaskId] = useState<string | null>(null);
  const [executeIsolatedTests, setExecuteIsolatedTests] = useState(false);

  if (runsQuery.isPending || planQuery.isPending || (selectedRunId && selectedRunQuery.isPending)) {
    return <LoadingState label="Loading AI workflow…" />;
  }

  if (runsQuery.isError || (selectedRunId && selectedRunQuery.isError)) {
    return (
      <ErrorState
        message="Couldn't load the AI workflow. Try again in a moment."
        onRetry={() => void (selectedRunId ? selectedRunQuery.refetch() : runsQuery.refetch())}
      />
    );
  }

  const run = selectedRunId ? selectedRunQuery.data ?? null : runsQuery.data[0] ?? null;
  if (
    selectedRunId &&
    run &&
    (run.repository_id !== repositoryId || run.issue_number !== issueNo)
  ) {
    return (
      <ErrorState
        message="This workflow run does not belong to the repository and issue in the current route."
        onRetry={() => setSearchParams({})}
      />
    );
  }
  const plan = planQuery.data ?? null;
  const planApproved = plan?.status === "completed" && plan.approval_status === "approved";
  const canCancel = run?.status === "running" || run?.status === "ready_for_execution";
  const canRetry = run?.status === "failed" && planApproved;
  const understanding = run?.repository_understanding ?? null;

  const actionError = start.isError
    ? "Couldn't start the AI workflow. Make sure the plan is approved and try again."
    : cancel.isError
      ? "Couldn't cancel this workflow."
      : executeTask.isError
        ? "Task execution failed. Please check the execution history below."
      : postChange.isError
        ? "Post-change validation failed. The persisted workflow is unchanged; retry when the provider is available."
        : null;

  const handleStart = () => start.mutate(plan?.id);

  const handleExecuteTask = (taskId: string) => {
    if (!run) return;
    setExecutingTaskId(taskId);
    executeTask.mutate(
      { runId: run.id, taskId },
      { onSettled: () => setExecutingTaskId(null) },
    );
  };

  return (
    <div className="ai-analysis-page">
      <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
        <Link to="/issues">Issues</Link>
        <ChevronRight size={14} aria-hidden="true" />
        <Link to={`/issues/${repositoryId}/${issueNumber}`}>#{issueNumber}</Link>
        <ChevronRight size={14} aria-hidden="true" />
        <span>AI Workflow</span>
      </nav>

      <div className="ai-analysis-header">
        <div>
          <h1>
            <Bot size={22} aria-hidden="true" />
            AI Workflow
          </h1>
          <p>
            {run
              ? `${run.repository_full_name} · #${run.issue_number} ${run.issue_title}`
              : "Orchestrated execution of the approved engineering plan."}
          </p>
        </div>

        <div className="ai-analysis-header__actions">
          {run && runsQuery.data.length > 1 && <select aria-label="Workflow run" value={run.id} onChange={(event) => setSearchParams({ runId: event.target.value })}>{runsQuery.data.map((item) => <option key={item.id} value={item.id}>{new Date(item.created_at).toLocaleString()} · {RUN_LABEL[item.status]}</option>)}</select>}
          {run && <Badge tone={RUN_TONE[run.status]}>{RUN_LABEL[run.status]}</Badge>}
          <button
            type="button"
            className="issue-detail-action"
            onClick={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan`)}
          >
            View Plan
          </button>
          {canRetry && (
            <button
              type="button"
              className="issue-detail-action"
              onClick={handleStart}
              disabled={start.isPending}
            >
              <RotateCcw size={15} aria-hidden="true" />
              {start.isPending ? "Retrying…" : "Retry workflow"}
            </button>
          )}
          {canCancel && (
            <button
              type="button"
              className="issue-detail-action"
              onClick={() => run && cancel.mutate(run.id)}
              disabled={cancel.isPending}
            >
              <XCircle size={15} aria-hidden="true" />
              Cancel
            </button>
          )}
          {run?.status === "completed" && run.post_change?.status !== "completed" && (
            <><label className="workflow-test-authorization">
              <input type="checkbox" checked={executeIsolatedTests} onChange={(event) => setExecuteIsolatedTests(event.target.checked)} />
              Execute allowlisted tests in the isolated Docker runner
            </label><button
              type="button"
              className="issue-detail-action"
              onClick={() => postChange.mutate({ runId: run.id, executeTests: executeIsolatedTests })}
              disabled={postChange.isPending}
            >
              <ShieldCheck size={15} aria-hidden="true" />
              {postChange.isPending ? "Running validation…" : run.post_change?.status === "failed" ? "Retry validation agents" : "Run validation agents"}
            </button></>
          )}
        </div>
      </div>

      {actionError && (
        <div className="ai-analysis-alert">
          <AlertCircle size={16} aria-hidden="true" />
          {actionError}
        </div>
      )}

      {!run && (
        <div className="ai-analysis-empty">
          <Bot size={32} aria-hidden="true" />
          <strong>{planApproved ? "Ready to start the AI workflow" : "No AI workflow yet"}</strong>
          <p>
            {planApproved
              ? "The plan is approved. DevPilot will read the relevant repository files, break the plan into tasks and hand the first task to the Coordinator."
              : "Approve the engineering plan first — the AI workflow only starts from an approved plan."}
          </p>
          {planApproved ? (
            <button
              type="button"
              className="ai-analysis-cta"
              onClick={handleStart}
              disabled={start.isPending}
            >
              <Play size={16} aria-hidden="true" />
              {start.isPending ? "Starting…" : "Start AI Workflow"}
            </button>
          ) : (
            <button
              type="button"
              className="ai-analysis-cta"
              onClick={() => navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan`)}
            >
              Go to Engineering Plan
            </button>
          )}
        </div>
      )}

      {run && (
        <div className="workflow-layout">
          <section className="workflow-card workflow-card--timeline">
            <span className="workflow-kicker">Coordinator</span>
            <h2>Execution stages</h2>
            <WorkflowTimeline stages={run.stages} currentStage={run.current_stage} />
          </section>

          <div className="workflow-main">
            <div className="workflow-current">
              <div><span className="workflow-kicker">Current stage</span><strong>{run.stages.find((stage) => stage.key === run.current_stage)?.label ?? RUN_LABEL[run.status]}</strong></div>
              <span>{run.tasks.filter((task) => task.status === "completed").length}/{run.tasks.length} coding tasks completed</span>
            </div>
            <nav className="workflow-section-nav" aria-label="Workflow sections">
              {understanding && <a href="#workflow-context">Repository context</a>}
              <a href="#workflow-tasks">Coding tasks</a>
              {run.post_change && <a href="#workflow-validation">Validation & review</a>}
              {run.post_change?.status === "completed" && publicationQuery.data && <a href="#workflow-publication">Publication</a>}
              <a href="#workflow-history">History</a>
            </nav>
            {run.errors.length > 0 && (
              <div className="ai-analysis-alert">
                <AlertCircle size={16} aria-hidden="true" />
                <span>{run.errors.join(" · ")}</span>
              </div>
            )}

            {understanding && <div id="workflow-context" className="workflow-anchor-section"><RepositoryUnderstandingCard understanding={understanding} /></div>}

            <section className="workflow-card workflow-anchor-section" id="workflow-tasks">
              <span className="workflow-kicker">Coding Agent</span>
              <h2>Tasks ({run.tasks.length})</h2>
              <WorkflowTasks
                tasks={run.tasks}
                currentTaskId={run.current_task_id}
                onExecuteTask={handleExecuteTask}
                isExecuting={executeTask.isPending}
                executingTaskId={executingTaskId}
              />
            </section>

            {run.post_change && <div id="workflow-validation" className="workflow-anchor-section"><PostChangePanel result={run.post_change} /></div>}

            {run.post_change?.status === "completed" && publicationQuery.data && (
              <div id="workflow-publication" className="workflow-anchor-section"><PublicationPanel runId={run.id} generated={run.post_change} lifecycle={publicationQuery.data} /></div>
            )}
            {run.post_change?.status === "completed" && publicationQuery.isError && (
              <div className="ai-analysis-alert">
                <AlertCircle size={16} aria-hidden="true" />
                Publication readiness could not be loaded. Check the database migration and retry.
              </div>
            )}


            <section className="workflow-card workflow-anchor-section" id="workflow-history">
              <span className="workflow-kicker">Audit trail</span>
              <h2>Execution history</h2>
              <ul className="workflow-events">
                {run.events.map((event) => (
                  <li key={event.sequence} className={`workflow-events__${event.status}`}>
                    <time>{formatDateTime(event.created_at)}</time>
                    <span>{event.agent}</span>
                    <p>{event.message}</p>
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}

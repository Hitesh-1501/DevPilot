import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  Bot,
  Check,
  ChevronRight,
  Clock,
  Eye,
  ListTodo,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";

import { getIssue, type Issue } from "../api/issuesApi";
import {
  approveEngineeringPlan,
  generateEngineeringPlan,
  listEngineeringPlans,
  rejectEngineeringPlan,
  type EngineeringPlan,
} from "../api/engineeringPlanApi";
import { PriorityBadge, TaskTypeBadge } from "../components/Badge";
import { ErrorState, LoadingState } from "../components/AsyncState";
import { ConfirmDialog } from "../../onboarding/components/ConfirmDialog";
import { aiError } from "../utils/aiError";
import { getLatestAnalysis, type IssueAnalysis } from "../api/analysisApi";
import "../styles/issues-shared.css";
import "../styles/ai-analysis.css";
import "../styles/engineering-plan.css";

const APPROVAL_LABEL: Record<string, string> = {
  awaiting_approval: "Awaiting Approval",
  approved: "Approved",
  rejected: "Rejected",
};

export default function EngineeringPlanPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();
  const requestContext = useRef(0);

  const [issue, setIssue] = useState<Issue | null>(null);
  const [plan, setPlan] = useState<EngineeringPlan | null>(null);
  const [history, setHistory] = useState<EngineeringPlan[]>([]);
  const [analysis, setAnalysis] = useState<IssueAnalysis | null>(null);
  const [reload, setReload] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [deciding, setDeciding] = useState(false);
  const [showRejectConfirm, setShowRejectConfirm] = useState(false);

  useEffect(() => {
    let mounted = true;
    requestContext.current += 1;
    setGenerating(false);
    setDeciding(false);
    setGenerateError(null);
    setShowRejectConfirm(false);
    setLoading(true);
    setError(null);

    Promise.all([
      getIssue(repositoryId, Number(issueNumber)),
      listEngineeringPlans(repositoryId, Number(issueNumber)),
      getLatestAnalysis(repositoryId, Number(issueNumber)),
    ])
      .then(([issueResult, planResult, analysisResult]) => {
        if (!mounted) return;
        setIssue(issueResult);
        setHistory(planResult);
        setPlan(planResult[0] ?? null);
        setAnalysis(analysisResult);
      })
      .catch((err: unknown) => {
        if (mounted) setError(aiError(err, "Unable to load this issue."));
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
      requestContext.current += 1;
    };
  }, [repositoryId, issueNumber, reload]);

  const runGeneration = async () => {
    const context = requestContext.current;
    if (generating || deciding) return;
    setGenerating(true);
    setGenerateError(null);

    try {
      const result = await generateEngineeringPlan(repositoryId, Number(issueNumber), analysis?.id);
      if (context !== requestContext.current) return;
      setPlan(result);
      setHistory((previous) => [result, ...previous]);
    } catch (err: any) {
      if (context !== requestContext.current) return;
      const code = err?.response?.data?.error?.code;

      if (code === "ISSUE_ANALYSIS_NOT_FOUND" || code === "ISSUE_ANALYSIS_NOT_COMPLETED") {
        setGenerateError(
          "This issue needs a completed AI analysis before a plan can be generated.",
        );
      } else {
        setGenerateError(aiError(err, "Plan generation failed. Try again in a moment."));
      }
    } finally {
      if (context === requestContext.current) setGenerating(false);
    }
  };

  const handleApprove = async () => {
    const context = requestContext.current;
    if (!plan || deciding || generating) return;
    setDeciding(true);
    setGenerateError(null);
    try {
      const approved = await approveEngineeringPlan(repositoryId, Number(issueNumber), plan.id);
      if (context !== requestContext.current) return;
      setPlan(approved);
      setHistory((previous) => previous.map((item) => item.id === approved.id ? approved : item));
    } catch (err: unknown) {
      if (context !== requestContext.current) return;
      setGenerateError(aiError(err, "Couldn't approve this plan. Refresh and try again."));
    } finally {
      if (context === requestContext.current) setDeciding(false);
    }
  };

  const confirmReject = async () => {
    const context = requestContext.current;
    if (!plan || deciding || generating) return;
    setDeciding(true);
    setShowRejectConfirm(false);
    try {
      await rejectEngineeringPlan(repositoryId, Number(issueNumber), plan.id);
      if (context !== requestContext.current) return;
      // Rejecting never touches the issue or its analysis — return the
      // user to Issue Details, exactly where they'd start again from.
      navigate(`/issues/${repositoryId}/${issueNumber}`);
    } catch (err: unknown) {
      if (context !== requestContext.current) return;
      setGenerateError(aiError(err, "Couldn't reject this plan. Refresh and try again."));
      setDeciding(false);
    }
  };

  if (loading) return <LoadingState label="Loading issue…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} onRetry={() => setReload((n) => n + 1)} />;

  const hasCompletedPlan = plan?.status === "completed";
  const isAwaitingApproval = plan?.approval_status === "awaiting_approval";
  const isCurrent = plan?.id === history[0]?.id && plan?.analysis_id === analysis?.id && analysis?.status === "completed";
  const canGenerate = analysis?.status === "completed" && !generating && !deciding;

  return (
    <div className="ai-analysis-page">
      <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
        <Link to={`/repositories/${repositoryId}/issues`}>Issues</Link>
        <ChevronRight size={14} aria-hidden="true" />
        <span>#{issue.number}</span>
        <ChevronRight size={14} aria-hidden="true" />
        <span>Engineering Plan</span>
      </nav>

      <div className="ai-analysis-header">
        <div>
          <h1>
            <Sparkles size={22} aria-hidden="true" />
            Engineering Plan
          </h1>
          <p>Step-by-step implementation plan generated from AI analysis.</p>
          <p>#{issue.number} · {issue.title}</p>
        </div>

        <div className="ai-analysis-header__actions">
          <button
            type="button"
            className="issue-detail-action"
            onClick={() => navigate(`/issues/${repositoryId}/${issue.number}/analysis`)}
          >
            <Eye size={15} aria-hidden="true" />
            View Analysis
          </button>

          {plan && (
            <button
              type="button"
              className="issue-detail-action"
              onClick={runGeneration}
              disabled={!canGenerate}
            >
              <RefreshCw
                size={15}
                className={generating ? "ai-analysis-spin" : ""}
                aria-hidden="true"
              />
              Regenerate Plan
            </button>
          )}
        </div>
      </div>

      <section className="ai-analysis-card ai-review-history">
        {history.length > 0 && <>
          <label htmlFor="plan-history">Plan history</label>
          <select id="plan-history" value={plan?.id ?? ""} disabled={generating || deciding}
            onChange={(event) => { setPlan(history.find((item) => item.id === event.target.value) ?? null); setGenerateError(null); }}>
            {history.map((item, index) => <option key={item.id} value={item.id}>
              {index === 0 ? "Latest · " : ""}{new Date(item.created_at).toLocaleString()} · {item.status}{item.status === "completed" ? ` · ${item.approval_status}` : ""}
            </option>)}
          </select>
        </>}
        <button type="button" className="issue-detail-action" disabled={generating || deciding} onClick={() => setReload((n) => n + 1)}>Refresh</button>
        {analysis?.status !== "completed" && <p>A completed current analysis is required. <Link to={`/issues/${repositoryId}/${issueNumber}/analysis`}>Open AI Analysis</Link></p>}
        {plan && <p>Source analysis: {plan.analysis_id} · {plan.model_used === "mock" ? "Deterministic mock · no AI provider called" : plan.model_used}</p>}
        {plan && !isCurrent && <p>This historical plan cannot be approved or executed. Generate a new plan from the latest analysis.</p>}
      </section>

      {!plan && !generating && (
        <div className="ai-analysis-empty">
          <Sparkles size={32} aria-hidden="true" />
          <strong>No engineering plan yet</strong>
          <p>Generate a step-by-step implementation plan from this issue's AI analysis.</p>
          <button type="button" className="ai-analysis-cta" onClick={runGeneration} disabled={!canGenerate}>
            <Sparkles size={16} aria-hidden="true" />
            Generate Plan
          </button>
        </div>
      )}

      {generating && (
        <div className="ai-analysis-empty">
          <Sparkles size={32} className="ai-analysis-spin" aria-hidden="true" />
          <strong>Generating engineering plan…</strong>
          <p>This usually takes a few seconds.</p>
        </div>
      )}

      {generateError && (
        <div className="ai-analysis-alert" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          {generateError}
        </div>
      )}

      {plan && hasCompletedPlan && !generating && (
        <>
          <nav className="engineering-plan-section-nav" aria-label="Plan sections">
            <a href="#plan-overview">Overview</a>
            {plan.review_details && <a href="#plan-review">Impact & files</a>}
            <a href="#plan-tasks">Tasks</a>
            {plan.testing_strategy.length > 0 && <a href="#plan-testing">Testing</a>}
            <a href="#plan-decision">Human decision</a>
          </nav>
          <div className="engineering-plan-summary-row" id="plan-overview">
            <section className="engineering-plan-summary-card">
              <h2>Plan Summary</h2>
              <p>{plan.summary}</p>
              {plan.approach && (
                <>
                  <h3>Approach</h3>
                  <p>{plan.approach}</p>
                </>
              )}
            </section>

            <div className="engineering-plan-stats">
              <div className="engineering-plan-stat">
                <Clock size={20} aria-hidden="true" />
                <div>
                  <span>Effort guidance · unmeasured AI estimate</span>
                  <p>{plan.review_details?.estimated_effort ?? "Not recorded for this historical plan."}</p>
                </div>
              </div>
              <div className="engineering-plan-stat">
                <ListTodo size={20} aria-hidden="true" />
                <div>
                  <span>Tasks</span>
                  <strong>{plan.tasks.length}</strong>
                </div>
              </div>
            </div>
          </div>

          {plan.review_details ? <div className="ai-analysis-grid" id="plan-review">
            <section className="ai-analysis-card">
              <h2>Business Impact</h2><p>{plan.review_details.business_impact}</p>
              <h3>Implementation Risk · {plan.review_details.implementation_risk}</h3>
              <p>{plan.review_details.risk_rationale}</p>
              <h3>Rollback / Recovery</h3><p>{plan.review_details.rollback_plan}</p>
            </section>
            <section className="ai-analysis-card">
              <h2>Required Files · unverified candidates</h2>
              <p>AI suggestions, not repository-verified evidence or authorization to modify files. Repository inspection happens after plan approval.</p>
              {plan.review_details.required_files.length ? <ul>{plan.review_details.required_files.map((file) =>
                <li key={file.path}><code>{file.path}</code><p>{file.rationale} · AI suggestion</p></li>)}</ul>
                : <p>No file paths identified. Locate and verify the affected files during repository inspection.</p>}
            </section>
          </div> : <p className="ai-analysis-alert">Historical plan: review details were not recorded. Regenerate before approval or execution.</p>}

          <section className="engineering-plan-tasks" id="plan-tasks">
            <h2>Implementation Tasks</h2>
            <ol>
              {plan.tasks.map((task, index) => (
                <li key={task.id}>
                  <span className="engineering-plan-tasks__index">{index + 1}</span>
                  <div className="engineering-plan-tasks__body">
                    <strong>{task.id} · {task.title}</strong>
                    <p>{task.description}</p>
                    <p>Complexity: {task.estimated_complexity.replace("_", " ")} · AI estimate</p>
                    {task.dependencies.length > 0 && (
                      <span className="engineering-plan-tasks__deps">
                        Depends on: {task.dependencies.join(", ")}
                      </span>
                    )}
                  </div>
                  <div className="engineering-plan-tasks__badges">
                    <TaskTypeBadge type={task.type} />
                    <PriorityBadge priority={task.priority} />
                  </div>
                </li>
              ))}
            </ol>
          </section>

          {plan.testing_strategy.length > 0 && (
            <section className="ai-analysis-card engineering-plan-testing" id="plan-testing">
              <h2>Testing Strategy</h2>
              <ul>
                {plan.testing_strategy.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </section>
          )}

          {/* Decision checkpoint: the AI recommends a plan, a human
              decides whether DevPilot should act on it. */}
          <section className="engineering-plan-decision" id="plan-decision">
            <div className="engineering-plan-decision__status">
              <span>Plan Status:</span>
              <strong
                className={`engineering-plan-decision__badge engineering-plan-decision__badge--${plan.approval_status}`}
              >
                {APPROVAL_LABEL[plan.approval_status]}
              </strong>
            </div>

            {isAwaitingApproval ? (
              <div className="engineering-plan-decision__actions">
                <button
                  type="button"
                  className="engineering-plan-decision__reject"
                  onClick={() => setShowRejectConfirm(true)}
                  disabled={deciding || generating || !isCurrent}
                >
                  <X size={16} aria-hidden="true" />
                  Reject Plan
                </button>
                <button
                  type="button"
                  className="engineering-plan-decision__approve"
                  onClick={handleApprove}
                  disabled={deciding || generating || !isCurrent || !plan.review_details}
                >
                  <Check size={16} aria-hidden="true" />
                  Approve & Continue
                </button>
              </div>
            ) : plan.approval_status === "approved" ? (
              <div className="engineering-plan-decision__actions">
                <p className="engineering-plan-decision__note">
                  {isCurrent && plan.review_details
                    ? "This plan is approved. Open the AI workflow to inspect the repository and prepare tasks."
                    : "This historical approval cannot authorize the current workflow. Generate and review a new plan."}
                </p>
                <button
                  type="button"
                  className="engineering-plan-decision__approve"
                  disabled={!isCurrent || !plan.review_details || generating || deciding}
                  onClick={() =>
                    navigate(`/issues/${repositoryId}/${issueNumber}/workflow`)
                  }
                >
                  <Bot size={16} aria-hidden="true" />
                  Open AI Workflow
                </button>
              </div>
            ) : (
              <p className="engineering-plan-decision__note">
                This plan was rejected and will not be sent for execution.
                The issue and its AI analysis are unchanged — regenerate a
                new plan whenever you're ready.
              </p>
            )}
          </section>
        </>
      )}

      {plan?.status === "failed" && !generating && (
        <ErrorState
          message={plan.error_message ?? "The last plan generation failed."}
          onRetry={canGenerate ? runGeneration : undefined}
        />
      )}
      {(plan?.status === "pending" || plan?.status === "in_progress") && !generating &&
        <ErrorState message="Plan generation is still running. Refresh to check its saved result." onRetry={() => setReload((n) => n + 1)} />}

      <ConfirmDialog
        open={showRejectConfirm}
        title="Reject Engineering Plan?"
        message="This plan will not be sent for execution. You can return to the issue and review the analysis again."
        confirmLabel="Reject Plan"
        cancelLabel="Cancel"
        tone="danger"
        onConfirm={confirmReject}
        onCancel={() => setShowRejectConfirm(false)}
      />
    </div>
  );
}

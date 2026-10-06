import { useEffect, useState } from "react";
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
  getLatestEngineeringPlan,
  rejectEngineeringPlan,
  type EngineeringPlan,
} from "../api/engineeringPlanApi";
import { PriorityBadge, TaskTypeBadge } from "../components/Badge";
import { ErrorState, LoadingState } from "../components/AsyncState";
import { ConfirmDialog } from "../../onboarding/components/ConfirmDialog";
import { estimateEffortRange } from "../utils/effort";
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

  const [issue, setIssue] = useState<Issue | null>(null);
  const [plan, setPlan] = useState<EngineeringPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [deciding, setDeciding] = useState(false);
  const [showRejectConfirm, setShowRejectConfirm] = useState(false);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError(null);

    Promise.all([
      getIssue(repositoryId, Number(issueNumber)),
      getLatestEngineeringPlan(repositoryId, Number(issueNumber)),
    ])
      .then(([issueResult, planResult]) => {
        if (!mounted) return;
        setIssue(issueResult);
        setPlan(planResult);
      })
      .catch(() => {
        if (mounted) setError("Unable to load this issue.");
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [repositoryId, issueNumber]);

  const runGeneration = async () => {
    setGenerating(true);
    setGenerateError(null);

    try {
      const result = await generateEngineeringPlan(repositoryId, Number(issueNumber));
      setPlan(result);

      if (result.status === "failed") {
        setGenerateError(result.error_message ?? "Plan generation failed.");
      }
    } catch (err: any) {
      const code = err?.response?.data?.error?.code;

      if (code === "ISSUE_ANALYSIS_NOT_FOUND" || code === "ISSUE_ANALYSIS_NOT_COMPLETED") {
        setGenerateError(
          "This issue needs a completed AI analysis before a plan can be generated.",
        );
      } else {
        setGenerateError("Plan generation failed. Try again in a moment.");
      }
    } finally {
      setGenerating(false);
    }
  };

  const handleApprove = async () => {
    if (!plan) return;
    setDeciding(true);
    try {
      const approved = await approveEngineeringPlan(repositoryId, Number(issueNumber), plan.id);
      setPlan(approved);
    } catch {
      setGenerateError("Couldn't approve this plan. Try again in a moment.");
    } finally {
      setDeciding(false);
    }
  };

  const confirmReject = async () => {
    if (!plan) return;
    setDeciding(true);
    setShowRejectConfirm(false);
    try {
      await rejectEngineeringPlan(repositoryId, Number(issueNumber), plan.id);
      // Rejecting never touches the issue or its analysis — return the
      // user to Issue Details, exactly where they'd start again from.
      navigate(`/issues/${repositoryId}/${issueNumber}`);
    } catch {
      setGenerateError("Couldn't reject this plan. Try again in a moment.");
      setDeciding(false);
    }
  };

  if (loading) return <LoadingState label="Loading issue…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} />;

  const hasCompletedPlan = plan?.status === "completed";
  const isAwaitingApproval = plan?.approval_status === "awaiting_approval";

  return (
    <div className="ai-analysis-page">
      <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
        <Link to="/issues">Issues</Link>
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

          {hasCompletedPlan && isAwaitingApproval && (
            <button
              type="button"
              className="issue-detail-action"
              onClick={runGeneration}
              disabled={generating}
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

      {!plan && !generating && (
        <div className="ai-analysis-empty">
          <Sparkles size={32} aria-hidden="true" />
          <strong>No engineering plan yet</strong>
          <p>Generate a step-by-step implementation plan from this issue's AI analysis.</p>
          <button type="button" className="ai-analysis-cta" onClick={runGeneration}>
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
        <div className="ai-analysis-alert">
          <AlertCircle size={16} aria-hidden="true" />
          {generateError}
        </div>
      )}

      {plan && hasCompletedPlan && !generating && (
        <>
          <div className="engineering-plan-summary-row">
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
                  <span>Estimated Effort</span>
                  <strong>{estimateEffortRange(plan.tasks)}</strong>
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

          <section className="engineering-plan-tasks">
            <h2>Implementation Tasks</h2>
            <ol>
              {plan.tasks.map((task, index) => (
                <li key={task.id}>
                  <span className="engineering-plan-tasks__index">{index + 1}</span>
                  <div className="engineering-plan-tasks__body">
                    <strong>{task.title}</strong>
                    <p>{task.description}</p>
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
            <section className="ai-analysis-card engineering-plan-testing">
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
          <section className="engineering-plan-decision">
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
                  disabled={deciding}
                >
                  <X size={16} aria-hidden="true" />
                  Reject Plan
                </button>
                <button
                  type="button"
                  className="engineering-plan-decision__approve"
                  onClick={handleApprove}
                  disabled={deciding}
                >
                  <Check size={16} aria-hidden="true" />
                  Approve & Continue
                </button>
              </div>
            ) : plan.approval_status === "approved" ? (
              <div className="engineering-plan-decision__actions">
                <p className="engineering-plan-decision__note">
                  This plan is approved. Start the AI workflow to analyze the
                  repository, break the plan into tasks and hand them to the
                  Coordinator.
                </p>
                <button
                  type="button"
                  className="engineering-plan-decision__approve"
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
          onRetry={runGeneration}
        />
      )}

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

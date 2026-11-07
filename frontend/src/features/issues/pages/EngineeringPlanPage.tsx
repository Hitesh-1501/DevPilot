import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, Bot, Check, ChevronRight, Eye, FileCode2, GitBranch, ListTodo, RefreshCw, ShieldCheck, Sparkles, X } from "lucide-react";
import { getIssue, type Issue } from "../api/issuesApi";
import { getRepository, type GitHubRepository } from "../../onboarding/api/githubApi";
import { listAnalyses, type IssueAnalysis } from "../api/analysisApi";
import { approveEngineeringPlan, generateEngineeringPlan, listEngineeringPlans, rejectEngineeringPlan, type EngineeringPlan, type EngineeringTask, type ProposedPlanFile } from "../api/engineeringPlanApi";
import { ErrorState } from "../components/AsyncState";
import { ConfirmDialog } from "../../onboarding/components/ConfirmDialog";
import { PlanGenerationState } from "../components/PlanGenerationState";
import { PlanningWorkspaceSkeleton } from "../components/PlanningWorkspaceSkeleton";
import { aiError } from "../utils/aiError";
import { workflowLaunchSearch } from "../../workflow/utils/workflowBinding";
import "../styles/issues-shared.css";
import "../styles/analysis-plan-workspace.css";

type PlanView = "overview" | "tasks" | "dependencies" | "testing" | "implementation" | "review" | "approved";
const views: PlanView[] = ["overview", "tasks", "dependencies", "testing", "implementation", "review", "approved"];
const tabs: { view: PlanView; label: string }[] = [
  { view: "overview", label: "Plan Overview" }, { view: "tasks", label: "Task Breakdown" },
  { view: "dependencies", label: "Dependencies" }, { view: "testing", label: "Testing Strategy" },
  { view: "implementation", label: "Implementation Details" },
];

const actionLabel = (action: ProposedPlanFile["action"] | ProposedPlanFile["relevance"]) =>
  action ? action.charAt(0).toUpperCase() + action.slice(1) : null;

const resolutionLabel = (file: ProposedPlanFile) => ({
  exact: "Exact path verified", unique_basename: "Unique path resolved",
  ambiguous: "Selection required", missing: "File not found", invalid: "Invalid path",
  unavailable: "Repository unavailable", absent_create: "Approved create target",
  unverified: "Not verified",
})[file.resolution_status ?? "unverified"];

function TaskList({ tasks, files, compact = false }: { tasks: EngineeringTask[]; files: ProposedPlanFile[]; compact?: boolean }) {
  const filesByPath = new Map(files.map((file) => [file.path, file]));
  return <ol className={compact ? "section05-task-list section05-task-list--compact" : "section05-task-list"}>
    {tasks.map((task, index) => {
      const candidates = (task.proposed_files ?? []).map((path) => filesByPath.get(path)).filter((file): file is ProposedPlanFile => Boolean(file));
      return <li key={task.id}>
      <span className="section05-task-number">{index + 1}</span>
      <div className="section05-task-card">
        <span className="section05-icon section05-icon--blue"><FileCode2 /></span>
        <div className="section05-task-main"><strong>{task.title}</strong><p>{task.description}</p><small>{task.id} · {task.type}</small>{candidates.length > 0 && <div className="section05-task-files"><span>Proposed files · not yet verified</span>{candidates.map((file) => <code key={file.path}>{file.path}{file.action ? ` · ${actionLabel(file.action)}` : ""}</code>)}</div>}</div>
        <div className="section05-task-meta"><span>Complexity: {task.estimated_complexity.replace("_", " ")} · AI estimate</span><span>Priority: {task.priority}</span><span>{task.dependencies.length > 0 ? `${task.id} depends on ${task.dependencies.join(", ")}` : "No prerequisites"}</span></div>
        {!compact && <span className="section05-pill">Proposed</span>}
      </div>
    </li>;})}
  </ol>;
}

export default function EngineeringPlanPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const planId = params.get("plan");
  const fixtureMode = import.meta.env.DEV ? params.get("fixture") : null;
  const rawView = params.get("view");
  const view: PlanView = views.includes(rawView as PlanView) ? rawView as PlanView : "overview";
  const requestedAnalysisId = params.get("analysis");
  const requestContext = useRef(0);
  const mutationInFlight = useRef(false);
  const [issue, setIssue] = useState<Issue | null>(null);
  const [repository, setRepository] = useState<GitHubRepository | null>(null);
  const [history, setHistory] = useState<EngineeringPlan[]>([]);
  const [analyses, setAnalyses] = useState<IssueAnalysis[]>([]);
  const [reload, setReload] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [generatedPlanId, setGeneratedPlanId] = useState<string | null>(null);
  const [showRejectConfirm, setShowRejectConfirm] = useState(false);
  const [showRegenerateConfirm, setShowRegenerateConfirm] = useState(false);

  useEffect(() => {
    let mounted = true;
    const context = ++requestContext.current;
    setLoading(true); setError(null); setActionError(null);
    Promise.all([
      getIssue(repositoryId, Number(issueNumber)), getRepository(repositoryId).catch(() => null),
      listEngineeringPlans(repositoryId, Number(issueNumber)), listAnalyses(repositoryId, Number(issueNumber)),
    ]).then(([issueResult, repositoryResult, plans, analysisResult]) => {
      if (!mounted || context !== requestContext.current) return;
      setIssue(issueResult); setRepository(repositoryResult); setHistory(plans); setAnalyses(analysisResult);
    }).catch((err: unknown) => { if (mounted) setError(aiError(err, "Unable to load this engineering plan.")); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; requestContext.current += 1; };
  }, [repositoryId, issueNumber, reload]);

  useEffect(() => {
    window.scrollTo({ top: 0, left: 0 });
  }, [view, planId]);

  const selectView = (next: PlanView, nextPlanId = planId) => {
    const nextParams = new URLSearchParams();
    if (nextPlanId) nextParams.set("plan", nextPlanId);
    if (next !== "overview") nextParams.set("view", next);
    setParams(nextParams);
  };

  const plan = planId ? history.find((item) => item.id === planId) : history[0];
  const latestAnalysis = analyses[0];
  const planAnalysis = analyses.find((item) => item.id === plan?.analysis_id);
  const operationBusy = busy || fixtureMode === "loading";
  const displayedActionError = fixtureMode === "timeout"
    ? "The request timed out. Check the saved plan history before retrying."
    : fixtureMode === "error"
      ? "The plan provider could not complete this request. Check the saved plan history before retrying."
      : actionError;
  const isCurrent = Boolean(plan && plan.id === history[0]?.id && plan.analysis_id === latestAnalysis?.id && latestAnalysis.status === "completed");
  const canGenerate = latestAnalysis?.status === "completed" && !operationBusy;
  const completed = plan?.status === "completed";
  const unresolvedScope = plan?.tasks.some((task) => task.proposed_files.some((path) => {
    const file = plan.review_details?.required_files.find((candidate) => candidate.path === path);
    return Boolean(file && ["ambiguous", "missing", "invalid"].includes(file.resolution_status ?? "unverified"));
  })) ?? false;
  const canDecide = Boolean(completed && plan?.approval_status === "awaiting_approval" && isCurrent && plan?.review_details && !unresolvedScope && !operationBusy);
  const canOpenWorkflow = Boolean(completed && plan?.approval_status === "approved" && isCurrent && plan?.review_details);
  const basePath = `/issues/${repositoryId}/${issueNumber}`;

  const generate = async (regenerate = false) => {
    if (mutationInFlight.current || !canGenerate) return;
    mutationInFlight.current = true; setBusy(true); setActionError(null); setGeneratedPlanId(null);
    const context = requestContext.current;
    try {
      const result = await generateEngineeringPlan(repositoryId, Number(issueNumber), requestedAnalysisId ?? latestAnalysis.id, regenerate);
      if (context !== requestContext.current) return;
      setHistory((previous) => [result, ...previous.filter((item) => item.id !== result.id)]);
      if (result.status === "completed") setGeneratedPlanId(result.id);
      selectView("overview", result.id);
    } catch (err: unknown) {
      if (context === requestContext.current) setActionError(aiError(err, "Plan generation failed. Check the saved plan history before retrying."));
    } finally {
      mutationInFlight.current = false;
      if (context === requestContext.current) setBusy(false);
    }
  };

  const requestRegeneration = () => {
    if (!plan) return;
    if (plan.approval_status === "approved") {
      setShowRegenerateConfirm(true);
      return;
    }
    void generate(true);
  };
  const approve = async () => {
    if (!plan || !canDecide || mutationInFlight.current) return;
    mutationInFlight.current = true; setBusy(true); setActionError(null);
    const context = requestContext.current;
    try {
      const saved = await approveEngineeringPlan(repositoryId, Number(issueNumber), plan.id);
      if (context !== requestContext.current) return;
      const refreshed = await listEngineeringPlans(repositoryId, Number(issueNumber));
      if (context !== requestContext.current) return;
      if (refreshed.find((item) => item.id === saved.id)?.approval_status !== "approved") throw new Error("Approval was not confirmed by the saved plan history.");
      setHistory(refreshed);
      selectView("approved", saved.id);
    } catch (err: unknown) {
      if (context === requestContext.current) setActionError(aiError(err, "Could not approve this plan. Refresh and review its current state."));
    } finally {
      mutationInFlight.current = false;
      if (context === requestContext.current) setBusy(false);
    }
  };
  const reject = async () => {
    setShowRejectConfirm(false);
    if (!plan || !canDecide || mutationInFlight.current) return;
    mutationInFlight.current = true; setBusy(true); setActionError(null);
    const context = requestContext.current;
    try {
      const saved = await rejectEngineeringPlan(repositoryId, Number(issueNumber), plan.id);
      if (context !== requestContext.current) return;
      const refreshed = await listEngineeringPlans(repositoryId, Number(issueNumber));
      if (context !== requestContext.current) return;
      if (refreshed.find((item) => item.id === saved.id)?.approval_status !== "rejected") throw new Error("Rejection was not confirmed by the saved plan history.");
      setHistory(refreshed);
      selectView("review", saved.id);
    } catch (err: unknown) {
      if (context === requestContext.current) setActionError(aiError(err, "Could not reject this plan. Refresh and review its current state."));
    } finally {
      mutationInFlight.current = false;
      if (context === requestContext.current) setBusy(false);
    }
  };

  if (loading && !issue) return <PlanningWorkspaceSkeleton label="Loading saved engineering plan…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} onRetry={() => setReload((value) => value + 1)} />;
  const missingPlan = Boolean(planId && !plan);
  const title = view === "tasks" ? "Task Breakdown" : view === "review" ? "Plan Review" : view === "approved" && plan?.approval_status === "approved" ? "Plan Approved" : "Engineering Plan";
  const risk = plan?.review_details?.implementation_risk;
  return <div className="section05-page section05-plan">
    <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb"><Link to={`/repositories/${repositoryId}/issues`}>Issues</Link><ChevronRight size={14} /><Link to={basePath}>#{issue.number}</Link><ChevronRight size={14} /><Link to={basePath + "/engineering-plan"}>Engineering Plan</Link>{view !== "overview" && <><ChevronRight size={14} /><span>{title}</span></>}</nav>
    <header className="section05-header"><div><h1>{title}</h1><p>{view === "tasks" ? "Detailed tasks, execution order and dependencies from the saved plan." : view === "review" ? "Review tasks, testing and risk before your decision." : view === "approved" && plan?.approval_status === "approved" ? "The saved plan is approved and ready for your next action." : "AI-generated implementation plan based on issue analysis."}</p></div>
      <div className="section05-actions">{operationBusy ? <span className="section05-pill section05-pill--running">Generating</span> : plan && <span className={`section05-pill section05-pill--${plan.approval_status}`}>{plan.approval_status.replace("_", " ")}</span>}<Link className="section05-button" to={basePath + "/analysis"}><Eye size={16} /> View Analysis</Link></div>
    </header>
    <div className="section05-toolbar"><label htmlFor="plan-history">Plan history</label><select id="plan-history" value={plan?.id ?? ""} disabled={!history.length || operationBusy} onChange={(event) => selectView("overview", event.target.value)}>{!history.length && <option value="">No plans yet</option>}{history.map((item, index) => <option key={item.id} value={item.id}>{index === 0 ? "Latest · " : ""}{new Date(item.created_at).toLocaleString()} · {item.status} · {item.approval_status}</option>)}</select><button className="section05-button" disabled={operationBusy} onClick={() => setReload((value) => value + 1)}><RefreshCw size={16} /> Refresh</button>{plan && <button className="section05-button" disabled={!canGenerate} onClick={requestRegeneration}>Regenerate plan</button>}</div>
    {requestedAnalysisId && !analyses.some((item) => item.id === requestedAnalysisId) && <div className="section05-error" role="alert"><AlertCircle /> The requested analysis is unavailable for this issue. Select a current analysis before generating.</div>}
    {displayedActionError && <div className="section05-error" role="alert"><AlertCircle /><div><h2>Plan action could not be confirmed</h2><p>{displayedActionError}</p><button onClick={() => setReload((value) => value + 1)}>Check saved plan history</button></div></div>}
    {missingPlan && <div className="section05-error" role="alert"><AlertCircle /> This plan is not available for this issue. <button onClick={() => selectView("overview", null)}>View latest</button></div>}
    {!plan && !missingPlan && !operationBusy && <div className="section05-empty"><Sparkles /><h2>No engineering plan has been generated for this issue.</h2><p>A completed analysis is required before a plan can be generated.</p><button className="section05-button section05-button--primary" disabled={!canGenerate || Boolean(requestedAnalysisId && !analyses.some((item) => item.id === requestedAnalysisId))} onClick={() => void generate(false)}>Generate Engineering Plan</button></div>}
    {operationBusy && <PlanGenerationState source="plan" />}
    {!operationBusy && generatedPlanId === plan?.id && <div className="section05-success" role="status"><Check size={26} /><div><h2>New plan version saved</h2><p>Review this exact version and approve it before starting a workflow.</p></div></div>}
    {!operationBusy && plan?.status === "failed" && <div className="section05-error" role="alert"><AlertCircle /><div><h2>Plan generation failed</h2><p>{plan.error_message ?? "The AI provider did not return a usable plan."}</p><button disabled={!canGenerate} onClick={() => void generate(true)}>Retry generation</button></div></div>}
    {(plan?.status === "pending" || plan?.status === "in_progress") && <div className="section05-running" role="status"><span className="section05-spinner" /> Plan generation is still running. Refresh to check its saved result.</div>}
    {!operationBusy && plan && completed && <>
      {view === "approved" && plan.approval_status === "approved" && <section className="section05-success"><Check size={30} /><div><h2>Plan approval has been saved</h2><p>The engineering plan is ready for execution. Workflow will not start automatically. Choose the next action below.</p></div></section>}
      <section className="section05-plan-strip"><div className="section05-plan-identity"><span className="section05-icon"><GitBranch /></span><div><strong>{issue.title}</strong><p>#{issue.number} · {repository?.full_name ?? (repository ? `${repository.owner}/${repository.name}` : "Repository unavailable")}</p><small>Source: {plan.model_used === "mock" ? "Deterministic mock" : plan.model_used} · {plan.source_branch ? `${plan.source_branch} @ ${plan.source_revision?.slice(0, 8) ?? "unverified"}` : "Legacy source not pinned"}</small></div></div><div><span>Effort · AI guidance</span><strong title={plan.review_details?.estimated_effort ?? undefined}>{plan.review_details?.estimated_effort ?? "Not recorded"}</strong></div><div><span>Tasks</span><strong>{plan.tasks.length}</strong></div><div><span>Confidence · AI self-assessment</span><strong>{planAnalysis?.confidence == null ? "Not recorded" : `${Math.round(planAnalysis.confidence * 100)}%`}</strong></div><div><span>Risk · AI assessment</span><strong>{risk ?? "Unknown"}</strong></div></section>
      {!isCurrent && <div className="section05-notice"><ShieldCheck size={17} /> This historical or stale plan can be reviewed, but it cannot authorize the current workflow.</div>}
      {view !== "review" && view !== "approved" && <nav className="section05-tabs" aria-label="Plan sections">{tabs.map((tab) => <button key={tab.view} className={view === tab.view ? "active" : ""} aria-current={view === tab.view ? "page" : undefined} onClick={() => selectView(tab.view)}>{tab.label}</button>)}</nav>}
      {view === "overview" && <><div className="section05-card-grid"><section className="section05-panel"><h2>Implementation Approach</h2><p>{plan.approach ?? plan.summary ?? "No approach recorded."}</p></section><section className="section05-panel"><h2>Key Objectives</h2><p>{plan.summary ?? "No summary recorded."}</p></section><section className="section05-panel"><h2>Business Impact & Risk</h2><p>{plan.review_details?.business_impact ?? "Not recorded for this historical plan."}</p><p>Risk rationale: {plan.review_details?.risk_rationale ?? "Not recorded."}</p></section><section className="section05-panel section05-files-panel"><div className="section05-files-heading"><div><h2>Required Files</h2><span>AI-proposed · repository checked</span></div><FileCode2 size={20} /></div><p>Possible files from this exact saved plan. They are suggestions only; the workflow verifies paths and content against its pinned repository revision before coding.</p>{plan.review_details?.required_files.length ? <ul>{plan.review_details.required_files.map((file) => <li key={file.path}><div><code>{file.path}</code>{file.requested_path && <small>Resolved from <code>{file.requested_path}</code></small>}<small>{file.rationale}</small>{file.resolution_status === "ambiguous" && <small>Matches: {file.resolution_matches?.join(", ")}</small>}</div><span className="section05-file-status">{file.action ? `${actionLabel(file.action)} · ` : ""}{file.relevance ? `${actionLabel(file.relevance)} relevance · ` : ""}{resolutionLabel(file)}</span></li>)}</ul> : <div className="section05-files-empty"><FileCode2 size={22} /><div><strong>File scope not yet determined</strong><p>The saved plan did not propose repository paths. Coding will remain blocked until repository evidence provides safe file scope.</p></div></div>}</section></div><div className="section05-bottom-actions"><button className="section05-button" onClick={() => selectView("tasks")}><ListTodo size={16} /> View Task Breakdown</button><button className="section05-button section05-button--primary" onClick={() => selectView(plan.approval_status === "approved" ? "approved" : "review")}>Review Plan <ChevronRight size={16} /></button></div></>}
      {view === "tasks" && <><div className="section05-task-summary"><ListTodo size={20} /><strong>{plan.tasks.length} proposed {plan.tasks.length === 1 ? "task" : "tasks"}</strong><span>Execution begins only after approval and an explicit workflow start.</span></div><TaskList tasks={plan.tasks} files={plan.review_details?.required_files ?? []} /><div className="section05-bottom-actions"><button className="section05-button" onClick={() => selectView("dependencies")}>View Dependencies</button><button className="section05-button section05-button--primary" onClick={() => selectView(plan.approval_status === "approved" ? "approved" : "review")}>Review Plan <ChevronRight size={16} /></button></div></>}
      {view === "dependencies" && <section className="section05-panel"><h2>Task Dependencies</h2>{plan.tasks.map((task) => <div className="section05-dependency" key={task.id}><strong>{task.id} · {task.title}</strong><span>{task.dependencies.length ? `Depends on: ${task.dependencies.join(", ")}` : "No prerequisites"}</span></div>)}</section>}
      {view === "testing" && <section className="section05-panel"><h2>Testing Strategy</h2>{plan.testing_strategy.length ? <ol>{plan.testing_strategy.map((item, index) => <li key={index}>{item}</li>)}</ol> : <p>No testing strategy recorded for this historical plan.</p>}</section>}
      {view === "implementation" && <div className="section05-card-grid"><section className="section05-panel"><h2>Implementation Approach</h2><p>{plan.approach ?? "Not recorded."}</p><h3>Business impact</h3><p>{plan.review_details?.business_impact ?? "Not recorded."}</p><h3>Estimated effort · AI guidance</h3><p>{plan.review_details?.estimated_effort ?? "Not recorded."}</p></section><section className="section05-panel"><h2>Recovery & File Scope</h2><p>{plan.review_details?.rollback_plan ?? "Rollback plan not recorded."}</p><p>Proposed file paths are AI suggestions until repository inspection verifies them.</p></section></div>}
      {view === "review" && <>{unresolvedScope && <div className="section05-error" role="alert">Repository file scope is unresolved. Generate a corrected plan version with verified full paths before approval.</div>}<div className="section05-review-grid"><section className="section05-panel"><h2>Implementation Tasks</h2><p>Review the saved tasks and their dependencies.</p><TaskList tasks={plan.tasks} files={plan.review_details?.required_files ?? []} compact /></section><div><section className="section05-panel"><h2>Testing Strategy</h2>{plan.testing_strategy.length ? <ol>{plan.testing_strategy.map((item, index) => <li key={index}>{item}</li>)}</ol> : <p>No strategy recorded.</p>}</section><section className="section05-panel"><h2>Business Impact & Risk</h2><p>{plan.review_details?.business_impact ?? "Not recorded."}</p><p>Implementation risk: {risk ?? "Unknown"}. {plan.review_details?.risk_rationale ?? "No rationale recorded."}</p></section><section className="section05-panel"><h2>Execution Notes</h2><p>Tasks must follow recorded dependencies. Code changes and GitHub publication keep separate authorization and review gates.</p><p>Rollback: {plan.review_details?.rollback_plan ?? "Not recorded."}</p></section></div></div><div className="section05-decision"><div><strong>Plan status: {plan.approval_status.replace("_", " ")}</strong><p>Only a current, completed plan with full review details may be approved.</p></div>{plan.approval_status === "awaiting_approval" ? <div className="section05-actions"><button className="section05-button section05-button--danger" disabled={!canDecide} onClick={() => setShowRejectConfirm(true)}><X size={16} /> Reject Plan</button><button className="section05-button section05-button--primary" disabled={!canDecide} onClick={approve}><Check size={16} /> Approve Plan</button></div> : plan.approval_status === "approved" ? <button className="section05-button section05-button--primary" onClick={() => selectView("approved")}>View Approved Plan</button> : <span>Rejected plans cannot execute. Generate a new plan from the latest analysis.</span>}</div></>}
      {view === "approved" && plan.approval_status === "approved" && <div className="section05-review-grid"><section className="section05-panel"><h2>Approved Task Snapshot</h2><p>{plan.tasks.length} saved tasks included in this approved plan. They have not been executed yet.</p>{plan.tasks.map((task, index) => <div className="section05-approved-task" key={task.id}><span>{index + 1}</span><div><strong>{task.title}</strong><p>{task.description}</p></div><em>Included in plan</em></div>)}</section><section className="section05-panel"><h2>Next Step</h2><p>The approved plan is ready to move into AI Workflow. Opening it requires your explicit action.</p><ol><li>Plan approved</li><li>Open AI Workflow</li><li>Track task progress</li><li>Review code and test results</li></ol><button className="section05-button section05-button--primary section05-wide" disabled={!canOpenWorkflow} onClick={() => navigate(basePath + "/workflow" + workflowLaunchSearch(plan.id))}><Bot size={18} /> Open AI Workflow</button><div className="section05-bottom-actions"><button className="section05-button" onClick={() => selectView("tasks")}>View Task Breakdown</button><button className="section05-button" onClick={() => selectView("overview")}>Back to Engineering Plan</button><Link className="section05-button" to={basePath + "/analysis"}>View Analysis</Link></div></section></div>}
      {view === "approved" && plan.approval_status !== "approved" && <div className="section05-error" role="alert"><AlertCircle /> This plan has not been approved. <button onClick={() => selectView("review")}>Review plan</button></div>}
    </>}
    <ConfirmDialog open={showRejectConfirm} title="Reject Engineering Plan?" message="The plan will not be sent for execution. Its analysis and tasks remain in history." confirmLabel="Reject Plan" cancelLabel="Cancel" tone="danger" onConfirm={reject} onCancel={() => setShowRejectConfirm(false)} />
    <ConfirmDialog open={showRegenerateConfirm} title="Generate a new plan version?" message="The approved plan will remain unchanged in history. The new plan will require a fresh human review and approval." confirmLabel="Generate new version" cancelLabel="Cancel" onConfirm={() => { setShowRegenerateConfirm(false); void generate(true); }} onCancel={() => setShowRegenerateConfirm(false)} />
  </div>;
}

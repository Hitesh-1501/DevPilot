import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, ArrowRight, BookOpenCheck, BrainCircuit, ChevronRight, ClipboardList, Eye, FileSearch, Layers, Lightbulb, ListChecks, LockKeyhole, Play, RefreshCw, ShieldCheck, Sparkles } from "lucide-react";
import { getIssue, type Issue } from "../api/issuesApi";
import { acceptPrivateAIDataAuthorization, analyzeIssue, getPrivateAIDataAuthorization, listAnalyses, type IssueAnalysis, type PrivateAIDataAuthorization } from "../api/analysisApi";
import { generateEngineeringPlan, listEngineeringPlans, type EngineeringPlan } from "../api/engineeringPlanApi";
import { aiError } from "../utils/aiError";
import { SeverityBadge, StatusBadge } from "../components/Badge";
import { ErrorState } from "../components/AsyncState";
import { IssueMarkdown } from "../components/IssueMarkdown";
import { PlanGenerationState } from "../components/PlanGenerationState";
import { AIWorkingState } from "../../../components/AIWorkingState";
import { PlanningWorkspaceSkeleton } from "../components/PlanningWorkspaceSkeleton";
import { SimilarSolutionsPanel } from "../components/SimilarSolutionsPanel";
import "../styles/issues-shared.css";
import "../styles/analysis-plan-workspace.css";

export default function AIAnalysisPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const selectedId = params.get("analysis");
  const fixtureMode = import.meta.env.DEV ? params.get("fixture") : null;
  const requestContext = useRef(0);
  const inFlight = useRef(false);
  const planInFlight = useRef(false);
  const authorizationInFlight = useRef<number | null>(null);
  const [issue, setIssue] = useState<Issue | null>(null);
  const [history, setHistory] = useState<IssueAnalysis[]>([]);
  const [planHistory, setPlanHistory] = useState<EngineeringPlan[]>([]);
  const [reload, setReload] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const [planning, setPlanning] = useState(false);
  const [planError, setPlanError] = useState<string | null>(null);
  const [privateAuthorization, setPrivateAuthorization] = useState<PrivateAIDataAuthorization | null>(null);
  const [authorizingPrivateData, setAuthorizingPrivateData] = useState(false);
  const [reusableKnowledgeIds, setReusableKnowledgeIds] = useState<string[]>([]);
  const applyReusableKnowledge = useCallback((knowledgeIds: string[]) => setReusableKnowledgeIds(knowledgeIds), []);

  useEffect(() => {
    let mounted = true;
    const context = ++requestContext.current;
    setLoading(true);
    setError(null);
    setAnalyzeError(null);
    setPlanError(null);
    setPrivateAuthorization(null);
    setAuthorizingPrivateData(false);
    setReusableKnowledgeIds([]);
    Promise.all([
      getIssue(repositoryId, Number(issueNumber)),
      listAnalyses(repositoryId, Number(issueNumber)),
      listEngineeringPlans(repositoryId, Number(issueNumber)),
      getPrivateAIDataAuthorization(repositoryId),
    ])
      .then(([issueResult, analyses, plans, authorization]) => {
        if (!mounted || context !== requestContext.current) return;
        setIssue(issueResult);
        setHistory(analyses);
        setPlanHistory(plans);
        setPrivateAuthorization(authorization);
      })
      .catch((err: unknown) => { if (mounted) setError(aiError(err, "Unable to load this issue.")); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; requestContext.current += 1; };
  }, [repositoryId, issueNumber, reload]);

  const runAnalysis = async () => {
    if (fixtureMode === "loading" || fixtureMode === "error") {
      setParams(selectedId ? { analysis: selectedId } : {});
      return;
    }
    if (inFlight.current || planInFlight.current) return;
    inFlight.current = true;
    const context = requestContext.current;
    setAnalyzing(true);
    setAnalyzeError(null);
    try {
      if (privateAuthorization?.required && !privateAuthorization.accepted) {
        setAnalyzeError("Review and accept the private AI data disclosure before running analysis.");
        return;
      }
      const result = await analyzeIssue(repositoryId, Number(issueNumber), privateAuthorization?.authorization_id ?? null, reusableKnowledgeIds);
      if (context !== requestContext.current) return;
      setHistory((previous) => [result, ...previous.filter((item) => item.id !== result.id)]);
      setParams({ analysis: result.id });
    } catch (err: unknown) {
      if (context !== requestContext.current) return;
      setAnalyzeError(aiError(err, "Analysis failed. Refresh to check for a saved result before retrying."));
    } finally {
      inFlight.current = false;
      if (context === requestContext.current) setAnalyzing(false);
    }
  };

  const acceptPrivateDisclosure = async () => {
    const context = requestContext.current;
    if (authorizationInFlight.current === context || analyzing || planning) return;
    authorizationInFlight.current = context;
    setAuthorizingPrivateData(true);
    setAnalyzeError(null);
    try {
      const authorization = await acceptPrivateAIDataAuthorization(repositoryId);
      if (context !== requestContext.current) return;
      setPrivateAuthorization(authorization);
    } catch (err: unknown) {
      if (context !== requestContext.current) return;
      setAnalyzeError(aiError(err, "Unable to save private AI authorization."));
    } finally {
      if (authorizationInFlight.current === context) authorizationInFlight.current = null;
      if (context === requestContext.current) setAuthorizingPrivateData(false);
    }
  };

  const generatePlan = async () => {
    const current = selectedId ? history.find((item) => item.id === selectedId) : history[0];
    if (planInFlight.current || current?.status !== "completed" || current.id !== history[0]?.id) return;
    planInFlight.current = true;
    const context = requestContext.current;
    setPlanning(true);
    setPlanError(null);
    try {
      const plan = await generateEngineeringPlan(repositoryId, Number(issueNumber), current.id);
      if (context === requestContext.current) navigate(`/issues/${repositoryId}/${issueNumber}/engineering-plan?plan=${plan.id}`);
    } catch (err: unknown) {
      if (context === requestContext.current) setPlanError(aiError(err, "Plan generation failed. Refresh and check saved plans before retrying."));
    } finally {
      planInFlight.current = false;
      if (context === requestContext.current) setPlanning(false);
    }
  };

  if (loading && !issue) return <PlanningWorkspaceSkeleton label="Loading saved issue analysis…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} onRetry={() => setReload((value) => value + 1)} />;
  const analysis = selectedId ? history.find((item) => item.id === selectedId) : history[0];
  const savedPlan = analysis
    ? planHistory.find((item) => item.analysis_id === analysis.id)
    : undefined;
  const missingSelection = Boolean(selectedId && !analysis);
  const running = fixtureMode === "loading" || analyzing || analysis?.status === "pending" || analysis?.status === "in_progress";
  const failed = fixtureMode === "error" || Boolean(analyzeError || analysis?.status === "failed");
  const completed = analysis?.status === "completed" && !running && !failed;
  const failureMessage = fixtureMode === "error"
    ? "The AI provider did not return a usable analysis. No result was saved as completed."
    : analyzeError ?? analysis?.error_message ?? "The latest analysis did not complete.";
  const issuePath = `/issues/${repositoryId}/${issue.number}`;

  return <div className="section05-page section05-analysis">
    <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
      <Link to={`/repositories/${repositoryId}/issues`}>Issues</Link><ChevronRight size={14} aria-hidden="true" />
      <Link to={issuePath}>#{issue.number}</Link><ChevronRight size={14} aria-hidden="true" /><span>AI Analysis</span>
    </nav>
    <header className="section05-header">
      <div><h1><Sparkles aria-hidden="true" /> AI Analysis</h1><p>AI-powered analysis of the issue to identify possible causes and solutions.</p></div>
      <div className="section05-actions">
        {running && <span className="section05-pill section05-pill--running" role="status">Running</span>}
        <Link className="section05-button" to={issuePath}><Eye size={17} /> View Issue</Link>
        {failed && <button className="section05-button section05-button--primary" onClick={runAnalysis} disabled={analyzing || planning}><RefreshCw size={17} /> Retry Analysis</button>}
        {completed && savedPlan && <button className="section05-button section05-button--primary" onClick={() => navigate(`${issuePath}/engineering-plan?plan=${savedPlan.id}`)} disabled={planning}><Eye size={17} /> View Engineering Plan <ChevronRight size={17} /></button>}
        {completed && !savedPlan && analysis?.id === history[0]?.id && <button className="section05-button section05-button--primary" onClick={generatePlan} disabled={planning}><Sparkles size={17} /> {planning ? "Generating Plan…" : "Generate Engineering Plan"} <ChevronRight size={17} /></button>}
      </div>
    </header>
    <section className="section05-toolbar" aria-label="Analysis controls">
      <label htmlFor="analysis-history">Analysis history</label>
      <select id="analysis-history" value={analysis?.id ?? ""} disabled={analyzing || planning || history.length === 0} onChange={(event) => { setParams({ analysis: event.target.value }); setAnalyzeError(null); }}>
        {history.length === 0 && <option value="">No analyses yet</option>}
        {history.map((item, index) => <option key={item.id} value={item.id}>{index === 0 ? "Latest · " : ""}{new Date(item.created_at).toLocaleString()} · {item.status} · {item.model_used}</option>)}
      </select>
      <button className="section05-button" onClick={runAnalysis} disabled={running || planning}><Play size={16} /> Run new analysis</button>
      <button className="section05-button" onClick={() => setReload((value) => value + 1)} disabled={analyzing || planning}><RefreshCw size={16} /> Refresh</button>
    </section>
    {missingSelection && <div className="section05-error" role="alert"><AlertCircle /> This analysis is not available for this issue. <button onClick={() => setParams({})}>View latest</button></div>}
    {planError && <div className="section05-error" role="alert"><AlertCircle /> {planError} <Link to={`${issuePath}/engineering-plan`}>View saved plans</Link></div>}
    {privateAuthorization?.required && <section className={`section05-private-disclosure ${privateAuthorization.accepted ? "is-accepted" : ""}`} aria-labelledby="private-ai-disclosure-title">
      <span className="section05-private-disclosure__icon">{privateAuthorization.accepted ? <ShieldCheck /> : <LockKeyhole />}</span>
      <div>
        <span className="section05-kicker">Private repository</span>
        <h2 id="private-ai-disclosure-title">{privateAuthorization.accepted ? "Private AI data authorization recorded" : "Review private AI data use"}</h2>
        <p>DevPilot may send the following private repository content to the configured external provider <strong>{privateAuthorization.provider_identifier}</strong> to perform analysis and approved workflow actions. DevPilot does not make provider retention or training claims.</p>
        <ul>{privateAuthorization.data_categories.map((category) => <li key={category}>{category}</li>)}</ul>
        {privateAuthorization.accepted ? <small>Authorization is bound to this DevPilot user, GitHub account, repository and configured provider{privateAuthorization.accepted_at ? ` · ${new Date(privateAuthorization.accepted_at).toLocaleString()}` : ""}.</small> : <button type="button" className="section05-button section05-button--primary" onClick={acceptPrivateDisclosure} disabled={authorizingPrivateData || analyzing || planning}><ShieldCheck size={17} />{authorizingPrivateData ? "Saving authorization…" : "I understand and authorize"}</button>}
      </div>
    </section>}
    {!planning && !running && <SimilarSolutionsPanel key={`${repositoryId}:${issueNumber}:${reload}`} repositoryId={repositoryId} issueNumber={Number(issueNumber)} disabled={analyzing || planning || (privateAuthorization?.required && !privateAuthorization.accepted)} onApplied={applyReusableKnowledge} />}
    {planning && <PlanGenerationState source="analysis" />}
    {!planning && running && <AIWorkingState heading="Analyzing repository issue" description="The AI request is processing the synchronized issue context." detail={fixtureMode === "loading" ? "Deterministic development fixture; no AI provider was called." : "No completion percentage is supplied. Refresh can check the persisted result."} />}
    {failed && <div className="section05-error" role="alert"><AlertCircle size={34} /><div><h2>Analysis failed</h2><p>{failureMessage}</p><small>{fixtureMode === "error" ? "Deterministic development fixture; no AI provider was called." : analyzeError ? "Refresh to check for a newly saved run." : `Model: ${analysis?.model_used ?? "Unavailable"} · ${analysis?.created_at ? new Date(analysis.created_at).toLocaleString() : "No saved run time"}`}</small></div></div>}
    {!planning && (running || completed || failed) && <div className="section05-analysis-grid">
      <aside className="section05-panel section05-context">
        <div className="section05-panel-heading"><span className="section05-icon"><ClipboardList /></span><div><span className="section05-kicker">Reported evidence</span><h2>Issue Context</h2></div></div>
        <div className="section05-issue-heading"><strong>#{issue.number} &nbsp; {issue.title}</strong><StatusBadge state={issue.state} /></div>
        <p className="section05-muted">Synchronized GitHub issue text. It is reported context, not verified repository evidence.</p>
        {issue.body?.trim() ? <IssueMarkdown value={issue.body} /> : <p>No description provided.</p>}
      </aside>
      <section className="section05-panel section05-findings">
        <div className="section05-panel-heading"><span className="section05-icon section05-icon--blue"><BrainCircuit /></span><div><span className="section05-kicker">{failed ? "Analysis error" : "AI inference"}</span><h2>{failed ? "Error Details" : "Analysis Findings"}</h2></div></div>
        {running ? <div className="section05-skeleton" role="status" aria-label="Analysis in progress"><i /><i /><i /><i /><i /></div> : failed ? <div className="section05-inset"><h3>Run could not complete</h3><p>{failureMessage}</p><p>Check the issue text and connection before trying again.</p></div> : completed && analysis ? <>
          <div className="section05-inset"><h3><ClipboardList size={16} /> Summary</h3><p>{analysis.problem_summary ?? "No summary returned."}</p></div>
          <div className="section05-signals"><div className="section05-inset"><h3>Severity</h3><SeverityBadge severity={analysis.severity} /></div><div className="section05-inset"><h3>Confidence · AI self-assessment</h3><strong>{analysis.confidence == null ? "Not recorded" : `${Math.round(analysis.confidence * 100)}%`}</strong>{analysis.confidence != null && <progress max="1" value={analysis.confidence} aria-label="AI self-assessed confidence" />}</div></div>
          <div className="section05-inset"><h3><Lightbulb size={16} /> Possible Cause</h3><p>{analysis.possible_cause ?? "No cause returned."}</p><h3><Layers size={16} /> Affected Areas</h3><p className="section05-muted">AI suggestions only. Paths here have not been checked against the repository.</p><div className="section05-chips">{analysis.affected_areas.length ? analysis.affected_areas.map((area) => <span key={area}>{area}</span>) : <span>None identified</span>}</div></div>
          <div className="section05-inset"><h3><ListChecks size={16} /> Recommendations</h3>{analysis.recommendations.length ? <ol>{analysis.recommendations.map((item, index) => <li key={index}>{item}</li>)}</ol> : <p>No recommendations returned.</p>}</div>
          {analysis.reusable_knowledge?.length > 0 && <div className="section05-inset section05-reused-knowledge"><h3><BookOpenCheck size={16} /> Reused solution evidence</h3><p className="section05-muted">Explicitly selected, untrusted supplemental context used by this saved analysis.</p><ul>{analysis.reusable_knowledge.map((item, index) => <li key={item.knowledge_id ?? index}><strong>{item.issue_number ? `#${item.issue_number} ` : ""}{item.issue_title ?? "Reviewed solution"}</strong><span>{item.score != null ? `${item.score}% deterministic match` : "Reviewed repository evidence"}</span><code>{item.evidence_digest?.slice(0, 12) ?? "evidence digest unavailable"}</code></li>)}</ul></div>}
          <p className="section05-source">Source: {analysis.model_used === "mock" ? "Deterministic mock; no AI provider called" : analysis.model_used}. Repository base: {analysis.source_branch ? `${analysis.source_branch} @ ${analysis.source_revision?.slice(0, 8) ?? "unverified"}` : "legacy record — not pinned"}. Confidence is not a measured probability or guarantee.</p>
        </> : null}
      </section>
    </div>}
    {!analysis && !running && !failed && !missingSelection && <section className="section05-empty section05-analysis-empty">
      <div className="section05-empty-visual" aria-hidden="true"><BrainCircuit /><span><FileSearch /></span><i /></div>
      <span className="section05-kicker">Issue intelligence</span>
      <h2>Understand the issue before planning changes</h2>
      <p>AI Analysis summarizes the reported problem, suggests possible causes and identifies likely affected areas. Its findings remain AI guidance until repository evidence verifies them.</p>
      <div className="section05-empty-steps" aria-label="Analysis output"><span><Lightbulb />Possible cause</span><span><Layers />Affected areas</span><span><ListChecks />Recommendations</span></div>
      <button className="section05-button section05-button--primary" onClick={runAnalysis} disabled={analyzing || planning}><Sparkles size={17} /> Analyze this issue <ArrowRight size={16} /></button>
    </section>}
  </div>;
}

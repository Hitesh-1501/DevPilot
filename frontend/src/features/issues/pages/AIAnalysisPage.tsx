import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  ChevronRight,
  ClipboardCheck,
  Eye,
  Layers,
  ListChecks,
  Sparkles,
} from "lucide-react";

import { getIssue, type Issue } from "../api/issuesApi";
import { analyzeIssue, listAnalyses, type IssueAnalysis } from "../api/analysisApi";
import { aiError } from "../utils/aiError";
import { PriorityBadge, SeverityBadge, StatusBadge } from "../components/Badge";
import { ErrorState, LoadingState } from "../components/AsyncState";
import { derivePriorityFromLabels } from "../utils/priority";
import "../styles/issues-shared.css";
import "../styles/ai-analysis.css";

export default function AIAnalysisPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();
  const requestContext = useRef(0);

  const [issue, setIssue] = useState<Issue | null>(null);
  const [analysis, setAnalysis] = useState<IssueAnalysis | null>(null);
  const [history, setHistory] = useState<IssueAnalysis[]>([]);
  const [reload, setReload] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    requestContext.current += 1;
    setAnalyzing(false);
    setAnalyzeError(null);
    setLoading(true);
    setError(null);

    Promise.all([
      getIssue(repositoryId, Number(issueNumber)),
      listAnalyses(repositoryId, Number(issueNumber)),
    ])
      .then(([issueResult, analysisResult]) => {
        if (!mounted) return;
        setIssue(issueResult);
        setHistory(analysisResult);
        setAnalysis(analysisResult[0] ?? null);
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

  const runAnalysis = async () => {
    const context = requestContext.current;
    if (analyzing) return;
    setAnalyzing(true);
    setAnalyzeError(null);

    try {
      const result = await analyzeIssue(repositoryId, Number(issueNumber));
      if (context !== requestContext.current) return;
      setAnalysis(result);
      setHistory((previous) => [result, ...previous]);
    } catch (err: unknown) {
      if (context !== requestContext.current) return;
      setAnalyzeError(aiError(err, "Analysis failed. Try again in a moment."));
    } finally {
      if (context === requestContext.current) setAnalyzing(false);
    }
  };

  if (loading) return <LoadingState label="Loading issue…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} onRetry={() => setReload((n) => n + 1)} />;

  const hasCompletedAnalysis = analysis?.status === "completed";

  return (
    <div className="ai-analysis-page">
      <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
        <Link to={`/repositories/${repositoryId}/issues`}>Issues</Link>
        <ChevronRight size={14} aria-hidden="true" />
        <span>#{issue.number}</span>
        <ChevronRight size={14} aria-hidden="true" />
        <span>AI Analysis</span>
      </nav>

      <div className="ai-analysis-header">
        <div>
          <h1>
            <Sparkles size={22} aria-hidden="true" />
            AI Analysis
          </h1>
          <p>AI-powered analysis of the issue to identify root cause and possible solutions.</p>
        </div>

        <div className="ai-analysis-header__actions">
          <button
            type="button"
            className="issue-detail-action"
            onClick={() => navigate(`/issues/${repositoryId}/${issue.number}`)}
          >
            <Eye size={15} aria-hidden="true" />
            View Issue
          </button>

          <button
            type="button"
            className="issue-detail-action issue-detail-action--primary"
            disabled={!hasCompletedAnalysis || analyzing || analysis?.id !== history[0]?.id}
            onClick={() =>
              navigate(`/issues/${repositoryId}/${issue.number}/engineering-plan`)
            }
          >
            Generate Engineering Plan
            <ChevronRight size={15} aria-hidden="true" />
          </button>
        </div>
      </div>

      {history.length > 0 && (
        <section className="ai-analysis-card ai-review-history">
          <label htmlFor="analysis-history">Analysis history</label>
          <select id="analysis-history" value={analysis?.id ?? ""} disabled={analyzing}
            onChange={(event) => { setAnalysis(history.find((item) => item.id === event.target.value) ?? null); setAnalyzeError(null); }}>
            {history.map((item, index) => <option key={item.id} value={item.id}>
              {index === 0 ? "Latest · " : ""}{new Date(item.created_at).toLocaleString()} · {item.status} · {item.model_used}
            </option>)}
          </select>
          <button type="button" className="issue-detail-action" disabled={analyzing} onClick={runAnalysis}>Run new analysis</button>
          <button type="button" className="issue-detail-action" disabled={analyzing} onClick={() => setReload((n) => n + 1)}>Refresh</button>
        </section>
      )}

      {!analysis && !analyzing && (
        <div className="ai-analysis-empty">
          <Sparkles size={32} aria-hidden="true" />
          <strong>This issue hasn't been analyzed yet</strong>
          <p>Run an AI analysis to get a summary, likely cause, severity, and recommendations.</p>
          <button type="button" className="ai-analysis-cta" onClick={runAnalysis}>
            <Sparkles size={16} aria-hidden="true" />
            Analyze Issue
          </button>
        </div>
      )}

      {analyzing && (
        <div className="ai-analysis-empty">
          <Sparkles size={32} className="ai-analysis-spin" aria-hidden="true" />
          <strong>Analyzing issue…</strong>
          <p>This usually takes a few seconds.</p>
        </div>
      )}

      {analyzeError && (
        <div className="ai-analysis-alert" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          {analyzeError}
        </div>
      )}

      {analysis && hasCompletedAnalysis && !analyzing && (
        <div className="ai-analysis-grid">
          <aside className="ai-analysis-card ai-analysis-context">
            <span className="ai-analysis-kicker">Reported evidence</span>
            <h2>Issue context</h2>
            <p>Current synchronized issue text. Reports are not verified repository evidence.</p>
            <div className="ai-analysis-context-heading">
              <span>#{issue.number}</span>
              <strong>{issue.title}</strong>
            </div>
            <div className="ai-analysis-context-badges">
              <StatusBadge state={issue.state} />
              <PriorityBadge priority={derivePriorityFromLabels(issue.labels)} />
            </div>
            <p>{issue.body?.trim() ? issue.body : "No description provided."}</p>

          </aside>

          <section className="ai-analysis-card ai-analysis-findings">
            <span className="ai-analysis-kicker">AI inference</span>
            <h2>Analysis findings</h2>
            <div className="ai-analysis-findings__summary">
              <h3><ClipboardCheck size={15} aria-hidden="true" /> Summary</h3>
              <p>{analysis.problem_summary}</p>
            </div>
            <div className="ai-analysis-findings__signals">
              <div><span>Severity</span><SeverityBadge severity={analysis.severity} /></div>
              <div><span>Confidence · AI self-assessment</span><strong>{analysis.confidence == null ? "Not recorded" : `${Math.round(analysis.confidence * 100)}%`}</strong></div>
            </div>
            <p className="ai-analysis-disclaimer">Confidence is not a measured probability or guarantee. Source: {analysis.model_used === "mock" ? "Deterministic mock · no AI provider called" : analysis.model_used}.</p>
            <h3><AlertCircle size={15} aria-hidden="true" /> Possible cause</h3>
            <p>{analysis.possible_cause}</p>

            <h3>
              <Layers size={15} aria-hidden="true" />
              Affected Areas
            </h3>
            <p>AI suggestions only. File paths mentioned here have not been checked against the repository.</p>
            {analysis.affected_areas.length > 0 ? (
              <div className="ai-analysis-affected">
                {analysis.affected_areas.map((area) => (
                  <span key={area} className="issue-label-chip">
                    {area}
                  </span>
                ))}
              </div>
            ) : (
              <p className="issue-detail-empty">No specific areas identified.</p>
            )}

            <h3>
              <ListChecks size={15} aria-hidden="true" />
              Recommendations
            </h3>
            {analysis.recommendations.length > 0 ? (
              <ol className="ai-analysis-recommendations">
                {analysis.recommendations.map((recommendation, index) => (
                  <li key={index}>{recommendation}</li>
                ))}
              </ol>
            ) : (
              <p className="issue-detail-empty">No recommendations generated.</p>
            )}
          </section>
        </div>
      )}

      {analysis?.status === "failed" && !analyzing && (
        <ErrorState
          message={analysis.error_message ?? "The last analysis failed."}
          onRetry={runAnalysis}
        />
      )}
      {(analysis?.status === "pending" || analysis?.status === "in_progress") && !analyzing &&
        <ErrorState message="Analysis is still running. Refresh to check its saved result." onRetry={() => setReload((n) => n + 1)} />}
    </div>
  );
}

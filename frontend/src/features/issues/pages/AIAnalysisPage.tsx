import { useEffect, useState } from "react";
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
import { analyzeIssue, getLatestAnalysis, type IssueAnalysis } from "../api/analysisApi";
import { PriorityBadge, SeverityBadge, StatusBadge } from "../components/Badge";
import { ErrorState, LoadingState } from "../components/AsyncState";
import { derivePriorityFromLabels } from "../utils/priority";
import "../styles/issues-shared.css";
import "../styles/ai-analysis.css";

export default function AIAnalysisPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();

  const [issue, setIssue] = useState<Issue | null>(null);
  const [analysis, setAnalysis] = useState<IssueAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError(null);

    Promise.all([
      getIssue(repositoryId, Number(issueNumber)),
      getLatestAnalysis(repositoryId, Number(issueNumber)),
    ])
      .then(([issueResult, analysisResult]) => {
        if (!mounted) return;
        setIssue(issueResult);
        setAnalysis(analysisResult);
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

  const runAnalysis = async () => {
    setAnalyzing(true);
    setAnalyzeError(null);

    try {
      const result = await analyzeIssue(repositoryId, Number(issueNumber));
      setAnalysis(result);

      if (result.status === "failed") {
        setAnalyzeError(
          result.error_message ?? "Analysis failed. You can try again.",
        );
      }
    } catch {
      setAnalyzeError("Analysis failed. Try again in a moment.");
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <LoadingState label="Loading issue…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} />;

  const hasCompletedAnalysis = analysis?.status === "completed";

  return (
    <div className="ai-analysis-page">
      <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
        <Link to="/issues">Issues</Link>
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
            disabled={!hasCompletedAnalysis}
            onClick={() =>
              navigate(`/issues/${repositoryId}/${issue.number}/engineering-plan`)
            }
          >
            Generate Engineering Plan
            <ChevronRight size={15} aria-hidden="true" />
          </button>
        </div>
      </div>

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
        <div className="ai-analysis-alert">
          <AlertCircle size={16} aria-hidden="true" />
          {analyzeError}
        </div>
      )}

      {analysis && hasCompletedAnalysis && !analyzing && (
        <div className="ai-analysis-grid">
          <section className="ai-analysis-card">
            <h2>Issue Context</h2>
            <div className="ai-analysis-context-heading">
              <span>#{issue.number}</span>
              <strong>{issue.title}</strong>
            </div>
            <div className="ai-analysis-context-badges">
              <StatusBadge state={issue.state} />
              <PriorityBadge priority={derivePriorityFromLabels(issue.labels)} />
            </div>
            <p>{issue.body?.trim() ? issue.body : "No description provided."}</p>

            <h3>
              <ClipboardCheck size={15} aria-hidden="true" />
              Analysis Summary
            </h3>
            <p>{analysis.problem_summary}</p>

            <h3>
              <AlertCircle size={15} aria-hidden="true" />
              Severity
            </h3>
            <SeverityBadge severity={analysis.severity} />
          </section>

          <section className="ai-analysis-card">
            <h2>Possible Cause</h2>
            <p>{analysis.possible_cause}</p>

            <h3>
              <Layers size={15} aria-hidden="true" />
              Affected Areas
            </h3>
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
    </div>
  );
}

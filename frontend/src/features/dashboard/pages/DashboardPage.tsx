import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, BarChart3, CircleCheck, FileSearch, FolderOpen, GitBranch, RefreshCw, Sparkles } from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { getDashboard, type DashboardData } from "../../application/api/applicationApi";
import { formatTimeAgo } from "../../issues/utils/formatTime";
import { RepositoryCard } from "../components/RepositoryCard";
import "../styles/dashboard.css";

const workflowTone = (status: string) =>
  status === "completed" ? "success" :
  status === "failed" ? "error" :
  status === "cancelled" ? "warning" :
  status === "running" || status === "ready_for_execution" ? "info" : "neutral";

export default function DashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await getDashboard());
    } catch (reason) {
      setData(null);
      setError(getApiErrorMessage(reason, "Dashboard data is unavailable."));
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const count = (value?: number) => loading ? "…" : data ? String(value ?? 0) : "—";
  const activeRun = data?.recent_workflows.find((run) =>
    run.status === "running" || run.status === "ready_for_execution",
  );
  const openRun = (run: { repository_id: string; issue_number: number; id: string }) =>
    navigate(`/issues/${run.repository_id}/${run.issue_number}/workflow?runId=${encodeURIComponent(run.id)}`);

  return (
    <div className="dashboard-page">
      <header className="dashboard-heading">
        <div><h1>Dashboard</h1><p>Overview of your repositories and AI engineering work.</p></div>
        <button type="button" className="dashboard-primary-action" onClick={() => navigate("/issues")}>
          <Sparkles size={18} aria-hidden="true" /> Analyze issue <ArrowRight size={17} aria-hidden="true" />
        </button>
      </header>

      {error && <div className="dashboard-alert" role="alert"><span>{error}</span><button type="button" onClick={() => void load()}><RefreshCw size={15} aria-hidden="true" /> Retry</button></div>}

      <section className="dashboard-metrics" aria-label="Persisted workspace totals">
        <button type="button" onClick={() => navigate("/repositories")}><span className="dashboard-metric-icon dashboard-metric-icon--purple"><FolderOpen size={22} aria-hidden="true" /></span><span><small>Connected repositories</small><strong>{count(data?.repository_count)}</strong></span><ArrowRight size={16} aria-hidden="true" /></button>
        <button type="button" onClick={() => navigate("/issues")}><span className="dashboard-metric-icon dashboard-metric-icon--blue"><FileSearch size={22} aria-hidden="true" /></span><span><small>Open issues</small><strong>{count(data?.open_issue_count)}</strong></span><ArrowRight size={16} aria-hidden="true" /></button>
        <button type="button" onClick={() => navigate("/engineering-plan")}><span className="dashboard-metric-icon dashboard-metric-icon--cyan"><GitBranch size={22} aria-hidden="true" /></span><span><small>Workflow runs</small><strong>{count(data?.workflow_count)}</strong></span><ArrowRight size={16} aria-hidden="true" /></button>
        <button type="button" onClick={() => navigate("/reports")}><span className="dashboard-metric-icon dashboard-metric-icon--green"><CircleCheck size={22} aria-hidden="true" /></span><span><small>Completed workflows</small><strong>{count(data?.workflow_status_counts.completed)}</strong></span><ArrowRight size={16} aria-hidden="true" /></button>
      </section>

      <div className="dashboard-content-grid">
        <div className="dashboard-column">
          <section className="dashboard-panel dashboard-panel--repositories" aria-labelledby="dashboard-repositories">
            <div className="dashboard-panel-heading"><div><FolderOpen size={19} aria-hidden="true" /><h2 id="dashboard-repositories">Connected repositories</h2></div><button type="button" onClick={() => navigate("/repositories")}>View all <ArrowRight size={15} aria-hidden="true" /></button></div>
            {loading ? <p className="dashboard-empty">Loading repositories…</p> : !data ? <p className="dashboard-empty">Repository records are unavailable.</p> : !data.recent_repositories.length ? (
              <div className="dashboard-empty dashboard-empty--action"><strong>No repositories yet</strong><p>Sync repositories already authorized through GitHub.</p><button type="button" onClick={() => navigate("/repositories")}>Open repositories</button></div>
            ) : <div className="dashboard-repository-list">{data.recent_repositories.map((repository) =>
              <RepositoryCard key={repository.id} name={repository.full_name} description={repository.description?.trim() || "No description provided."} branch={repository.default_branch} language={repository.language} visibility={repository.visibility} onView={() => navigate(`/repositories/${repository.id}`)} />,
            )}</div>}
          </section>

          <section className="dashboard-panel dashboard-panel--issues" aria-labelledby="dashboard-issues">
            <div className="dashboard-panel-heading"><div><FileSearch size={19} aria-hidden="true" /><h2 id="dashboard-issues">Recent issues</h2></div><button type="button" onClick={() => navigate("/issues")}>View all <ArrowRight size={15} aria-hidden="true" /></button></div>
            {loading ? <p className="dashboard-empty">Loading issues…</p> : !data ? <p className="dashboard-empty">Issue activity is unavailable.</p> : !data.recent_issues.length ? <p className="dashboard-empty">No synchronized issues yet.</p> : (
              <div className="dashboard-issue-list">
                <div className="dashboard-issue-list__header"><span>Issue</span><span>Repository</span><span>Status</span><span>Updated</span></div>
                {data.recent_issues.map((issue) => <button type="button" className="dashboard-issue-row" key={`${issue.repository_id}-${issue.number}`} onClick={() => navigate(`/issues/${issue.repository_id}/${issue.number}`)}>
                  <strong>#{issue.number} {issue.title}</strong><span>{issue.repository_full_name}</span><em className={`dashboard-status dashboard-status--${issue.state === "open" ? "success" : "neutral"}`}>{issue.state}</em><time dateTime={issue.updated_at}>{formatTimeAgo(issue.updated_at)}</time>
                </button>)}
              </div>
            )}
          </section>
        </div>

        <div className="dashboard-column">
          <section className="dashboard-panel dashboard-panel--workflows" aria-labelledby="dashboard-workflows">
            <div className="dashboard-panel-heading"><div><GitBranch size={19} aria-hidden="true" /><h2 id="dashboard-workflows">Recent workflows</h2></div><button type="button" onClick={() => navigate("/engineering-plan")}>View all <ArrowRight size={15} aria-hidden="true" /></button></div>
            {loading ? <p className="dashboard-empty">Loading workflows…</p> : !data ? <p className="dashboard-empty">Workflow activity is unavailable.</p> : !data.recent_workflows.length ? <p className="dashboard-empty">No workflow runs yet. Approved plans will appear here.</p> : (
              <div className="dashboard-workflow-list">{data.recent_workflows.map((run) =>
                <button type="button" className="dashboard-workflow-row" key={run.id} onClick={() => openRun(run)}>
                  <span className="dashboard-workflow-row__icon"><GitBranch size={17} aria-hidden="true" /></span>
                  <span className="dashboard-workflow-row__body"><strong>#{run.issue_number} {run.issue_title}</strong><small>{run.repository_full_name} · {run.completed_tasks}/{run.task_count} tasks</small></span>
                  <span className="dashboard-workflow-row__meta"><span className={`dashboard-status dashboard-status--${workflowTone(run.status)}`}>{run.status.replaceAll("_", " ")}</span><time dateTime={run.updated_at}>{formatTimeAgo(run.updated_at)}</time></span>
                </button>,
              )}</div>
            )}
          </section>

          <aside className="dashboard-side" aria-label="Quick actions">
            <section className="dashboard-panel dashboard-panel--actions">
              <div className="dashboard-panel-heading"><div><Sparkles size={19} aria-hidden="true" /><h2>Quick actions</h2></div></div>
              <div className="dashboard-action-grid">
                <button type="button" onClick={() => navigate("/repositories")}><FolderOpen size={18} aria-hidden="true" /><span><strong>Browse repositories</strong><small>View authorized GitHub repositories</small></span><ArrowRight size={16} aria-hidden="true" /></button>
                <button type="button" onClick={() => navigate("/issues")}><FileSearch size={18} aria-hidden="true" /><span><strong>Review issues</strong><small>Open a synchronized issue for analysis</small></span><ArrowRight size={16} aria-hidden="true" /></button>
                <button type="button" onClick={() => navigate("/engineering-plan")}><GitBranch size={18} aria-hidden="true" /><span><strong>View workflows</strong><small>Resume approved engineering work</small></span><ArrowRight size={16} aria-hidden="true" /></button>
                <button type="button" onClick={() => navigate("/reports")}><BarChart3 size={18} aria-hidden="true" /><span><strong>Open reports</strong><small>Review persisted workflow history</small></span><ArrowRight size={16} aria-hidden="true" /></button>
              </div>
            </section>
            {activeRun && <section className="dashboard-panel dashboard-active-run"><div className="dashboard-panel-heading"><div><GitBranch size={19} aria-hidden="true" /><h2>Active workflow</h2></div></div><button type="button" onClick={() => openRun(activeRun)}><strong>#{activeRun.issue_number} {activeRun.issue_title}</strong><span>{activeRun.repository_full_name} · {activeRun.completed_tasks}/{activeRun.task_count} tasks</span><em className={`dashboard-status dashboard-status--${workflowTone(activeRun.status)}`}>{activeRun.status.replaceAll("_", " ")}</em></button></section>}
          </aside>
        </div>
      </div>
    </div>
  );
}

import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, FileSearch, FolderOpen, GitBranch, RefreshCw } from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { getDashboard, type DashboardData } from "../../application/api/applicationApi";
import { useProfileStore } from "../../auth/store/profileStore";
import { RepositoryCard } from "../components/RepositoryCard";
import "../styles/dashboard.css";

export default function DashboardPage() {
  const navigate = useNavigate();
  const username = useProfileStore((state) => state.profile?.username);
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try { setData(await getDashboard()); }
    catch (reason) { setData(null); setError(getApiErrorMessage(reason, "Dashboard data is unavailable.")); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  const count = (value?: number) => loading ? "…" : data ? String(value ?? 0) : "—";

  return <div className="dashboard-page">
    <header className="dashboard-intro">
      <div><span className="dashboard-eyebrow">Workspace overview</span><h1>Welcome back{username ? `, ${username}` : ""}</h1><p>Pick up an engineering workflow or explore your connected repositories.</p></div>
      <button type="button" className="dashboard-primary-link" onClick={() => navigate("/repositories")}>Open repositories <ArrowRight size={16} aria-hidden="true" /></button>
    </header>
    {error && <div className="dashboard-alert" role="alert"><span>{error}</span><button type="button" onClick={() => void load()}><RefreshCw size={15} aria-hidden="true" /> Retry</button></div>}
    <section className="dashboard-overview" aria-label="Persisted workspace totals">
      <div><FolderOpen size={19} aria-hidden="true" /><span>Repositories</span><strong>{count(data?.repository_count)}</strong></div>
      <div><FileSearch size={19} aria-hidden="true" /><span>Open issues</span><strong>{count(data?.open_issue_count)}</strong></div>
      <div><GitBranch size={19} aria-hidden="true" /><span>Workflow runs</span><strong>{count(data?.workflow_count)}</strong></div>
    </section>
    <div className="dashboard-primary-grid">
      <section className="dashboard-section dashboard-section--repositories" aria-labelledby="dashboard-repositories-title">
        <div className="dashboard-section-heading"><div><span className="dashboard-eyebrow">Your code</span><h2 id="dashboard-repositories-title">Connected repositories</h2></div><button type="button" onClick={() => navigate("/repositories")}>View all <ArrowRight size={15} aria-hidden="true" /></button></div>
        {loading ? <p className="dashboard-empty">Loading repositories…</p> : !data ? <p className="dashboard-empty">Repository records are unavailable.</p> : !data.recent_repositories.length ? <div className="dashboard-empty dashboard-empty--center"><FolderOpen size={24} aria-hidden="true" /><strong>No repositories yet</strong><p>Sync repositories already authorized through GitHub.</p><button type="button" onClick={() => navigate("/repositories")}>Browse repositories</button></div> : <div className="dashboard-repository-list">{data.recent_repositories.map((repository) => <RepositoryCard key={repository.id} name={repository.full_name} description={repository.description?.trim() || "No description provided."} branch={repository.default_branch} language={repository.language} visibility={repository.visibility} onView={() => navigate(`/repositories/${repository.id}`)} />)}</div>}
      </section>
      <aside className="dashboard-next" aria-labelledby="dashboard-next-title">
        <span className="dashboard-eyebrow">Continue working</span><h2 id="dashboard-next-title">What would you like to do?</h2>
        <button type="button" onClick={() => navigate("/issues")}><FileSearch size={19} aria-hidden="true" /><span><strong>Review issues</strong><small>Find a synchronized issue to analyze</small></span><ArrowRight size={16} aria-hidden="true" /></button>
        <button type="button" onClick={() => navigate("/engineering-plan")}><GitBranch size={19} aria-hidden="true" /><span><strong>Continue a workflow</strong><small>Resume an approved engineering plan</small></span><ArrowRight size={16} aria-hidden="true" /></button>
        <div className="dashboard-next__note">AI-generated work still requires your approval before execution and publication.</div>
      </aside>
    </div>
    <section className="dashboard-activity" aria-labelledby="dashboard-activity-title">
      <div className="dashboard-section-heading"><div><span className="dashboard-eyebrow">Recent records</span><h2 id="dashboard-activity-title">Engineering activity</h2></div><button type="button" onClick={() => navigate("/reports")}>View reports <ArrowRight size={15} aria-hidden="true" /></button></div>
      <div className="dashboard-activity-grid">
        <div className="dashboard-activity-column"><h3>Issues</h3>{loading ? <p className="dashboard-empty">Loading issues…</p> : !data ? <p className="dashboard-empty">Issue activity is unavailable.</p> : !data.recent_issues.length ? <p className="dashboard-empty">No synchronized issue activity.</p> : data.recent_issues.map((issue) => <button type="button" className="dashboard-activity-row" key={`${issue.repository_id}-${issue.number}`} onClick={() => navigate(`/issues/${issue.repository_id}/${issue.number}`)}><span><strong>#{issue.number} {issue.title}</strong><small>{issue.repository_full_name}</small></span><em className={`dashboard-status dashboard-status--${issue.state === "open" ? "green" : "blue"}`}>{issue.state}</em></button>)}</div>
        <div className="dashboard-activity-column"><h3>Workflows</h3>{loading ? <p className="dashboard-empty">Loading workflows…</p> : !data ? <p className="dashboard-empty">Workflow activity is unavailable.</p> : !data.recent_workflows.length ? <p className="dashboard-empty">No workflow activity yet.</p> : data.recent_workflows.map((run) => <button type="button" className="dashboard-activity-row" key={run.id} onClick={() => navigate(`/issues/${run.repository_id}/${run.issue_number}/workflow`)}><span><strong>#{run.issue_number} {run.issue_title}</strong><small>{run.completed_tasks}/{run.task_count} tasks completed</small></span><em className={`dashboard-status dashboard-status--${run.status === "completed" ? "green" : run.status === "failed" ? "red" : "amber"}`}>{run.status.replaceAll("_", " ")}</em></button>)}</div>
      </div>
    </section>
  </div>;
}

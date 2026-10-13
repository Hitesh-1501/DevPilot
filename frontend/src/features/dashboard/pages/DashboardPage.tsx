import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, ClipboardList, FileSearch, FolderOpen, GitBranch, Search } from "lucide-react";

import { getApiErrorMessage } from "../../../api/errorMessage";
import { getDashboard, type DashboardData } from "../../application/api/applicationApi";
import { useProfileStore } from "../../auth/store/profileStore";
import { EmptyStateCard } from "../components/EmptyStateCard";
import { QuickAction } from "../components/QuickAction";
import { RepositoryCard } from "../components/RepositoryCard";
import { StatCard } from "../components/StatCard";
import "../styles/dashboard.css";

export default function DashboardPage() {
  const navigate = useNavigate();
  const username = useProfileStore((state) => state.profile?.username);
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => { setLoading(true); setError(null); try { setData(await getDashboard()); } catch (reason) { setError(getApiErrorMessage(reason, "Dashboard data is unavailable.")); } finally { setLoading(false); } }, []);
  useEffect(() => { void load(); }, [load]);
  const value = (count?: number) => loading ? "…" : String(count ?? 0);

  return <div className="dashboard-page">
    <section className="dashboard-welcome"><h1>Welcome back{username ? `, ${username}` : ""} <span>👋</span></h1><p>Manage repositories, inspect issues, and continue verified AI workflows.</p></section>
    {error && <div className="repositories-error" role="alert">{error} <button onClick={() => void load()}>Try again</button></div>}
    <section className="dashboard-stat-grid" aria-label="Overview statistics">
      <StatCard title="Connected Repositories" value={value(data?.repository_count)} caption="Persisted DevPilot records" icon={FolderOpen} tone="purple" />
      <StatCard title="Open Issues" value={value(data?.open_issue_count)} caption={`${data?.closed_issue_count ?? 0} closed synchronized issues`} icon={FileSearch} tone="blue" />
      <StatCard title="Workflow Runs" value={value(data?.workflow_count)} caption="Persisted runs" icon={GitBranch} tone="green" />
      <StatCard title="Completed Workflows" value={value(data?.workflow_status_counts.completed)} caption="Measured completed runs" icon={CheckCircle2} tone="amber" />
    </section>
    <section className="dashboard-section"><div className="dashboard-section__title"><h2>Quick Actions</h2></div><div className="dashboard-quick-grid"><QuickAction title="Browse Repositories" description="View or synchronize authorized repositories" icon={FolderOpen} tone="purple" onClick={() => navigate("/repositories")} /><QuickAction title="Analyze Issue" description="Open a synchronized issue for AI analysis" icon={Search} tone="blue" onClick={() => navigate("/issues")} /><QuickAction title="View Reports" description="View persisted workflow history" icon={ClipboardList} tone="green" onClick={() => navigate("/reports")} /></div></section>
    <section className="dashboard-section"><div className="dashboard-section__title dashboard-section__title--with-action"><h2>Connected Repositories</h2><button type="button" onClick={() => navigate("/repositories")}>View all →</button></div>{loading ? <p className="repository-muted">Loading repository records…</p> : !data?.recent_repositories.length ? <div className="dashboard-empty-grid"><EmptyStateCard title="No repositories available" description="Sync repositories already authorized in GitHub." button="Open Repositories" icon={FolderOpen} tone="purple" onButtonClick={() => navigate("/repositories")} /></div> : <div className="dashboard-repository-grid">{data.recent_repositories.map((repository) => <RepositoryCard key={repository.id} name={repository.full_name} description={repository.description?.trim() || "No description provided."} branch={repository.default_branch} language={repository.language} visibility={repository.visibility} onView={() => navigate(`/repositories/${repository.id}`)} />)}</div>}</section>
    <section className="dashboard-tables">
      <div className="dashboard-panel dashboard-table-panel"><div className="dashboard-panel__heading"><h2>Recent issues</h2><button onClick={() => navigate("/issues")}>View all →</button></div>{!data?.recent_issues.length ? <p className="dashboard-inline-empty">No synchronized issue activity.</p> : <div className="dashboard-table-wrap"><table><thead><tr><th>Issue</th><th>Repository</th><th>Status</th></tr></thead><tbody>{data.recent_issues.map((issue) => <tr key={`${issue.repository_id}-${issue.number}`}><td><button className="dashboard-row-link" onClick={() => navigate(`/issues/${issue.repository_id}/${issue.number}`)}>#{issue.number} {issue.title}</button></td><td>{issue.repository_full_name}</td><td><span className={`dashboard-status dashboard-status--${issue.state === "open" ? "green" : "blue"}`}>{issue.state}</span></td></tr>)}</tbody></table></div>}</div>
      <div className="dashboard-panel dashboard-table-panel"><div className="dashboard-panel__heading"><h2>Recent workflows</h2><button onClick={() => navigate("/reports")}>View reports →</button></div>{!data?.recent_workflows.length ? <p className="dashboard-inline-empty">No workflow activity yet.</p> : <div className="dashboard-table-wrap"><table><thead><tr><th>Issue</th><th>Status</th><th>Tasks</th></tr></thead><tbody>{data.recent_workflows.map((run) => <tr key={run.id}><td><button className="dashboard-row-link" onClick={() => navigate(`/issues/${run.repository_id}/${run.issue_number}/workflow`)}>#{run.issue_number} {run.issue_title}</button></td><td><span className={`dashboard-status dashboard-status--${run.status === "completed" ? "green" : run.status === "failed" ? "red" : "amber"}`}>{run.status.replaceAll("_", " ")}</span></td><td>{run.completed_tasks}/{run.task_count}</td></tr>)}</tbody></table></div>}</div>
    </section>
    <footer className="dashboard-footer"><span>DevPilot — AI Engineering Execution Platform</span></footer>
  </div>;
}

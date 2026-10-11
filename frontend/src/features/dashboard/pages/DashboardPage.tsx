import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, ClipboardList, FileSearch, FolderOpen, GitBranch, Search } from "lucide-react";

import { getApiErrorMessage } from "../../../api/errorMessage";
import { listAccountIssues } from "../../issues/api/issuesApi";
import { getAllStoredRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import { listWorkflows } from "../../workflow/api/workflowApi";
import { useProfileStore } from "../../auth/store/profileStore";
import { EmptyStateCard } from "../components/EmptyStateCard";
import { QuickAction } from "../components/QuickAction";
import { RepositoryCard } from "../components/RepositoryCard";
import { StatCard } from "../components/StatCard";
import "../styles/dashboard.css";

interface DashboardData {
  repositories: GitHubRepository[];
  openIssues: number | null;
  workflows: number | null;
  completedWorkflows: number | null;
}

export default function DashboardPage() {
  const navigate = useNavigate();
  const username = useProfileStore((state) => state.profile?.username);
  const [data, setData] = useState<DashboardData>({ repositories: [], openIssues: null, workflows: null, completedWorkflows: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true); setError(null);
      try {
        const repositories = await getAllStoredRepositories();
        const [workflowResult, issueResult] = await Promise.all([
          listWorkflows().then((runs) => ({ runs })).catch((reason) => ({ reason })),
          listAccountIssues({ state: "open", page: 1, per_page: 1 }).then((response) => ({ response })).catch((reason) => ({ reason })),
        ]);
        if (!active) return;
        const workflows = "runs" in workflowResult ? workflowResult.runs : null;
        const openIssues = "response" in issueResult ? issueResult.response.pagination.total_count : null;
        setData({
          repositories,
          openIssues,
          workflows: workflows?.length ?? null,
          completedWorkflows: workflows?.filter((run) => Boolean(run.completed_at)).length ?? null,
        });
        if (openIssues === null || workflows === null) setError("Some dashboard totals are unavailable because one or more services could not be reached.");
      } catch (loadError) {
        if (active) setError(getApiErrorMessage(loadError, "Dashboard data is unavailable."));
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => { active = false; };
  }, []);

  const value = (count: number | null) => loading ? "…" : count === null ? "—" : String(count);

  return <div className="dashboard-page">
    <section className="dashboard-welcome"><h1>Welcome back{username ? `, ${username}` : ""} <span>👋</span></h1><p>Manage repositories, inspect issues, and continue verified AI workflows.</p></section>
    {error && <div className="repositories-error" role="status">{error}</div>}
    <section className="dashboard-stat-grid" aria-label="Overview statistics">
      <StatCard title="Connected Repositories" value={loading ? "…" : String(data.repositories.length)} caption="Persisted DevPilot records" icon={FolderOpen} tone="purple" />
      <StatCard title="Open Issues" value={value(data.openIssues)} caption={data.openIssues === null && !loading ? "Unavailable" : "Synchronized records"} icon={FileSearch} tone="blue" />
      <StatCard title="Workflow Runs" value={value(data.workflows)} caption={data.workflows === null && !loading ? "Unavailable" : "Persisted runs"} icon={GitBranch} tone="green" />
      <StatCard title="Completed Workflows" value={value(data.completedWorkflows)} caption={data.completedWorkflows === null && !loading ? "Unavailable" : "Runs with completion time"} icon={CheckCircle2} tone="amber" />
    </section>
    <section className="dashboard-section"><div className="dashboard-section__title"><h2>Quick Actions</h2></div><div className="dashboard-quick-grid">
      <QuickAction title="Browse Repositories" description="View or synchronize authorized repositories" icon={FolderOpen} tone="purple" onClick={() => navigate("/repositories")} />
      <QuickAction title="Analyze Issue" description="Open a synchronized issue for AI analysis" icon={Search} tone="blue" onClick={() => navigate("/issues")} />
      <QuickAction title="View Reports" description="View available workflow reports" icon={ClipboardList} tone="green" onClick={() => navigate("/reports")} />
    </div></section>
    <section className="dashboard-section"><div className="dashboard-section__title dashboard-section__title--with-action"><h2>Connected Repositories</h2><button type="button" onClick={() => navigate("/repositories")}>View all →</button></div>
      {loading ? <p className="repository-muted">Loading repository records…</p> : data.repositories.length === 0 ? <div className="dashboard-empty-grid"><EmptyStateCard title="No repositories available" description="Sync repositories already authorized in GitHub." button="Open Repositories" icon={FolderOpen} tone="purple" onButtonClick={() => navigate("/repositories")} /></div> : <div className="dashboard-repository-grid">{data.repositories.slice(0, 3).map((repository) => <RepositoryCard key={repository.id} name={repository.full_name ?? repository.name} description={repository.description?.trim() || "No description provided."} branch={repository.default_branch} language={repository.language} visibility={repository.visibility} onView={() => navigate(`/repositories/${repository.id}`)} />)}</div>}
    </section>
    <footer className="dashboard-footer"><span>DevPilot — AI Engineering Execution Platform</span></footer>
  </div>;
}

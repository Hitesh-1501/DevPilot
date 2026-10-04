import { useNavigate } from "react-router-dom";
import {
  Bot,
  CheckCircle2,
  ClipboardList,
  FileSearch,
  FolderOpen,
  Link2,
  Search,
} from "lucide-react";
import { StatCard } from "../components/StatCard";
import { QuickAction } from "../components/QuickAction";
import { DashboardTables } from "../components/DashboardTable";
import { RepositoryCard } from "../components/RepositoryCard";
import { EmptyStateCard } from "../components/EmptyStateCard";
import { useProfileStore } from "../../auth/store/profileStore";
import "../styles/dashboard.css";

export default function DashboardPage() {
  const navigate = useNavigate();
  const username = useProfileStore((state) => state.profile?.username);

  const goToIssues = () => navigate("/issues");
  const goToRepositories = () => navigate("/repositories");
  const goToConnectRepository = () => navigate("/onboarding/repository-access");
  const goToReports = () => navigate("/reports");

  return (
    <div className="dashboard-page">
      <section className="dashboard-welcome">
        <h1>Welcome back{username ? `, ${username}` : ""} <span>👋</span></h1>
        <p>Manage your repositories and use AI to analyze issues and improve your development workflow.</p>
      </section>

      <section className="dashboard-stat-grid" aria-label="Overview statistics">
        <StatCard title="Connected Repositories" value="8" caption="3 added this week" icon={FolderOpen} tone="purple" />
        <StatCard title="Open Issues" value="14" caption="5 need your attention" icon={FileSearch} tone="blue" />
        <StatCard title="AI Analyses" value="23" caption="12 completed this week" icon={Bot} tone="green" />
        <StatCard title="Completed Workflows" value="18" caption="This week" icon={CheckCircle2} tone="amber" />
      </section>

      <section className="dashboard-section">
        <div className="dashboard-section__title"><h2>Quick Actions</h2></div>
        <div className="dashboard-quick-grid">
          <QuickAction title="Connect Repository" description="Add a GitHub repository to DevPilot" icon={Link2} tone="purple" onClick={goToConnectRepository} />
          <QuickAction title="Analyze Issue" description="Analyze issues using AI agents" icon={Search} tone="blue" onClick={goToIssues} />
          <QuickAction title="View Reports" description="View AI analysis and workflow reports" icon={ClipboardList} tone="green" onClick={goToReports} />
        </div>
      </section>

      <DashboardTables onViewAll={goToIssues} />

      <section className="dashboard-section">
        <div className="dashboard-section__title dashboard-section__title--with-action">
          <h2>Connected Repositories</h2><button type="button" onClick={goToRepositories}>View all →</button>
        </div>
        <div className="dashboard-repository-grid">
          <RepositoryCard name="DevPilot" description="AI Engineering Execution Platform" issues={14} analyzed="2 hours ago" visibility="Private" onView={goToRepositories} />
          <RepositoryCard name="Android-App" description="Android application" issues={7} analyzed="1 day ago" visibility="Public" onView={goToRepositories} />
          <RepositoryCard name="Portfolio" description="Personal developer portfolio" issues={5} analyzed="2 days ago" visibility="Public" onView={goToRepositories} />
        </div>
      </section>

      <section className="dashboard-empty-grid">
        <EmptyStateCard title="No repositories connected" description="Connect a GitHub repository to get started." button="Connect Repository" icon={FolderOpen} tone="purple" onButtonClick={goToConnectRepository} />
        <EmptyStateCard title="No issues found" description="Issues from your repositories will appear here." button="Analyze Issue" icon={FileSearch} tone="blue" onButtonClick={goToIssues} />
        <EmptyStateCard title="No AI workflows yet" description="Start analyzing issues to see AI workflows here." button="Analyze Issue" icon={Bot} tone="green" onButtonClick={goToIssues} />
      </section>

      <footer className="dashboard-footer">
        <span>DevPilot — AI Engineering Execution Platform</span>
        <span>© 2025 DevPilot. All rights reserved.</span>
      </footer>
    </div>
  );
}

import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, ArrowRight, Bell, Bot, CheckCircle2, Code2, Copy, ExternalLink, FileClock, FolderOpen, GitBranch, GitPullRequest, Globe2, LockKeyhole, Search, Settings, ShieldCheck, Sparkles, UserRound } from "lucide-react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import { getApiErrorMessage } from "../../../api/errorMessage";
import { queryClient } from "../../../app/queryClient";
import { profileQueryKeys } from "../../application/hooks/useProfileData";
import { getAllRepositoryBranches, getRepository, getRepositoryConfiguration, saveRepositoryConfiguration, validateRepositoryConfiguration, type ConfigurationRequest, type GitHubBranch, type GitHubConfigurationResponse, type GitHubRepository } from "../../onboarding/api/githubApi";
import { ErrorState } from "../../issues/components/AsyncState";
import { listIssues, type Issue } from "../../issues/api/issuesApi";
import { formatTimeAgo } from "../../issues/utils/formatTime";
import { RepositoryChrome } from "../components/RepositoryChrome";
import { copyTextWithFeedback, type ActionFeedback } from "../../../utils/actionFeedback";
import "../styles/repositories.css";

type Tab = "overview" | "branches" | "settings";
type SettingsDraft = Omit<ConfigurationRequest, "repository_id">;

function RepositoryDetailSkeleton() {
  return <div className="repository-detail-skeleton" aria-label="Loading repository" aria-busy="true">
    <span className="repository-detail-skeleton__hero" aria-hidden="true" />
    <div><span aria-hidden="true" /><span aria-hidden="true" /></div>
    <span className="repository-detail-skeleton__panel" aria-hidden="true" />
  </div>;
}

function configurationDraft(configuration: GitHubConfigurationResponse): SettingsDraft {
  return {
    configured_branch: configuration.configured_branch ?? "",
    ai_analysis_enabled: configuration.ai_analysis_enabled,
    automatic_issue_analysis_enabled: configuration.automatic_issue_analysis_enabled,
    draft_pull_requests_enabled: configuration.draft_pull_requests_enabled,
    workflow_notifications_enabled: configuration.workflow_notifications_enabled,
  };
}

function SettingSwitch({ name, title, description, icon, checked, onChange }: { name: keyof SettingsDraft; title: string; description: string; icon: React.ReactNode; checked: boolean; onChange: (name: keyof SettingsDraft, checked: boolean) => void }) {
  return <label className="repository-setting-row"><span className="repository-setting-row__icon">{icon}</span><span className="repository-setting-row__copy"><strong>{title}</strong><small>{description}</small></span><span className="repository-switch"><input type="checkbox" name={name} checked={checked} onChange={(event) => onChange(name, event.target.checked)} /><span aria-hidden="true" /></span><em>{checked ? "Enabled" : "Disabled"}</em></label>;
}

function CapabilityRow({ title, description, icon, savedValue }: { title: string; description: string; icon: React.ReactNode; savedValue: boolean }) {
  return <div className="repository-setting-row repository-setting-row--readonly"><span className="repository-setting-row__icon">{icon}</span><span className="repository-setting-row__copy"><strong>{title}</strong><small>{description}</small></span><span className="repository-setting-status">Saved {savedValue ? "on" : "off"}</span><em>Not enforced</em></div>;
}

export default function RepositoryDetailsPage() {
  const { repositoryId = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const tab: Tab = location.pathname.endsWith("/branches") ? "branches" : location.pathname.endsWith("/settings") ? "settings" : "overview";
  const [repository, setRepository] = useState<GitHubRepository | null>(null);
  const [branches, setBranches] = useState<GitHubBranch[]>([]);
  const [configuration, setConfiguration] = useState<GitHubConfigurationResponse | null>(null);
  const [draft, setDraft] = useState<SettingsDraft | null>(null);
  const [branchSearch, setBranchSearch] = useState("");
  const [branchFilter, setBranchFilter] = useState("all");
  const [branchSort, setBranchSort] = useState("name-asc");
  const [recentIssues, setRecentIssues] = useState<Issue[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [copyFeedback, setCopyFeedback] = useState<ActionFeedback | null>(null);

  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try {
      const repo = await getRepository(repositoryId); setRepository(repo);
      if (tab === "overview") {
        const [configurationResult, issueResult] = await Promise.all([
          getRepositoryConfiguration(repositoryId).catch(() => null),
          listIssues(repositoryId, { state: "all", page: 1, per_page: 3 }).catch(() => null),
        ]);
        setConfiguration(configurationResult);
        setRecentIssues(issueResult?.issues ?? []);
      }
      if (tab === "branches") setBranches(await getAllRepositoryBranches(repositoryId));
      if (tab === "settings") {
        const [branchResult, configurationResult] = await Promise.all([getAllRepositoryBranches(repositoryId), getRepositoryConfiguration(repositoryId)]);
        setBranches(branchResult); setConfiguration(configurationResult); setDraft(configurationDraft(configurationResult));
      }
    } catch (loadError) { setError(getApiErrorMessage(loadError, "Unable to load this repository.")); }
    finally { setLoading(false); }
  }, [repositoryId, tab]);
  useEffect(() => { void load(); }, [load]);

  const filteredBranches = useMemo(() => {
    const query = branchSearch.trim().toLowerCase();
    return branches
      .filter((branch) => !query || branch.name.toLowerCase().includes(query))
      .filter((branch) => branchFilter === "all" || (branchFilter === "protected" ? branch.protected : !branch.protected))
      .sort((left, right) => branchSort === "name-desc" ? right.name.localeCompare(left.name) : left.name.localeCompare(right.name));
  }, [branches, branchSearch, branchFilter, branchSort]);
  const branchExists = useMemo(() => branches.some((branch) => branch.name === draft?.configured_branch), [branches, draft?.configured_branch]);
  const updateDraft = (name: keyof SettingsDraft, value: boolean | string) => { setDraft((current) => current ? { ...current, [name]: value } : current); setNotice(null); };

  const saveSettings = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); if (!draft) return;
    setSaving(true); setError(null); setNotice(null);
    const request: ConfigurationRequest = { repository_id: repositoryId, ...draft };
    try {
      const validation = await validateRepositoryConfiguration(repositoryId, request);
      if (!validation.valid) { setError(validation.errors.join(" ") || "The repository configuration is invalid."); return; }
      const saved = await saveRepositoryConfiguration(repositoryId, request);
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
      setConfiguration(saved); setDraft(configurationDraft(saved)); setNotice("Repository settings saved and verified.");
    } catch (saveError) { setError(getApiErrorMessage(saveError, "Unable to save repository settings.")); }
    finally { setSaving(false); }
  };

  if (loading) return <RepositoryDetailSkeleton />;
  if (error && !repository) return <ErrorState message={error} onRetry={load} />;
  if (!repository) return <ErrorState message="Repository not found." onRetry={load} />;

  return <div className="repositories-page repository-detail-page">
    <RepositoryChrome repository={repository} repositoryId={repositoryId} activeTab={tab} />
    {error && <div className="repositories-error" role="alert"><AlertTriangle size={16} />{error}<button onClick={load}>Retry</button></div>}
    {notice && <div className="repositories-notice" role="status">{notice}</div>}

    {tab === "overview" && <div className="repository-overview-grid">
      <section className="repository-panel repository-overview-card">
        <div className="repository-section-heading"><span><FileClock size={21} /></span><div><h2>Repository overview</h2><p>Verified metadata synchronized from GitHub.</p></div></div>
        <dl className="repository-metadata"><div><dt><UserRound size={15} /> Owner</dt><dd>{repository.owner}</dd></div><div><dt><Globe2 size={15} /> Visibility</dt><dd>{repository.visibility}</dd></div><div><dt><GitBranch size={15} /> Default branch</dt><dd>{repository.default_branch ?? "Unavailable"}</dd></div><div><dt><Code2 size={15} /> Language</dt><dd>{repository.language ?? "Unavailable"}</dd></div></dl>
        <div className="repository-panel__actions"><button className="repositories-button repositories-button--primary" onClick={() => navigate(`/repositories/${repositoryId}/issues`)}>View issues</button><button className="repositories-button" onClick={() => navigate(`/repositories/${repositoryId}/settings`)}>Manage settings</button></div>
      </section>
      <aside className="repository-panel repository-access-card"><div className="repository-access-card__heading"><h2>Repository health</h2><span><CheckCircle2 size={14} /> Connected</span></div><div className="repository-access-item"><span><LockKeyhole size={20} /></span><div><strong>GitHub access verified</strong><small>Available to the authenticated account.</small></div><CheckCircle2 size={18} /></div><div className="repository-access-item"><span><GitBranch size={20} /></span><div><strong>Default branch</strong><small>{repository.default_branch ?? "Not reported by GitHub"}</small></div></div><div className="repository-access-item"><span><Settings size={20} /></span><div><strong>DevPilot configuration</strong><small>{configuration?.configured_branch ? `Using ${configuration.configured_branch}` : "Not configured for workflows"}</small></div>{configuration?.configured_branch && <CheckCircle2 size={18} />}</div></aside>
      <section className="repository-panel repository-recent-issues">
        <div className="repository-recent-issues__heading"><div className="repository-section-heading"><span><FolderOpen size={21} /></span><div><h2>Recent issue activity</h2><p>Latest synchronized issues from this repository.</p></div></div><button className="repositories-button" onClick={() => navigate(`/repositories/${repositoryId}/issues`)}>View all issues <ExternalLink size={15} /></button></div>
        {recentIssues.length ? <ul>{recentIssues.map((issue) => <li key={issue.id}><button type="button" aria-label={`Open issue ${issue.number}: ${issue.title}`} onClick={() => navigate(`/issues/${repositoryId}/${issue.number}`)}><span className={`repository-issue-state is-${issue.state}`}><i /></span><div><strong>{issue.title}</strong><small>#{issue.number} · {formatTimeAgo(issue.github_updated_at)}</small></div><em>{issue.state}</em><ArrowRight size={17} /></button></li>)}</ul> : <p className="repository-recent-issues__empty">No synchronized issue activity is available.</p>}
      </section>
    </div>}

    {tab === "branches" && <section className="repository-panel repository-branches-panel">
      <div className="repository-panel-toolbar"><div className="repository-section-heading"><span><GitBranch size={22} /></span><div><h2>Branches</h2><p>Browse verified read-only branches returned by GitHub.</p></div></div><div className="repository-branch-controls"><label className="repository-branch-search"><Search size={17} /><span className="sr-only">Search branches</span><input value={branchSearch} onChange={(event) => setBranchSearch(event.target.value)} placeholder="Search branches..." /></label><select aria-label="Filter branches" value={branchFilter} onChange={(event) => setBranchFilter(event.target.value)}><option value="all">All branches</option><option value="protected">Protected</option><option value="unprotected">Not protected</option></select><select aria-label="Sort branches" value={branchSort} onChange={(event) => setBranchSort(event.target.value)}><option value="name-asc">Name A–Z</option><option value="name-desc">Name Z–A</option></select></div></div>
      {copyFeedback && <p className={`repository-action-feedback is-${copyFeedback.tone}`} role={copyFeedback.tone === "error" ? "alert" : "status"} aria-live="polite">{copyFeedback.message}</p>}
      {filteredBranches.length === 0 ? <p className="repository-muted">{branches.length ? "No branches match these filters." : "No branches were returned by GitHub."}</p> : <ul className="repository-branch-list">{filteredBranches.map((branch) => <li key={branch.name}><span className={`repository-branch-list__icon${branch.name === repository.default_branch ? " is-default" : ""}`}><GitBranch size={22} /></span><div><strong>{branch.name}</strong><small>{branch.commit?.sha ? `Commit ${branch.commit.sha.slice(0, 8)}` : "Commit unavailable"}</small></div><div className="repository-branch-list__badges">{branch.name === repository.default_branch && <em>Default</em>}<span>{branch.protected ? <><ShieldCheck size={13} /> Protected</> : "Protection not reported"}</span></div>{repository.html_url && <a href={`${repository.html_url}/tree/${encodeURIComponent(branch.name)}`} target="_blank" rel="noreferrer" aria-label={`Open ${branch.name} on GitHub`}><ExternalLink size={16} /></a>}<button type="button" onClick={() => void copyTextWithFeedback(branch.name, `${branch.name} copied to the clipboard.`, "Clipboard access failed. Select the branch name to copy it manually.").then(setCopyFeedback)} aria-label={`Copy ${branch.name} branch name`}><Copy size={16} /></button></li>)}</ul>}
    </section>}

    {tab === "settings" && configuration && draft && <form className="repository-settings" onSubmit={saveSettings}>
      <section className="repository-panel repository-settings-intro"><span><Settings size={21} /></span><div><h2>Repository settings</h2><p>These settings apply to normal repository use and do not restart onboarding.</p></div></section>
      <section className="repository-panel repository-settings-section"><div className="repository-section-heading"><span><GitBranch size={21} /></span><div><h2>Source control</h2><p>Choose the validated base branch used by DevPilot workflows.</p></div></div><label className="repository-branch-field">Configured branch<select value={draft.configured_branch} onChange={(event) => updateDraft("configured_branch", event.target.value)}>{!branchExists && draft.configured_branch && <option value={draft.configured_branch}>{draft.configured_branch}</option>}{branches.map((branch) => <option key={branch.name} value={branch.name}>{branch.name}</option>)}</select><small>AI analysis and approved workflows use this branch as their base.</small></label></section>
      <section className="repository-panel repository-settings-section"><div className="repository-section-heading"><span><Bell size={21} /></span><div><h2>AI & automation</h2><p>Repository preferences and their current enforcement status.</p></div></div><div className="repository-setting-list"><CapabilityRow title="AI issue analysis" description="Stored compatibility preference; analysis still starts from an explicit user action." icon={<Sparkles size={19} />} savedValue={draft.ai_analysis_enabled} /><CapabilityRow title="Automatic issue analysis" description="Stored compatibility preference; automatic runtime analysis is not implemented." icon={<Bot size={19} />} savedValue={draft.automatic_issue_analysis_enabled} /><CapabilityRow title="Draft pull requests" description="Stored compatibility preference; publication remains behind review and approval gates." icon={<GitPullRequest size={19} />} savedValue={draft.draft_pull_requests_enabled} /><SettingSwitch name="workflow_notifications_enabled" title="Workflow notifications" description="Create persisted notifications for important workflow events." icon={<Bell size={19} />} checked={draft.workflow_notifications_enabled} onChange={updateDraft} /></div></section>
      <section className="repository-panel repository-settings-section repository-settings-safety"><div className="repository-section-heading"><span><ShieldCheck size={21} /></span><div><h2>Safety & security</h2><p>Required protections cannot be disabled.</p></div></div><div className="repository-protection-grid"><div><ShieldCheck size={20} /><span><strong>Human approval required</strong><small>Plans, code changes, and GitHub publication retain separate approval gates.</small></span><em>Enforced</em></div><div><FileClock size={20} /><span><strong>Audit trail & workflow history</strong><small>Analysis, approval, and workflow records remain persisted.</small></span><em>Required</em></div></div></section>
      <div className="repository-settings-actions"><button type="button" className="repositories-button" disabled={saving} onClick={() => { setDraft(configurationDraft(configuration)); setError(null); setNotice(null); }}>Reset</button><button className="repositories-button repositories-button--primary" disabled={saving}>{saving ? "Saving…" : "Save settings"}</button></div>
    </form>}
  </div>;
}

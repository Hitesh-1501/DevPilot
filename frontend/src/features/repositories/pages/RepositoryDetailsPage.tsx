import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, ExternalLink, GitBranch, Settings } from "lucide-react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import { getApiErrorMessage } from "../../../api/errorMessage";
import {
  getAllRepositoryBranches,
  getRepository,
  getRepositoryConfiguration,
  saveRepositoryConfiguration,
  validateRepositoryConfiguration,
  type GitHubBranch,
  type GitHubConfigurationResponse,
  type GitHubRepository,
} from "../../onboarding/api/githubApi";
import { ErrorState, LoadingState } from "../../issues/components/AsyncState";
import "../styles/repositories.css";

type Tab = "overview" | "branches" | "settings";

export default function RepositoryDetailsPage() {
  const { repositoryId = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const tab: Tab = location.pathname.endsWith("/branches") ? "branches" : location.pathname.endsWith("/settings") ? "settings" : "overview";

  const [repository, setRepository] = useState<GitHubRepository | null>(null);
  const [branches, setBranches] = useState<GitHubBranch[]>([]);
  const [configuration, setConfiguration] = useState<GitHubConfigurationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const repo = await getRepository(repositoryId);
      setRepository(repo);
      if (tab === "branches") {
        setBranches(await getAllRepositoryBranches(repositoryId));
      }
      if (tab === "settings") {
        const [branchResult, configurationResult] = await Promise.all([
          getAllRepositoryBranches(repositoryId),
          getRepositoryConfiguration(repositoryId),
        ]);
        setBranches(branchResult);
        setConfiguration(configurationResult);
      }
    } catch (loadError) {
      setError(getApiErrorMessage(loadError, "Unable to load this repository."));
    } finally {
      setLoading(false);
    }
  }, [repositoryId, tab]);

  useEffect(() => { void load(); }, [load]);

  const configuredBranch = configuration?.configured_branch ?? repository?.default_branch ?? "";
  const branchExists = useMemo(() => branches.some((branch) => branch.name === configuredBranch), [branches, configuredBranch]);

  const saveSettings = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!configuration) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    const form = new FormData(event.currentTarget);
    const request = {
      repository_id: repositoryId,
      configured_branch: String(form.get("configured_branch") ?? ""),
      ai_analysis_enabled: form.get("ai_analysis_enabled") === "on",
      automatic_issue_analysis_enabled: form.get("automatic_issue_analysis_enabled") === "on",
      draft_pull_requests_enabled: form.get("draft_pull_requests_enabled") === "on",
      workflow_notifications_enabled: form.get("workflow_notifications_enabled") === "on",
    };
    try {
      const validation = await validateRepositoryConfiguration(repositoryId, request);
      if (!validation.valid) {
        setError(validation.errors.join(" ") || "The repository configuration is invalid.");
        return;
      }
      setConfiguration(await saveRepositoryConfiguration(repositoryId, request));
      setNotice("Repository settings saved.");
    } catch (saveError) {
      setError(getApiErrorMessage(saveError, "Unable to save repository settings."));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Loading repository…" />;
  if (error && !repository) return <ErrorState message={error} onRetry={load} />;
  if (!repository) return <ErrorState message="Repository not found." onRetry={load} />;

  return (
    <div className="repositories-page">
      <nav className="repository-breadcrumb"><Link to="/repositories">Repositories</Link><span>/</span><span>{repository.name}</span></nav>
      <header className="repository-detail-header">
        <div><h1>{repository.full_name ?? `${repository.owner}/${repository.name}`}</h1><p>{repository.description?.trim() || "No repository description."}</p></div>
        {repository.html_url && <a href={repository.html_url} target="_blank" rel="noreferrer">Open in GitHub <ExternalLink size={15} /></a>}
      </header>
      <nav className="repository-tabs" aria-label="Repository sections">
        <Link className={tab === "overview" ? "is-active" : ""} to={`/repositories/${repositoryId}`}>Overview</Link>
        <Link className={tab === "branches" ? "is-active" : ""} to={`/repositories/${repositoryId}/branches`}>Branches</Link>
        <Link to={`/repositories/${repositoryId}/issues`}>Issues</Link>
        <Link className={tab === "settings" ? "is-active" : ""} to={`/repositories/${repositoryId}/settings`}>Settings</Link>
      </nav>
      {error && <div className="repositories-error" role="alert"><AlertTriangle size={16} />{error}<button onClick={load}>Retry</button></div>}
      {notice && <div className="repositories-notice" role="status">{notice}</div>}

      {tab === "overview" && <section className="repository-panel"><h2>Repository details</h2><dl className="repository-metadata"><div><dt>Owner</dt><dd>{repository.owner}</dd></div><div><dt>Visibility</dt><dd>{repository.visibility}</dd></div><div><dt>Default branch</dt><dd>{repository.default_branch ?? "Unavailable"}</dd></div><div><dt>Language</dt><dd>{repository.language ?? "Unavailable"}</dd></div></dl><button className="repositories-button repositories-button--primary" onClick={() => navigate(`/repositories/${repositoryId}/issues`)}>View issues</button></section>}

      {tab === "branches" && <section className="repository-panel"><h2><GitBranch size={18} /> Branches</h2>{branches.length === 0 ? <p className="repository-muted">No branches were returned by GitHub.</p> : <ul className="repository-branch-list">{branches.map((branch) => <li key={branch.name}><strong>{branch.name}</strong><span>{branch.protected ? "Protected" : "Not protected"}</span>{branch.name === repository.default_branch && <em>Default</em>}</li>)}</ul>}</section>}

      {tab === "settings" && configuration && <section className="repository-panel"><h2><Settings size={18} /> Repository settings</h2><p className="repository-muted">These settings apply to normal repository use and do not restart onboarding.</p><form className="repository-settings" onSubmit={saveSettings}><label>Configured branch<select name="configured_branch" defaultValue={configuredBranch}>{!branchExists && configuredBranch && <option value={configuredBranch}>{configuredBranch}</option>}{branches.map((branch) => <option key={branch.name} value={branch.name}>{branch.name}</option>)}</select></label><label><input type="checkbox" name="ai_analysis_enabled" defaultChecked={configuration.ai_analysis_enabled} /> Enable AI analysis</label><label><input type="checkbox" name="automatic_issue_analysis_enabled" defaultChecked={configuration.automatic_issue_analysis_enabled} /> Analyze synced issues automatically</label><label><input type="checkbox" name="draft_pull_requests_enabled" defaultChecked={configuration.draft_pull_requests_enabled} /> Allow draft pull requests</label><label><input type="checkbox" name="workflow_notifications_enabled" defaultChecked={configuration.workflow_notifications_enabled} /> Create workflow notifications</label><button className="repositories-button repositories-button--primary" disabled={saving}>{saving ? "Saving…" : "Save settings"}</button></form></section>}
    </div>
  );
}

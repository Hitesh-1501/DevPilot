import { useEffect, useMemo, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bell, CalendarDays, Check, ChevronRight, CircleAlert, CircleCheck, ExternalLink, FolderGit2, GitBranch, Info, LogOut, Mail, Moon, RefreshCw, Search, Settings, Sparkles, UserRound, X } from "lucide-react";
import { FaGithub as Github } from "react-icons/fa";
import { BsOpenai } from "react-icons/bs";
import { SiGooglegemini } from "react-icons/si";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { useProfileStore } from "../../auth/store/profileStore";
import { signOut } from "../../auth/utils/signOut";
import { getSettings, type SettingsData } from "../api/applicationApi";
import { activateSettingsProvider, dismissProviderFeedback, getRepositorySettingsPath, getSettingsInitials, groupSettingsRepositories, initialProviderSelectionState } from "../utils/settingsPresentation";
import { rovingIndexForKey } from "../../../utils/keyboard";
import "../styles/application.css";

function formatDate(value: string | null | undefined, withTime = false) {
  if (!value) return "Not available";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Not available";
  return withTime ? date.toLocaleString() : date.toLocaleDateString();
}

function SettingsSkeleton() {
  return <div className="settings-skeleton" aria-label="Loading settings" aria-busy="true">
    <div className="settings-skeleton__top">{Array.from({ length: 3 }, (_, index) => <span key={index} aria-hidden="true"><i /><b /><em /><em /><em /></span>)}</div>
    <div className="settings-skeleton__bottom" aria-hidden="true"><span><i /><b /><em /><em /><em /></span><div><span><i /><b /><em /></span><span><i /><b /><em /></span></div></div>
  </div>;
}

export default function SettingsPage() {
  const navigate = useNavigate();
  const profile = useProfileStore((state) => state.profile);
  const [data, setData] = useState<SettingsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);
  const [repositoryQuery, setRepositoryQuery] = useState("");
  const [repositoryGroup, setRepositoryGroup] = useState<"configured" | "other">("configured");
  const [providerState, setProviderState] = useState(initialProviderSelectionState);
  const repositoryTabRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const handleRepositoryTabKey = (event: ReactKeyboardEvent<HTMLButtonElement>, current: number) => {
    const next = rovingIndexForKey(current, event.key, 2);
    if (next === null) return;
    event.preventDefault();
    setRepositoryGroup(next === 0 ? "configured" : "other");
    repositoryTabRefs.current[next]?.focus();
  };

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    void getSettings()
      .then((response) => { if (active) setData(response); })
      .catch((reason) => { if (active) setError(getApiErrorMessage(reason, "Settings are unavailable.")); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [retryKey]);

  const repositoryGroups = useMemo(() => groupSettingsRepositories(data?.repositories ?? [], repositoryQuery), [data?.repositories, repositoryQuery]);
  const repositoryCounts = useMemo(() => groupSettingsRepositories(data?.repositories ?? []), [data?.repositories]);
  const repositories = repositoryGroups[repositoryGroup];
  const displayName = profile?.name?.trim() || profile?.username || "Account profile";
  const accountAvatar = profile?.avatar_url || data?.github_avatar_url;

  return <div className="application-page settings-page">
    <header className="settings-hero"><span className="settings-hero__icon"><Settings size={25} /></span><div><h1>Settings</h1><p>Manage your account, integrations, and preferences.</p></div></header>

    {error && <div className="application-error settings-error" role="alert"><span><CircleAlert size={18} /><span><strong>Settings could not be loaded</strong><small>{error}</small>{data && <small>Previously loaded settings remain available below.</small>}</span></span><button type="button" onClick={() => setRetryKey((value) => value + 1)}><RefreshCw size={15} /> Try again</button></div>}

    {loading && !data ? <SettingsSkeleton /> : <div className={`settings-loaded${loading ? " is-refreshing" : ""}`} aria-busy={loading}>
      <div className="settings-primary-grid">
        <section className="settings-card settings-account-card">
          <header><span className="settings-card__icon is-violet"><UserRound size={19} /></span><div><h2>Account Settings</h2><p>Your DevPilot account identity</p></div></header>
          <div className="settings-identity">{accountAvatar ? <img src={accountAvatar} alt="" /> : <span className="settings-avatar-fallback">{getSettingsInitials(displayName, profile?.email)}</span>}<div><strong>{displayName}</strong><span>@{profile?.username ?? "Not available"}</span></div></div>
          <dl className="settings-facts"><div><dt><Mail size={14} /> Email</dt><dd>{profile?.email ?? "Not available"}</dd></div>{data?.github_username && <div><dt><Github size={14} /> GitHub</dt><dd>@{data.github_username}</dd></div>}<div><dt><CalendarDays size={14} /> Member since</dt><dd>{formatDate(profile?.created_at)}</dd></div></dl>
          <footer className="settings-card__actions"><Link className="settings-button is-primary" to="/profile">View Profile <ExternalLink size={14} /></Link><button className="settings-button is-quiet" type="button" onClick={() => { void signOut(); navigate("/", { replace: true }); }}><LogOut size={14} /> Log out</button></footer>
        </section>

        <section className="settings-card settings-github-card">
          <header><span className="settings-card__icon is-neutral"><Github size={20} /></span><div><h2>GitHub Connection</h2><p>Repository access for this account</p></div><span className={`settings-badge ${data?.github_connected ? "is-success" : "is-muted"}`}>{!data ? "Unavailable" : data.github_connected ? <><CircleCheck size={12} /> Connected</> : "Disconnected"}</span></header>
          {!data ? <div className="settings-message"><CircleAlert size={25} /><div><strong>Connection status unavailable</strong><p>Retry Settings to load the saved GitHub integration state.</p></div></div> : data.github_connected ? <><div className="settings-identity is-compact">{data.github_avatar_url ? <img src={data.github_avatar_url} alt="" /> : <span className="settings-avatar-fallback"><Github size={18} /></span>}<div><strong>{data.github_username ?? "GitHub account"}</strong><span>Connected GitHub identity</span></div></div><dl className="settings-facts"><div><dt>Status</dt><dd className="is-success-text"><Check size={13} /> Authorized</dd></div><div><dt>Connected</dt><dd>{formatDate(data.github_connected_at, true)}</dd></div></dl></> : <div className="settings-message"><Github size={25} /><div><strong>No GitHub connection recorded</strong><p>Open Repositories to connect or inspect the account integration.</p></div></div>}
          <footer className="settings-card__actions"><Link className="settings-button is-secondary" to="/repositories">Manage Connection <ChevronRight size={14} /></Link></footer>
        </section>

        <section className="settings-card settings-provider-card">
          <header><span className="settings-card__icon is-cyan"><Sparkles size={19} /></span><div><h2>AI / LLM Provider</h2><p>AI model provider used by DevPilot.</p></div></header>
          <div className="settings-provider-options" role="radiogroup" aria-label="AI provider">
            <button type="button" role="radio" aria-checked="true" className="settings-provider is-selected" onClick={() => setProviderState((state) => activateSettingsProvider(state, "gemini"))}><span className="settings-provider__icon is-gemini"><SiGooglegemini size={20} /></span><span><strong>Gemini</strong><small>Configured provider for DevPilot AI workflows.</small></span><span className="settings-badge is-success">Current</span><i><Check size={12} /></i></button>
            <button type="button" role="radio" aria-checked="false" className="settings-provider" onClick={() => setProviderState((state) => activateSettingsProvider(state, "openai"))}><span className="settings-provider__icon is-openai"><BsOpenai size={20} /></span><span><strong>OpenAI</strong><small>Additional provider integration is not available yet.</small></span><span className="settings-badge is-muted">Coming soon</span><i /></button>
          </div>
          {providerState.feedback && <div className="settings-provider-feedback" role="status"><Info size={15} /><span>{providerState.feedback}</span><button type="button" aria-label="Dismiss provider message" onClick={() => setProviderState(dismissProviderFeedback)}><X size={14} /></button></div>}
        </section>
      </div>

      <div className="settings-secondary-grid">
        <section className="settings-card settings-repository-card">
          <header><span className="settings-card__icon is-blue"><FolderGit2 size={19} /></span><div><h2>Repository Configuration</h2><p>Persisted repositories and their configured working branches</p></div><span className="settings-badge is-muted">{data?.repositories.length ?? 0} repositories</span></header>
          {data && data.repositories.length > 0 && <div className="settings-repository-tabs" role="tablist" aria-label="Repository groups"><button id="settings-tab-configured" ref={(node) => { repositoryTabRefs.current[0] = node; }} type="button" role="tab" aria-selected={repositoryGroup === "configured"} aria-controls="settings-repository-panel" tabIndex={repositoryGroup === "configured" ? 0 : -1} onKeyDown={(event) => handleRepositoryTabKey(event, 0)} onClick={() => setRepositoryGroup("configured")}><CircleCheck size={14} /> Connected Repositories <span>{repositoryCounts.configured.length}</span></button><button id="settings-tab-other" ref={(node) => { repositoryTabRefs.current[1] = node; }} type="button" role="tab" aria-selected={repositoryGroup === "other"} aria-controls="settings-repository-panel" tabIndex={repositoryGroup === "other" ? 0 : -1} onKeyDown={(event) => handleRepositoryTabKey(event, 1)} onClick={() => setRepositoryGroup("other")}><FolderGit2 size={14} /> Other Repositories <span>{repositoryCounts.other.length}</span></button></div>}
          {(data?.repositories.length ?? 0) > 1 && <label className="settings-repository-search"><Search size={15} /><span className="sr-only">Search repositories</span><input value={repositoryQuery} onChange={(event) => setRepositoryQuery(event.target.value)} placeholder="Search repositories or branches…" /></label>}
          {!data ? <div className="settings-empty"><CircleAlert size={30} /><h3>Repository settings unavailable</h3><p>Retry Settings to load saved repository configuration.</p><button type="button" className="settings-button is-secondary" onClick={() => setRetryKey((value) => value + 1)}>Try again</button></div> : data.repositories.length === 0 ? <div className="settings-empty"><FolderGit2 size={30} /><h3>No repositories available</h3><p>Connect or select a repository to manage its saved workflow settings.</p><Link className="settings-button is-secondary" to="/repositories">Open Repositories</Link></div> : repositories.length === 0 ? <div className="settings-empty is-small"><Search size={24} /><h3>{repositoryQuery ? "No matching repositories" : repositoryGroup === "configured" ? "No connected repositories" : "No other repositories"}</h3><p>{repositoryQuery ? "Try a repository name or branch." : repositoryGroup === "configured" ? "Repositories appear here after a working branch is configured." : "Every available repository is already configured."}</p>{repositoryQuery ? <button type="button" className="settings-button is-quiet" onClick={() => setRepositoryQuery("")}>Clear search</button> : repositoryGroup === "configured" && repositoryCounts.other.length > 0 ? <button type="button" className="settings-button is-secondary" onClick={() => setRepositoryGroup("other")}>View Other Repositories</button> : null}</div> : <div id="settings-repository-panel" className="settings-repository-list" role="tabpanel" aria-labelledby={`settings-tab-${repositoryGroup}`}>
            <div className="settings-repository-list__heading"><span>Repository</span><span>Branch</span><span>Status</span><span /></div>
            {repositories.map((repository) => { const configured = Boolean(repository.configured_branch); return <article key={repository.id}><div className="settings-repository-name"><span><FolderGit2 size={16} /></span><div><strong>{repository.full_name}</strong><small>Repository ID {repository.id}</small></div></div><div className="settings-repository-branch"><GitBranch size={14} /><span><strong>{repository.configured_branch ?? repository.default_branch}</strong><small>{configured ? "Configured branch" : "Default branch"}</small></span></div><span className={`settings-badge ${configured ? "is-success" : "is-warning"}`}>{configured ? "Configured" : "Needs setup"}</span><Link className="settings-button is-secondary" to={getRepositorySettingsPath(repository.id)}>{configured ? "Manage" : "Configure"} <ChevronRight size={14} /></Link></article>; })}
          </div>}
        </section>

        <aside className="settings-side-stack">
          <section className="settings-card settings-info-card settings-notification-card"><header><span className="settings-card__icon is-amber"><Bell size={18} /></span><div><h2>Notification Preferences</h2><p>Saved workflow notifications</p></div></header><div className="settings-info-row"><Info size={16} /><div><strong>Managed per repository</strong><p>Workflow notification preferences are available inside each repository configuration. Global preferences are coming soon.</p></div></div><div className="settings-card__actions"><Link className="settings-button is-secondary" to="/notifications">View Notifications <ChevronRight size={14} /></Link>{data?.repositories[0] && <Link className="settings-text-link" to={getRepositorySettingsPath(data.repositories[0].id)}>Repository preferences</Link>}</div></section>
          <section className="settings-card settings-info-card settings-appearance-card"><header><span className="settings-card__icon is-violet"><Moon size={18} /></span><div><h2>Appearance &amp; Behavior</h2><p>Current application presentation</p></div></header><div className="settings-theme-preview"><span><Moon size={18} /></span><div><strong>Dark theme</strong><p>DevPilot currently uses its default dark appearance.</p></div><span className="settings-badge is-current">Current</span></div><p className="settings-support-note"><Info size={14} /> Theme switching is not available in this version.</p></section>
        </aside>
      </div>
    </div>}
  </div>;
}

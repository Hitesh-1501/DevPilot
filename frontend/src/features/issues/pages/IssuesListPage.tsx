import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ChevronDown, CircleDot, FolderOpen, RefreshCw, Search } from "lucide-react";
import issuesEmptyIllustration from "../../../assets/issues-empty.svg";

import { getApiErrorMessage } from "../../../api/errorMessage";
import { getAllStoredRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import { RepositoryChrome } from "../../repositories/components/RepositoryChrome";
import { listAccountIssues, listIssues, syncIssues, type Issue, type IssueState } from "../api/issuesApi";
import { PriorityBadge, StatusBadge } from "../components/Badge";
import { Pagination } from "../components/Pagination";
import { ErrorState } from "../components/AsyncState";
import { derivePriorityFromLabels } from "../utils/priority";
import { formatTimeAgo } from "../utils/formatTime";
import "../styles/issues-shared.css";
import "../styles/issues-list.css";

const PAGE_SIZE = 10;
type PriorityFilter = "all" | "critical" | "high" | "medium" | "low";
const STATUS_OPTIONS: { value: IssueState; label: string }[] = [{ value: "open", label: "Open" }, { value: "closed", label: "Closed" }, { value: "all", label: "All Statuses" }];
const PRIORITY_OPTIONS: { value: PriorityFilter; label: string }[] = [{ value: "all", label: "All Priorities" }, { value: "critical", label: "Critical" }, { value: "high", label: "High" }, { value: "medium", label: "Medium" }, { value: "low", label: "Low" }];

function IssuesListSkeleton() {
  return <div className="issues-list-skeleton" aria-label="Loading issues" aria-busy="true">
    <span className="issues-list-skeleton__header" aria-hidden="true" />
    {[0, 1, 2, 3, 4, 5].map((item) => <span className="issues-list-skeleton__row" key={item} aria-hidden="true"><i /><b /><em /><small /></span>)}
  </div>;
}

export function MobileIssueCards({ issues, repositories, onOpen, onAnalyze }: {
  issues: Issue[];
  repositories: Map<string, GitHubRepository>;
  onOpen: (issue: Issue) => void;
  onAnalyze: (issue: Issue) => void;
}) {
  return <ul className="issues-mobile-list" aria-label="Issues">
    {issues.map((issue) => <li key={issue.id}>
      <button type="button" className="issues-mobile-card__main" onClick={() => onOpen(issue)}>
        <span className="issues-mobile-card__number">#{issue.number}</span>
        <strong>{issue.title}</strong>
        <span className="issues-mobile-card__repository"><FolderOpen size={14} aria-hidden="true" />{repositories.get(issue.repository_id)?.name ?? "Repository"}</span>
      </button>
      <div className="issues-mobile-card__meta">
        <span><small>Priority</small><PriorityBadge priority={derivePriorityFromLabels(issue.labels)} /></span>
        <span><small>Status</small><StatusBadge state={issue.state} /></span>
        <span><small>Updated</small><time dateTime={issue.github_updated_at}>{formatTimeAgo(issue.github_updated_at)}</time></span>
        <button type="button" className="issues-table__analyze" onClick={() => onAnalyze(issue)}>Analyze</button>
      </div>
    </li>)}
  </ul>;
}

export default function IssuesListPage() {
  const navigate = useNavigate();
  const { repositoryId: routeRepositoryId } = useParams();
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [selectedRepositoryId, setSelectedRepositoryId] = useState(routeRepositoryId ?? "all");
  const [statusFilter, setStatusFilter] = useState<IssueState>("open");
  const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>("all");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => { setSelectedRepositoryId(routeRepositoryId ?? "all"); setPage(1); }, [routeRepositoryId]);
  useEffect(() => {
    let active = true;
    getAllStoredRepositories().then((items) => { if (active) setRepositories(items); }).catch((loadError) => { if (active) setError(getApiErrorMessage(loadError, "Unable to load repositories.")); });
    return () => { active = false; };
  }, []);

  const repositoryById = useMemo(() => new Map(repositories.map((repository) => [repository.id, repository])), [repositories]);
  const selectedRepository = repositoryById.get(selectedRepositoryId);
  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try {
      const params = { state: statusFilter, search: search || undefined, priority: priorityFilter === "all" ? undefined : priorityFilter, page, per_page: PAGE_SIZE };
      const response = selectedRepositoryId === "all" ? await listAccountIssues(params) : await listIssues(selectedRepositoryId, params);
      setIssues(response.issues); setTotalCount(response.pagination.total_count); setTotalPages(response.pagination.total_pages);
    } catch (loadError) {
      setError(getApiErrorMessage(loadError, "Unable to load issues."));
    } finally { setLoading(false); }
  }, [selectedRepositoryId, statusFilter, priorityFilter, search, page]);
  useEffect(() => { void load(); }, [load, refreshKey]);

  const handleSync = async () => {
    const targets = selectedRepositoryId === "all" ? repositories : repositories.filter((repository) => repository.id === selectedRepositoryId);
    setSyncing(true); setError(null); setNotice(null);
    let count = 0;
    let failures = 0;
    let firstError: unknown = null;
    for (const repository of targets) {
      try { count += (await syncIssues(repository.id)).synced_count; }
      catch (syncError) { failures += 1; firstError ??= syncError; }
    }
    if (failures === targets.length && targets.length) setError(getApiErrorMessage(firstError, "Issue sync failed."));
    else { setNotice(failures === 0 ? `Issue sync completed: ${count} issues updated.` : `${count} issues updated; ${failures} repositories could not be synchronized.`); setPage(1); setRefreshKey((key) => key + 1); }
    setSyncing(false);
  };
  const hasActiveFilters = Boolean(search || selectedRepositoryId !== "all" || statusFilter !== "open" || priorityFilter !== "all");

  return <div className={`issues-page${routeRepositoryId ? " issues-page--repository" : ""}`}>
    {routeRepositoryId && selectedRepository && <RepositoryChrome repository={selectedRepository} repositoryId={routeRepositoryId} activeTab="issues" />}
    {!routeRepositoryId && <header className="issues-page__header"><div className="issues-page__heading"><span className="issues-page__icon"><CircleDot size={27} /></span><div><h1>GitHub Issues</h1><p>Browse synchronized issues and open any issue for analysis.</p></div></div><button type="button" className="issues-sync-button" onClick={handleSync} disabled={syncing || repositories.length === 0}><RefreshCw size={16} className={syncing ? "issues-sync-button__spinner" : ""} />{syncing ? "Syncing…" : "Sync Issues"}</button></header>}
    {routeRepositoryId && selectedRepository && <div className="issues-context-heading"><div><span className="issues-page__icon"><CircleDot size={23} /></span><div><h2>{selectedRepository.name} issues</h2><p>Browse synchronized issues for this repository.</p></div></div><button type="button" className="issues-sync-button" onClick={handleSync} disabled={syncing || repositories.length === 0}><RefreshCw size={16} className={syncing ? "issues-sync-button__spinner" : ""} />{syncing ? "Syncing…" : "Sync Issues"}</button></div>}
    <div className="issues-toolbar">
      <form className="issues-search" onSubmit={(event) => { event.preventDefault(); setPage(1); setSearch(searchInput.trim()); }}><Search size={17} /><input value={searchInput} onChange={(event) => setSearchInput(event.target.value)} placeholder="Search issues..." aria-label="Search issues" /></form>
      {!routeRepositoryId && <div className="issues-select"><select value={selectedRepositoryId} onChange={(event) => { setSelectedRepositoryId(event.target.value); setPage(1); }} aria-label="Filter by repository"><option value="all">All Repositories</option>{repositories.map((repository) => <option key={repository.id} value={repository.id}>{repository.name}</option>)}</select><ChevronDown size={15} /></div>}
      <div className="issues-select"><select value={statusFilter} onChange={(event) => { setStatusFilter(event.target.value as IssueState); setPage(1); }} aria-label="Filter by status">{STATUS_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select><ChevronDown size={15} /></div>
      <div className="issues-select"><select value={priorityFilter} onChange={(event) => { setPriorityFilter(event.target.value as PriorityFilter); setPage(1); }} aria-label="Filter by priority">{PRIORITY_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select><ChevronDown size={15} /></div>
    </div>
    {notice && <div className="repositories-notice" role="status">{notice}</div>}
    <div className={`issues-table-card${loading && issues.length ? " is-refreshing" : ""}`} aria-busy={loading}>{loading && issues.length === 0 ? <IssuesListSkeleton /> : error && issues.length === 0 ? <ErrorState message={error} onRetry={load} /> : issues.length === 0 ? <div className="issues-zero-state"><img src={issuesEmptyIllustration} alt="" /><h2>{repositories.length === 0 ? "No repositories connected" : hasActiveFilters ? "No matching issues" : "No issues found"}</h2><p>{repositories.length === 0 ? "Connect an authorized GitHub repository before synchronizing issues." : hasActiveFilters ? "No issues match the current repository, search, status, and priority filters." : "Sync GitHub issues to begin analysis, planning and workflow execution."}</p><div><button type="button" onClick={() => void handleSync()} disabled={syncing || repositories.length === 0}><RefreshCw size={16} />{syncing ? "Syncing…" : "Sync GitHub issues"}</button><button type="button" className="is-secondary" onClick={() => navigate("/repositories")}><FolderOpen size={16} />{repositories.length ? "View repositories" : "Connect repository"}</button></div></div> : <>{error && <div className="issues-inline-error" role="alert"><span>{error} Previously loaded issues remain visible.</span><button type="button" onClick={() => void load()}>Retry</button></div>}<table className="issues-table"><thead><tr><th>#</th><th>Title</th><th>Repository</th><th>Priority</th><th>Status</th><th>Updated</th><th aria-label="Action" /></tr></thead><tbody>{issues.map((issue) => { const repository = repositoryById.get(issue.repository_id); return <tr key={issue.id} onClick={() => navigate(`/issues/${issue.repository_id}/${issue.number}`)}><td>#{issue.number}</td><td className="issues-table__title"><button type="button" className="issues-table__open" onClick={(event) => { event.stopPropagation(); navigate(`/issues/${issue.repository_id}/${issue.number}`); }}>{issue.title}</button></td><td>{repository?.name ?? "Repository"}</td><td><PriorityBadge priority={derivePriorityFromLabels(issue.labels)} /></td><td><StatusBadge state={issue.state} /></td><td>{formatTimeAgo(issue.github_updated_at)}</td><td><button type="button" className="issues-table__analyze" onClick={(event) => { event.stopPropagation(); navigate(`/issues/${issue.repository_id}/${issue.number}/analysis`); }}>Analyze</button></td></tr>; })}</tbody></table><MobileIssueCards issues={issues} repositories={repositoryById} onOpen={(issue) => navigate(`/issues/${issue.repository_id}/${issue.number}`)} onAnalyze={(issue) => navigate(`/issues/${issue.repository_id}/${issue.number}/analysis`)} /><div className="issues-table-footer"><span>Showing {(page - 1) * PAGE_SIZE + 1} to {Math.min(page * PAGE_SIZE, totalCount)} of {totalCount} issues</span><Pagination page={page} totalPages={totalPages} onPageChange={setPage} /></div></>}</div>
  </div>;
}

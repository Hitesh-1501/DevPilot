import { useCallback, useEffect, useState } from "react";
import { ArrowRight, ChevronDown, Code2, FolderGit2, GitBranch, LockKeyhole, RefreshCw, Search } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useNavigate, useSearchParams } from "react-router-dom";

import { getApiErrorMessage } from "../../../api/errorMessage";
import { queryClient } from "../../../app/queryClient";
import { profileQueryKeys } from "../../application/hooks/useProfileData";
import {
  getRepositories,
  getAllStoredRepositories,
  syncRepositories,
  type GitHubRepository,
} from "../../onboarding/api/githubApi";
import { EmptyState, ErrorState } from "../../issues/components/AsyncState";
import { formatTimeAgo } from "../../issues/utils/formatTime";
import "../styles/repositories.css";

const PAGE_SIZE = 12;

function RepositoryListSkeleton() {
  return <div className="repositories-list-skeleton" aria-label="Loading repositories" aria-busy="true">
    {[0, 1, 2, 3].map((item) => <span key={item} aria-hidden="true"><i /><b /><em /></span>)}
  </div>;
}

export default function RepositoriesPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const querySearch = searchParams.get("search") ?? "";
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState(querySearch);
  const [search, setSearch] = useState(querySearch);
  const [visibility, setVisibility] = useState("");
  const [language, setLanguage] = useState("");
  const [languages, setLanguages] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [pagination, setPagination] = useState({ has_next: false, has_previous: false, total_count: 0 });

  useEffect(() => {
    let active = true;
    getAllStoredRepositories().then((items) => {
      if (!active) return;
      setLanguages([...new Set(items.map((item) => item.language).filter((value): value is string => Boolean(value)))].sort());
    }).catch(() => undefined);
    return () => { active = false; };
  }, []);

  useEffect(() => {
    setSearchInput(querySearch);
    setSearch(querySearch);
    setPage(1);
  }, [querySearch]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await getRepositories(page, PAGE_SIZE, search, { visibility: visibility || undefined, language: language || undefined });
      setRepositories(response.repositories);
      setPagination({ has_next: response.pagination.has_next, has_previous: response.pagination.has_previous, total_count: response.pagination.total_count ?? 0 });
    } catch (loadError) {
      setError(getApiErrorMessage(loadError, "Unable to load repositories."));
    } finally {
      setLoading(false);
    }
  }, [page, search, visibility, language]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSync = async () => {
    setSyncing(true);
    setError(null);
    setNotice(null);
    try {
      const result = await syncRepositories();
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
      setNotice(`GitHub sync completed: ${result.synced_count} repositories updated.`);
      setPage(1);
      if (page === 1) await load();
    } catch (syncError) {
      setError(getApiErrorMessage(syncError, "Unable to sync repositories from GitHub."));
    } finally {
      setSyncing(false);
    }
  };
  const hasActiveFilters = Boolean(search || visibility || language);

  return (
    <div className="repositories-page">
      <header className="repositories-header">
        <div className="repositories-heading">
          <span className="repositories-heading__icon"><FolderGit2 size={28} aria-hidden="true" /></span>
          <div>
          <h1>Repositories</h1>
          <p>Browse repositories already authorized for your connected GitHub account.</p>
          </div>
        </div>
        <button className="repositories-button repositories-button--primary" onClick={handleSync} disabled={syncing}>
          <RefreshCw size={16} className={syncing ? "is-spinning" : ""} aria-hidden="true" />
          {syncing ? "Syncing…" : "Sync GitHub"}
        </button>
      </header>

      <div className="repositories-toolbar">
      <form
        className="repositories-search"
        onSubmit={(event) => {
          event.preventDefault();
          setPage(1);
          const nextSearch = searchInput.trim();
          setSearch(nextSearch);
          setSearchParams(nextSearch ? { search: nextSearch } : {});
        }}
      >
        <Search size={18} aria-hidden="true" />
        <input value={searchInput} onChange={(event) => setSearchInput(event.target.value)} placeholder="Search repositories..." aria-label="Search repositories" />
        <button type="submit">Search</button>
      </form>
      <label className="repositories-filter"><LockKeyhole size={16} /><span className="sr-only">Filter by visibility</span><select value={visibility} onChange={(event) => { setVisibility(event.target.value); setPage(1); }}><option value="">All visibility</option><option value="public">Public</option><option value="private">Private</option></select><ChevronDown size={15} /></label>
      <label className="repositories-filter"><Code2 size={16} /><span className="sr-only">Filter by language</span><select value={language} onChange={(event) => { setLanguage(event.target.value); setPage(1); }}><option value="">All languages</option>{languages.map((item) => <option key={item} value={item}>{item}</option>)}</select><ChevronDown size={15} /></label>
      </div>

      {notice && <div className="repositories-notice" role="status">{notice}</div>}

      {loading && repositories.length === 0 ? (
        <RepositoryListSkeleton />
      ) : error && repositories.length === 0 ? (
        <ErrorState message={error} onRetry={load} />
      ) : repositories.length === 0 ? (
        <EmptyState
          icon={<FolderGit2 size={32} aria-hidden="true" />}
          title={hasActiveFilters ? "No matching repositories" : "No repositories available"}
          description={hasActiveFilters ? "Try different repository filters or clear the search." : "Sync GitHub to import repositories you have authorized for DevPilot."}
        />
      ) : (
        <>
          {error && <div className="repositories-error" role="alert">{error}<button type="button" onClick={() => void load()}>Retry</button></div>}
          <div className={`repositories-list${loading ? " is-refreshing" : ""}`} aria-label="Connected repositories" aria-busy={loading}>
            {repositories.map((repository, index) => (
              <article className="repository-list-row" key={repository.id}>
                <span className={`repository-list-row__icon repository-list-row__icon--tone-${index % 4}`}><FolderGit2 size={23} aria-hidden="true" /></span>
                <div className="repository-list-row__body">
                  <div className="repository-list-row__title"><button type="button" onClick={() => navigate(`/repositories/${repository.id}`)}>{repository.full_name ?? `${repository.owner}/${repository.name}`}</button><span className="repository-visibility"><i aria-hidden="true" />{repository.visibility}</span></div>
                  {repository.description?.trim() && <p>{repository.description}</p>}
                </div>
                <div className="repository-list-row__metadata"><span><Code2 size={14} />{repository.language ?? "Unavailable"}</span><span><GitBranch size={14} aria-hidden="true" />{repository.default_branch ?? "Unavailable"}</span></div>
                <div className="repository-list-row__actions"><span className="repository-list-row__updated">{repository.github_updated_at ? `Updated ${formatTimeAgo(repository.github_updated_at)}` : "Update time unavailable"}</span><button className="repository-list-row__details" type="button" onClick={() => navigate(`/repositories/${repository.id}`)}>View details <ArrowRight size={15} aria-hidden="true" /></button>{repository.html_url && <a href={repository.html_url} target="_blank" rel="noreferrer" aria-label={`Open ${repository.full_name ?? repository.name} on GitHub`}><FaGithub size={18} aria-hidden="true" /></a>}</div>
              </article>
            ))}
          </div>
          <div className="repositories-pagination">
            <button disabled={!pagination.has_previous} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</button>
            <span>Page {page}{pagination.total_count ? ` · ${pagination.total_count} repositories` : ""}</span>
            <button disabled={!pagination.has_next} onClick={() => setPage((value) => value + 1)}>Next</button>
          </div>
        </>
      )}
    </div>
  );
}

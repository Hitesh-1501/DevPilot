import { useCallback, useEffect, useState } from "react";
import { ArrowUpRight, ExternalLink, FolderGit2, GitBranch, RefreshCw, Search } from "lucide-react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { getApiErrorMessage } from "../../../api/errorMessage";
import {
  getRepositories,
  syncRepositories,
  type GitHubRepository,
} from "../../onboarding/api/githubApi";
import { EmptyState, ErrorState, LoadingState } from "../../issues/components/AsyncState";
import "../styles/repositories.css";

const PAGE_SIZE = 12;

export default function RepositoriesPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const querySearch = searchParams.get("search") ?? "";
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState(querySearch);
  const [search, setSearch] = useState(querySearch);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [pagination, setPagination] = useState({ has_next: false, has_previous: false });

  useEffect(() => {
    setSearchInput(querySearch);
    setSearch(querySearch);
    setPage(1);
  }, [querySearch]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await getRepositories(page, PAGE_SIZE, search);
      setRepositories(response.repositories);
      setPagination(response.pagination);
    } catch (loadError) {
      setError(getApiErrorMessage(loadError, "Unable to load repositories."));
    } finally {
      setLoading(false);
    }
  }, [page, search]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSync = async () => {
    setSyncing(true);
    setError(null);
    setNotice(null);
    try {
      const result = await syncRepositories();
      setNotice(`GitHub sync completed: ${result.synced_count} repositories updated.`);
      setPage(1);
      if (page === 1) await load();
    } catch (syncError) {
      setError(getApiErrorMessage(syncError, "Unable to sync repositories from GitHub."));
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="repositories-page">
      <header className="repositories-header">
        <div>
          <h1>Repositories</h1>
          <p>Browse repositories already authorized for your connected GitHub account.</p>
        </div>
        <button className="repositories-button repositories-button--primary" onClick={handleSync} disabled={syncing}>
          <RefreshCw size={16} className={syncing ? "is-spinning" : ""} aria-hidden="true" />
          {syncing ? "Syncing…" : "Sync GitHub"}
        </button>
      </header>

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
        <input value={searchInput} onChange={(event) => setSearchInput(event.target.value)} placeholder="Search repositories" aria-label="Search repositories" />
        <button type="submit">Search</button>
      </form>

      {notice && <div className="repositories-notice" role="status">{notice}</div>}

      {loading ? (
        <LoadingState label="Loading repositories…" />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : repositories.length === 0 ? (
        <EmptyState
          icon={<FolderGit2 size={32} aria-hidden="true" />}
          title={search ? "No matching repositories" : "No repositories available"}
          description={search ? "Try a different repository name or clear the search." : "Sync GitHub to import repositories you have authorized for DevPilot."}
        />
      ) : (
        <>
          <div className="repositories-list" aria-label="Connected repositories">
            {repositories.map((repository) => (
              <article className="repository-list-row" key={repository.id}>
                <span className="repository-list-row__icon"><FolderGit2 size={20} aria-hidden="true" /></span>
                <div className="repository-list-row__body">
                  <div className="repository-list-row__title"><button type="button" onClick={() => navigate(`/repositories/${repository.id}`)}>{repository.full_name ?? `${repository.owner}/${repository.name}`}</button><span>{repository.visibility}</span></div>
                  <p>{repository.description?.trim() || "No repository description."}</p>
                  <div className="repository-list-row__metadata"><span><GitBranch size={13} aria-hidden="true" />{repository.default_branch ?? "Branch unavailable"}</span><span>{repository.language ?? "Language unavailable"}</span></div>
                </div>
                <div className="repository-list-row__actions"><button type="button" onClick={() => navigate(`/repositories/${repository.id}`)} aria-label={`View ${repository.full_name ?? repository.name}`}><ArrowUpRight size={18} aria-hidden="true" /></button>{repository.html_url && <a href={repository.html_url} target="_blank" rel="noreferrer" aria-label={`Open ${repository.full_name ?? repository.name} on GitHub`}><ExternalLink size={16} aria-hidden="true" /></a>}</div>
              </article>
            ))}
          </div>
          <div className="repositories-pagination">
            <button disabled={!pagination.has_previous} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</button>
            <span>Page {page}</span>
            <button disabled={!pagination.has_next} onClick={() => setPage((value) => value + 1)}>Next</button>
          </div>
        </>
      )}
    </div>
  );
}

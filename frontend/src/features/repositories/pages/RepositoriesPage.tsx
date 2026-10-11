import { useCallback, useEffect, useState } from "react";
import { ExternalLink, FolderGit2, RefreshCw, Search } from "lucide-react";
import { useNavigate } from "react-router-dom";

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
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [pagination, setPagination] = useState({ has_next: false, has_previous: false });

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
          setSearch(searchInput.trim());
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
          <div className="repositories-grid">
            {repositories.map((repository) => (
              <article className="repository-card" key={repository.id}>
                <div className="repository-card__heading">
                  <FolderGit2 size={20} aria-hidden="true" />
                  <button onClick={() => navigate(`/repositories/${repository.id}`)}>{repository.full_name ?? `${repository.owner}/${repository.name}`}</button>
                  <span>{repository.visibility}</span>
                </div>
                <p>{repository.description?.trim() || "No repository description."}</p>
                <dl>
                  <div><dt>Default branch</dt><dd>{repository.default_branch ?? "Unavailable"}</dd></div>
                  <div><dt>Language</dt><dd>{repository.language ?? "Unavailable"}</dd></div>
                </dl>
                <div className="repository-card__actions">
                  <button onClick={() => navigate(`/repositories/${repository.id}`)}>View details</button>
                  {repository.html_url && <a href={repository.html_url} target="_blank" rel="noreferrer">GitHub <ExternalLink size={13} aria-hidden="true" /></a>}
                </div>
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

import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronDown, FileWarning, RefreshCw, Search } from "lucide-react";

import {
  getRepositories,
  syncRepositories,
  type GitHubRepository,
} from "../../onboarding/api/githubApi";
import { listIssues, syncIssues, type Issue, type IssueState } from "../api/issuesApi";
import { PriorityBadge, StatusBadge } from "../components/Badge";
import { Pagination } from "../components/Pagination";
import { EmptyState, ErrorState, LoadingState } from "../components/AsyncState";
import { derivePriorityFromLabels } from "../utils/priority";
import { formatTimeAgo } from "../utils/formatTime";
import "../styles/issues-shared.css";
import "../styles/issues-list.css";

// NB: DevPilot doesn't yet expose an aggregated "all my issues"
// endpoint — issues are fetched per repository (Day 16). "All
// Repositories" below fetches each connected repo's first page in
// parallel and merges them client-side. This is fine for a handful of
// repos; a backend aggregation endpoint would be the right fix if
// that stops being true.
const PER_REPO_FETCH_CAP = 100;
const PAGE_SIZE = 10;

interface IssueRow extends Issue {
  repositoryId: string;
  repositoryName: string;
}

type PriorityFilter = "all" | "critical" | "high" | "medium" | "low";

const STATUS_OPTIONS: { value: IssueState; label: string }[] = [
  { value: "open", label: "Open" },
  { value: "closed", label: "Closed" },
  { value: "all", label: "All Statuses" },
];

const PRIORITY_OPTIONS: { value: PriorityFilter; label: string }[] = [
  { value: "all", label: "All Priorities" },
  { value: "critical", label: "Critical" },
  { value: "high", label: "High" },
  { value: "medium", label: "Medium" },
  { value: "low", label: "Low" },
];

export default function IssuesListPage() {
  const navigate = useNavigate();

  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [repositoriesLoading, setRepositoriesLoading] = useState(true);

  const [selectedRepositoryId, setSelectedRepositoryId] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<IssueState>("open");
  const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>("all");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");

  const [page, setPage] = useState(1);
  const [rows, setRows] = useState<IssueRow[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    let mounted = true;

    // Repositories are only ever synced into DevPilot's database
    // explicitly (Day 16's DB-first design) — onboarding does this
    // once, but if that sync never landed, or a repo was authorized
    // on GitHub after onboarding, the list below would otherwise come
    // back empty even though the account is genuinely connected. So:
    // try the fast DB-only read first, and only fall back to an
    // actual sync if it's empty, rather than syncing on every load.
    const loadRepositories = async () => {
      try {
        const first = await getRepositories(1, 100);

        if (first.repositories.length > 0) {
          if (mounted) setRepositories(first.repositories);
          return;
        }

        await syncRepositories();
        const afterSync = await getRepositories(1, 100);

        if (mounted) setRepositories(afterSync.repositories);
      } catch {
        if (mounted) setError("Unable to load your repositories.");
      } finally {
        if (mounted) setRepositoriesLoading(false);
      }
    };

    loadRepositories();

    return () => {
      mounted = false;
    };
  }, []);

  const repositoryById = useMemo(() => {
    const map = new Map<string, GitHubRepository>();
    repositories.forEach((repo) => map.set(repo.id, repo));
    return map;
  }, [repositories]);

  useEffect(() => {
    if (repositoriesLoading) return;

    let mounted = true;
    setLoading(true);
    setError(null);

    const load = async () => {
      try {
        if (selectedRepositoryId !== "all") {
          const response = await listIssues(selectedRepositoryId, {
            state: statusFilter,
            search: search || undefined,
            page,
            per_page: PAGE_SIZE,
          });

          const repo = repositoryById.get(selectedRepositoryId);

          if (!mounted) return;
          setRows(
            response.issues.map((issue) => ({
              ...issue,
              repositoryId: selectedRepositoryId,
              repositoryName: repo?.name ?? "Unknown",
            })),
          );
          setTotalCount(response.pagination.total_count);
          setTotalPages(response.pagination.total_pages);
          return;
        }

        if (repositories.length === 0) {
          if (!mounted) return;
          setRows([]);
          setTotalCount(0);
          setTotalPages(0);
          return;
        }

        const results = await Promise.all(
          repositories.map((repo) =>
            listIssues(repo.id, {
              state: statusFilter,
              search: search || undefined,
              per_page: PER_REPO_FETCH_CAP,
            })
              .then((response) =>
                response.issues.map((issue) => ({
                  ...issue,
                  repositoryId: repo.id,
                  repositoryName: repo.name,
                })),
              )
              .catch(() => [] as IssueRow[]),
          ),
        );

        const merged = results.flat().sort((a, b) => {
          const aTime = a.github_updated_at ?? a.synced_at;
          const bTime = b.github_updated_at ?? b.synced_at;
          return new Date(bTime).getTime() - new Date(aTime).getTime();
        });

        if (!mounted) return;

        setTotalCount(merged.length);
        setTotalPages(Math.max(1, Math.ceil(merged.length / PAGE_SIZE)));
        setRows(merged.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE));
      } catch {
        if (mounted) setError("Unable to load issues.");
      } finally {
        if (mounted) setLoading(false);
      }
    };

    load();

    return () => {
      mounted = false;
    };
  }, [
    repositoriesLoading,
    repositories,
    repositoryById,
    selectedRepositoryId,
    statusFilter,
    search,
    page,
    refreshKey,
  ]);

  // Priority is derived client-side (see utils/priority.ts) from
  // labels, so it's filtered client-side too rather than as a query
  // param the backend doesn't support.
  const visibleRows =
    priorityFilter === "all"
      ? rows
      : rows.filter((row) => derivePriorityFromLabels(row.labels) === priorityFilter);

  const handleSearchSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput.trim());
  };

  const handleSync = async () => {
    setSyncing(true);
    setError(null);
    try {
      if (selectedRepositoryId !== "all") {
        await syncIssues(selectedRepositoryId);
      } else {
        await Promise.all(repositories.map((repo) => syncIssues(repo.id)));
      }
      setPage(1);
      setRefreshKey((key) => key + 1);
    } catch {
      setError("Sync failed. Try again in a moment.");
    } finally {
      setSyncing(false);
    }
  };

  const showLoading = loading || repositoriesLoading;

  return (
    <div className="issues-page">
      <header className="issues-page__header">
        <h1>GitHub Issues</h1>
        <p>View and manage issues from your connected repositories.</p>
      </header>

      <div className="issues-toolbar">
        <form className="issues-search" onSubmit={handleSearchSubmit}>
          <Search size={17} aria-hidden="true" />
          <input
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Search issues..."
            aria-label="Search issues"
          />
        </form>

        <div className="issues-select">
          <select
            value={selectedRepositoryId}
            onChange={(event) => {
              setSelectedRepositoryId(event.target.value);
              setPage(1);
            }}
            aria-label="Filter by repository"
          >
            <option value="all">All Repositories</option>
            {repositories.map((repo) => (
              <option key={repo.id} value={repo.id}>
                {repo.name}
              </option>
            ))}
          </select>
          <ChevronDown size={15} aria-hidden="true" />
        </div>

        <div className="issues-select">
          <select
            value={statusFilter}
            onChange={(event) => {
              setStatusFilter(event.target.value as IssueState);
              setPage(1);
            }}
            aria-label="Filter by status"
          >
            {STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <ChevronDown size={15} aria-hidden="true" />
        </div>

        <div className="issues-select">
          <select
            value={priorityFilter}
            onChange={(event) => setPriorityFilter(event.target.value as PriorityFilter)}
            aria-label="Filter by priority"
          >
            {PRIORITY_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <ChevronDown size={15} aria-hidden="true" />
        </div>

        <button
          type="button"
          className="issues-sync-button"
          onClick={handleSync}
          disabled={syncing || repositoriesLoading}
        >
          <RefreshCw
            size={16}
            className={syncing ? "issues-sync-button__spinner" : ""}
            aria-hidden="true"
          />
          {syncing ? "Syncing…" : "Sync Issues"}
        </button>
      </div>

      <div className="issues-table-card">
        {showLoading ? (
          <LoadingState label="Loading issues…" />
        ) : error ? (
          <ErrorState message={error} onRetry={handleSync} />
        ) : repositories.length === 0 ? (
          <EmptyState
            icon={<FileWarning size={30} aria-hidden="true" />}
            title="No repositories connected"
            description="Connect a GitHub repository during onboarding to start seeing issues here."
          />
        ) : visibleRows.length === 0 ? (
          <EmptyState
            icon={<FileWarning size={30} aria-hidden="true" />}
            title="No issues found"
            description={
              search
                ? "No issues match your search. Try a different term or filter."
                : "Nothing here yet — try syncing, or adjust your filters."
            }
          />
        ) : (
          <>
            <table className="issues-table">
              <thead>
                <tr>
                  <th scope="col">#</th>
                  <th scope="col">Title</th>
                  <th scope="col">Repository</th>
                  <th scope="col">Priority</th>
                  <th scope="col">Status</th>
                  <th scope="col">Updated</th>
                  <th scope="col" aria-label="Action" />
                </tr>
              </thead>
              <tbody>
                {visibleRows.map((issue) => (
                  <tr
                    key={issue.id}
                    onClick={() =>
                      navigate(`/issues/${issue.repositoryId}/${issue.number}`)
                    }
                  >
                    <td>#{issue.number}</td>
                    <td className="issues-table__title">{issue.title}</td>
                    <td>{issue.repositoryName}</td>
                    <td>
                      <PriorityBadge priority={derivePriorityFromLabels(issue.labels)} />
                    </td>
                    <td>
                      <StatusBadge state={issue.state} />
                    </td>
                    <td>{formatTimeAgo(issue.github_updated_at)}</td>
                    <td>
                      <button
                        type="button"
                        className="issues-table__analyze"
                        onClick={(event) => {
                          event.stopPropagation();
                          navigate(
                            `/issues/${issue.repositoryId}/${issue.number}/analysis`,
                          );
                        }}
                      >
                        Analyze
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="issues-table-footer">
              <span>
                Showing {(page - 1) * PAGE_SIZE + 1} to{" "}
                {Math.min(page * PAGE_SIZE, totalCount)} of {totalCount} issues
              </span>
              <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
            </div>
          </>
        )}
      </div>
    </div>
  );
}

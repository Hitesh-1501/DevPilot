import { useCallback, useEffect, useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent, type ReactNode } from "react";
import { ArrowRight, Check, ChevronDown, Code2, FolderGit2, GitBranch, LockKeyhole, RefreshCw } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useNavigate, useSearchParams } from "react-router-dom";

import { classifyApiError, getApiErrorCode, getApiErrorMessage } from "../../../api/errorMessage";
import { queryClient } from "../../../app/queryClient";
import { profileQueryKeys } from "../../application/hooks/useProfileData";
import { CONNECTION_RESTORED_EVENT } from "../../auth/utils/connectivityState";
import {
  getRepositories,
  getAllStoredRepositories,
  syncRepositories,
  type GitHubRepository,
} from "../../onboarding/api/githubApi";
import { EmptyState, ErrorState } from "../../issues/components/AsyncState";
import { formatTimeAgo } from "../../issues/utils/formatTime";
import { RepositorySearchBox } from "../components/RepositorySearchBox";
import "../styles/repositories.css";

const PAGE_SIZE = 12;

interface FilterOption {
  value: string;
  label: string;
}

interface RepositoryFilterMenuProps {
  icon: ReactNode;
  label: string;
  value: string;
  options: FilterOption[];
  onChange: (value: string) => void;
}

function RepositoryFilterMenu({ icon, label, value, options, onChange }: RepositoryFilterMenuProps) {
  const menuId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const selectedIndex = Math.max(0, options.findIndex((option) => option.value === value));
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(selectedIndex);
  const selected = options[selectedIndex] ?? options[0];

  useEffect(() => {
    if (!open) return;
    setActiveIndex(selectedIndex);
    const frame = window.requestAnimationFrame(() => optionRefs.current[selectedIndex]?.focus());
    const closeOnOutsidePress = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", closeOnOutsidePress);
    return () => {
      window.cancelAnimationFrame(frame);
      document.removeEventListener("pointerdown", closeOnOutsidePress);
    };
  }, [open, selectedIndex]);

  const focusOption = (index: number) => {
    const nextIndex = (index + options.length) % options.length;
    setActiveIndex(nextIndex);
    optionRefs.current[nextIndex]?.focus();
  };

  const closeAndRestoreFocus = () => {
    setOpen(false);
    triggerRef.current?.focus();
  };

  const selectOption = (option: FilterOption) => {
    onChange(option.value);
    closeAndRestoreFocus();
  };

  const handleTriggerKeyDown = (event: ReactKeyboardEvent<HTMLButtonElement>) => {
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const index = event.key === "End" ? options.length - 1 : event.key === "ArrowUp" ? Math.max(0, selectedIndex - 1) : 0;
    setActiveIndex(index);
    setOpen(true);
  };

  const handleOptionKeyDown = (event: ReactKeyboardEvent<HTMLButtonElement>, index: number) => {
    if (event.key === "Escape") {
      event.preventDefault();
      closeAndRestoreFocus();
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      focusOption(index + 1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      focusOption(index - 1);
    } else if (event.key === "Home" || event.key === "End") {
      event.preventDefault();
      focusOption(event.key === "Home" ? 0 : options.length - 1);
    } else if (event.key === "Tab") {
      setOpen(false);
    }
  };

  return (
    <div className={`repositories-filter${open ? " is-open" : ""}`} ref={rootRef}>
      <span className="repositories-filter__icon" aria-hidden="true">{icon}</span>
      <button
        ref={triggerRef}
        type="button"
        className="repositories-filter__trigger"
        aria-label={`${label}: ${selected.label}`}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((current) => !current)}
        onKeyDown={handleTriggerKeyDown}
      >
        <span>{selected.label}</span>
        <ChevronDown size={15} aria-hidden="true" />
      </button>
      {open && (
        <div id={menuId} className="repositories-filter__menu" role="listbox" aria-label={label}>
          {options.map((option, index) => (
            <button
              key={option.value || "all"}
              ref={(node) => { optionRefs.current[index] = node; }}
              type="button"
              role="option"
              aria-selected={option.value === value}
              className={index === activeIndex ? "is-active" : undefined}
              onFocus={() => setActiveIndex(index)}
              onMouseEnter={() => setActiveIndex(index)}
              onKeyDown={(event) => handleOptionKeyDown(event, index)}
              onClick={() => selectOption(option)}
            >
              <span>{option.label}</span>
              {option.value === value && <Check size={15} aria-hidden="true" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function RepositoryListSkeleton() {
  return <div className="repositories-list-skeleton" aria-label="Loading repositories" aria-busy="true">
    {[0, 1, 2, 3].map((item) => <span key={item} aria-hidden="true"><i /><b /><em /></span>)}
  </div>;
}

export default function RepositoriesPage() {
  const navigate = useNavigate();
  const loadRequestId = useRef(0);
  const loadController = useRef<AbortController | null>(null);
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
  const [syncFailure, setSyncFailure] = useState<{ code: string | null; message: string } | null>(null);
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
    loadController.current?.abort();
    const controller = new AbortController();
    loadController.current = controller;
    const context = ++loadRequestId.current;
    setLoading(true);
    setError(null);
    try {
      const response = await getRepositories(
        page,
        PAGE_SIZE,
        search,
        { visibility: visibility || undefined, language: language || undefined },
        { signal: controller.signal },
      );
      if (context !== loadRequestId.current) return;
      setRepositories(response.repositories);
      setPagination({ has_next: response.pagination.has_next, has_previous: response.pagination.has_previous, total_count: response.pagination.total_count ?? 0 });
    } catch (loadError) {
      if (context !== loadRequestId.current || controller.signal.aborted) return;
      setError(getApiErrorMessage(loadError, "Unable to load repositories."));
    } finally {
      if (context === loadRequestId.current) setLoading(false);
    }
  }, [page, search, visibility, language]);

  useEffect(() => {
    void load();
    return () => {
      loadRequestId.current += 1;
      loadController.current?.abort();
    };
  }, [load]);

  useEffect(() => {
    const handleRecovery = () => { void load(); };
    window.addEventListener(CONNECTION_RESTORED_EVENT, handleRecovery);
    return () => window.removeEventListener(CONNECTION_RESTORED_EVENT, handleRecovery);
  }, [load]);

  const handleSync = async () => {
    setSyncing(true);
    setSyncFailure(null);
    setNotice(null);
    try {
      const result = await syncRepositories();
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
      setNotice(`GitHub sync completed: ${result.synced_count} repositories updated.`);
      setPage(1);
      if (page === 1) await load();
    } catch (syncError) {
      setSyncFailure({
        code: getApiErrorCode(syncError),
        message: classifyApiError(syncError, "Unable to sync repositories from GitHub.").message,
      });
    } finally {
      setSyncing(false);
    }
  };
  const hasActiveFilters = Boolean(search || visibility || language);
  const reconnectRequired = syncFailure?.code != null && [
    "GITHUB_CREDENTIAL_MIGRATION_REQUIRED",
    "GITHUB_REAUTHORIZATION_REQUIRED",
    "GITHUB_TOKEN_KEY_UNAVAILABLE",
    "GITHUB_TOKEN_DECRYPTION_FAILED",
    "GITHUB_AUTHENTICATION_FAILED",
  ].includes(syncFailure.code);
  const serverEncryptionSetupRequired = syncFailure?.code === "GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED";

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
      <RepositorySearchBox
        className="repositories-search"
        value={searchInput}
        onValueChange={setSearchInput}
        onSubmit={(nextSearch) => {
          setPage(1);
          setSearch(nextSearch);
          setSearchParams(nextSearch ? { search: nextSearch } : {});
        }}
        onSelect={(repository) => navigate(`/repositories/${repository.id}`)}
        placeholder="Search repositories..."
      />
      <RepositoryFilterMenu icon={<LockKeyhole size={16} />} label="Filter by visibility" value={visibility} options={[{ value: "", label: "All visibility" }, { value: "public", label: "Public" }, { value: "private", label: "Private" }]} onChange={(nextValue) => { setVisibility(nextValue); setPage(1); }} />
      <RepositoryFilterMenu icon={<Code2 size={16} />} label="Filter by language" value={language} options={[{ value: "", label: "All languages" }, ...languages.map((item) => ({ value: item, label: item }))]} onChange={(nextValue) => { setLanguage(nextValue); setPage(1); }} />
      </div>

      {notice && <div className="repositories-notice" role="status">{notice}</div>}
      {syncFailure && (
        <div className="repositories-sync-recovery" role="alert">
          <div>
            <strong>{serverEncryptionSetupRequired ? "Server encryption setup required" : reconnectRequired ? "GitHub reconnection required" : "GitHub sync could not finish"}</strong>
            <span>{syncFailure.message}</span>
            {reconnectRequired && <small>Review the connection first. Private access uses GitHub's broad <code>repo</code> scope only if you explicitly authorize it.</small>}
          </div>
          <div className="repositories-sync-recovery__actions">
            <button type="button" onClick={() => void handleSync()} disabled={syncing}>{syncing ? "Retrying…" : "Retry sync"}</button>
            {reconnectRequired && <button type="button" className="is-primary" onClick={() => navigate("/onboarding/repository-access")}>Review GitHub connection</button>}
          </div>
        </div>
      )}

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

import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Search,
  LockKeyhole,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { useBrowserBackGuard } from "../hooks/useBrowserBackGuard";
import { ONBOARDING_LEAVE_DIALOG } from "../utils/onboardingExitPolicy";
import "../styles/repository-access.css";

import { getAllStoredRepositories, getGitHubConnectionStatus, startPrivateRepositoryAuthorization, syncRepositories, type GitHubConnectionStatus, type GitHubRepository } from "../api/githubApi";
import { classifyApiError } from "../../../api/errorMessage";
import repositoriesEmptyIllustration from "../../../assets/repositories-empty.svg";

import { useOnboardingStore } from "../store/onboardingStore";

const INITIAL_REPOSITORY_COUNT = 6;

export default function RepositoryAccessPage() {
  const navigate = useNavigate();
  const { showDialog, requestLeave, confirmLeave, cancelLeave } = useBrowserBackGuard();

  const [query, setQuery] = useState("");
  const [showAll, setShowAll] = useState(false);
  const [selectionWarning, setSelectionWarning] = useState(false);

  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );

  const setSelectedRepository = useOnboardingStore(
    (state) => state.setSelectedRepository,
  );

  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshNotice, setRefreshNotice] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [syncError, setSyncError] = useState<string | null>(null);
  const [connection, setConnection] = useState<GitHubConnectionStatus | null>(null);
  const [authorizing, setAuthorizing] = useState(false);
  const [continuationPage, setContinuationPage] = useState<number | null>(null);
  const syncInFlight = useRef(false);

  const loadRepositories = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [items, connectionStatus] = await Promise.all([
        getAllStoredRepositories(),
        getGitHubConnectionStatus(),
      ]);
      setRepositories(items);
      setConnection(connectionStatus);
    } catch (requestError) {
      setError(classifyApiError(requestError, "Unable to load your GitHub repositories.").message);
    } finally {
      setLoading(false);
    }
  }, []);

  const syncAndReload = useCallback(async () => {
    if (syncInFlight.current) return;
    syncInFlight.current = true;
    setSyncing(true);
    setSyncError(null);
    setRefreshNotice(null);
    try {
      const result = await syncRepositories(continuationPage ?? 1);
      const [items, connectionStatus] = await Promise.all([
        getAllStoredRepositories(),
        getGitHubConnectionStatus(),
      ]);
      setRepositories(items);
      setConnection(connectionStatus);
      setContinuationPage(result.complete ? null : (result.next_page ?? null));
      const selectedStillExists = selectedRepository && items.some(
        (item) => item.id === selectedRepository.id && item.availability_status !== "unavailable",
      );
      if (selectedRepository && !selectedStillExists) setSelectedRepository(null);
      setRefreshNotice(result.complete
        ? `Repository access refreshed. ${result.unavailable_count} historical repository record${result.unavailable_count === 1 ? " was" : "s were"} marked unavailable.`
        : `Partial synchronization saved (${result.pages_fetched} pages). Existing repositories were not marked unavailable.`);
    } catch (requestError) {
      setSyncError(classifyApiError(requestError, "Unable to refresh repositories from GitHub.").message);
      try {
        setConnection(await getGitHubConnectionStatus());
      } catch {
        // Keep the existing connection evidence when the status read also fails.
      }
    } finally {
      syncInFlight.current = false;
      setSyncing(false);
    }
  }, [continuationPage, selectedRepository, setSelectedRepository]);

  useEffect(() => {
    void loadRepositories();
  }, [loadRepositories]);

  /*
   * Search is performed against the real repositories
   * returned by the backend.
   */
  const filteredRepositories = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();

    if (normalizedQuery.length < 2) {
      return repositories;
    }

    return repositories.filter((repo) => {
      const searchableText = `${repo.full_name ?? repo.name} ${repo.description ?? ""} ${repo.language ?? ""}`;

      return searchableText.toLowerCase().includes(normalizedQuery);
    });
  }, [query, repositories]);

  /*
   * Normal state:
   *   show only the first 6.
   *
   * Search state:
   *   show every matching repository.
   *
   * Expanded state:
   *   show every repository, but CSS keeps the list
   *   inside its own scrollable area.
   */
  const visibleRepositories = useMemo(() => {
    const searching = query.trim().length >= 2;

    if (showAll || searching) {
      return filteredRepositories;
    }

    return filteredRepositories.slice(0, INITIAL_REPOSITORY_COUNT);
  }, [filteredRepositories, showAll, query]);

  const hasMoreRepositories =
    query.trim().length < 2 && filteredRepositories.length > INITIAL_REPOSITORY_COUNT;

  const handleRepositorySelect = (repo: GitHubRepository) => {
    if (repo.availability_status === "unavailable") return;
    setSelectedRepository(repo);
    setSelectionWarning(false);
  };

  const handlePrivateAuthorization = async () => {
    if (authorizing) return;
    setAuthorizing(true);
    setSyncError(null);
    try {
      await startPrivateRepositoryAuthorization();
    } catch (requestError) {
      setSyncError(classifyApiError(requestError, "Unable to start private repository authorization.").message);
      setAuthorizing(false);
    }
  };

  const handleContinueClick = () => {
    if (!selectedRepository) {
      setSelectionWarning(true);
      return;
    }

    navigate("/onboarding/repository-permissions");
  };

  const handleSearchChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value;

    setQuery(value);

    /*
     * If the user starts searching, don't leave the list
     * in an expanded state.
     */
    if (value.trim()) {
      setShowAll(false);
    }
  };

  const handleToggleRepositories = () => {
    setShowAll((current) => !current);
  };

  const privateAccessAuthorized = connection?.private_access_status === "private_authorized";
  const privateAccessNeedsAttention = ["reconnect_required", "authorization_attention"].includes(
    connection?.private_access_status ?? "",
  );

  return (
    <OnboardingFrame currentStep={2} className="repository-access" currentStatus={error ? "failed" : "active"}>
      <header className="onboarding-page-header">
        <h1>Select Repository</h1>

        <p>Choose the GitHub repository you want DevPilot to work with.</p>
      </header>

      <section className="repository-picker" aria-labelledby="repository-picker-title">
        <h2 id="repository-picker-title" className="sr-only">Available repositories</h2>
        <div className={`private-access-card ${privateAccessAuthorized ? "is-authorized" : ""}`}>
          <span className="private-access-card__icon"><ShieldCheck size={19} aria-hidden="true" /></span>
          <div><strong>{privateAccessAuthorized ? "Private repository access granted" : privateAccessNeedsAttention ? "GitHub authorization needs attention" : "Private repository access is optional"}</strong><p>{privateAccessAuthorized ? "DevPilot can discover private repositories currently available to this GitHub account. Repository permissions are still checked for each operation." : privateAccessNeedsAttention ? "Reconnect GitHub access, then run a complete sync. Organization policy may also require approval; DevPilot cannot confirm that from a missing repository alone." : "Classic GitHub OAuth's repo scope is broad and can allow private repository read and write actions permitted to your GitHub account. Public features remain available if you decline."}</p></div>
          {!privateAccessAuthorized && <button type="button" disabled={authorizing} onClick={() => void handlePrivateAuthorization()}>{authorizing ? "Opening GitHub…" : privateAccessNeedsAttention ? "Reconnect GitHub access" : "Authorize private access"}</button>}
        </div>
        <p id="repository-picker-instructions" className="sr-only">
          Choose one repository. Use Tab to enter the repository choices and the arrow keys to move between choices.
        </p>
        <div className="repository-picker__toolbar">
          <label className="repository-search">
          <span className="sr-only">Search repositories</span>

          <input
            value={query}
            onChange={handleSearchChange}
            placeholder="Search repositories..."
            type="search"
            disabled={loading}
            aria-describedby="repository-search-hint"
          />

          <Search size={18} aria-hidden="true" />
          </label>
          <span id="repository-search-hint" className="sr-only">Type at least two characters to filter authorized repositories.</span>
          {!loading && !error && <><span className="repository-count">
            {filteredRepositories.length} {filteredRepositories.length === 1 ? "repository" : "repositories"}
          </span><button type="button" className="repository-sync-button" disabled={syncing} onClick={() => void syncAndReload()}><RefreshCw className={syncing ? "is-spinning" : ""} size={15} aria-hidden="true" />{syncing ? "Syncing…" : continuationPage ? "Continue sync" : "Sync GitHub"}</button></>}
        </div>

        {/* Repository list */}
        <fieldset
          id="repository-list"
          className={`repository-list ${
            showAll ? "repository-list--expanded" : ""
          }`}
          aria-describedby="repository-picker-instructions"
          aria-busy={loading}
          disabled={loading}
        >
          <legend className="sr-only">Repositories</legend>
          {loading && <div className="repository-skeleton" aria-label="Loading repositories" role="status">{Array.from({ length: 5 }, (_, index) => <span key={index}><i /><b /><small /></span>)}</div>}

          {error && !loading && (
            <div className="repository-state repository-state--error">
              <AlertCircle size={22} aria-hidden="true" />
              <strong>Repositories unavailable</strong>
              <span>{error}</span>
              <button type="button" onClick={() => void loadRepositories()} aria-label="Retry loading saved repositories"><RefreshCw size={15} aria-hidden="true" /> Retry</button>
            </div>
          )}

          {!loading &&
            !error &&
            visibleRepositories.map((repo) => {
              const selected = selectedRepository?.id === repo.id;
              const unavailable = repo.availability_status === "unavailable";

              return (
                <label
                  key={repo.id}
                  className={`repository-option ${
                    selected ? "is-selected" : ""
                  } ${unavailable ? "is-unavailable" : ""}`}
                >
                  <input
                    className="repository-option__input"
                    type="radio"
                    name="selected-repository"
                    value={repo.id}
                    checked={selected}
                    disabled={unavailable}
                    onChange={() => handleRepositorySelect(repo)}
                  />
                  <span
                    className={`repository-check ${
                      selected ? "is-selected" : ""
                    }`}
                    aria-hidden="true"
                  >
                    <span />
                  </span>

                  <span className="repository-option__github">
                    <FaGithub size={24} aria-hidden="true" />
                  </span>

                  <span className="repository-option__copy">
                    <strong>{repo.full_name ?? `${repo.owner}/${repo.name}`}</strong>
                    <small>{repo.description || "No description provided."}</small>
                  </span>
                  <span className="repository-option__metadata">
                    <span className={`repository-visibility ${repo.visibility.toLowerCase() === "private" ? "is-private" : ""}`}>
                      {repo.visibility.toLowerCase() === "private" && <LockKeyhole size={11} />}
                      {repo.visibility}
                    </span>
                    <span>{repo.language || "Language unavailable"}</span>
                    {selected && <span className="repository-selected-label">Selected</span>}
                    {unavailable && <span className="repository-unavailable-label">Historical · access unavailable</span>}
                  </span>
                </label>
              );
            })}

          {!loading && !error && filteredRepositories.length === 0 && (
            <div className="repository-state repository-state--empty">
              <img src={repositoriesEmptyIllustration} alt="" />
              <strong>{repositories.length ? "No matching repositories" : "No repositories available"}</strong>
              <span>{repositories.length ? "Try a different repository name, language, or description." : "GitHub did not return any repositories for this authorization."}</span>
              {!repositories.length && <button type="button" disabled={syncing} onClick={() => void syncAndReload()}><RefreshCw className={syncing ? "is-spinning" : ""} size={15} aria-hidden="true" /> {syncing ? "Syncing…" : "Sync from GitHub"}</button>}
            </div>
          )}
        </fieldset>

        {/* View all / Show less */}
        {!loading && !error && hasMoreRepositories && (
          <button
            type="button"
            className={`repository-view-all ${
              showAll ? "repository-view-all--expanded" : ""
            }`}
            onClick={handleToggleRepositories}
            aria-expanded={showAll}
            aria-controls="repository-list"
          >
            <span className="repository-view-all__content">
              <span className="repository-view-all__title">
                {showAll
                  ? "Show less"
                  : `View all ${filteredRepositories.length} repositories`}
              </span>

              <span className="repository-view-all__hint">
                {showAll
                  ? "Collapse repository list"
                  : "Browse all available repositories"}
              </span>
            </span>

            <span className="repository-view-all__icon">
              {showAll ? (
                <ChevronUp size={17} aria-hidden="true" />
              ) : (
                <ChevronDown size={17} aria-hidden="true" />
              )}
            </span>
          </button>
        )}
      </section>

      {refreshNotice && <div className="repository-refresh-notice" role="status" aria-live="polite">{refreshNotice}</div>}
      {syncError && <div className="repository-selection-warning" role="alert"><AlertCircle size={16} aria-hidden="true" /><span>{syncError} Saved repositories remain available.</span><button type="button" disabled={syncing} onClick={() => void syncAndReload()}>Retry sync</button></div>}

      {selectionWarning && (
        <div className="repository-selection-warning" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          <span>Please select one repository to continue.</span>
        </div>
      )}

      {/* Navigation */}
      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={requestLeave}
        >
          <ArrowLeft size={17} aria-hidden="true" />
          Back
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          onClick={handleContinueClick}
          disabled={loading}
        >
          Continue
          <ArrowRight size={17} aria-hidden="true" />
        </button>
      </footer>

      <ConfirmDialog
        open={showDialog}
        title={ONBOARDING_LEAVE_DIALOG.title}
        message={ONBOARDING_LEAVE_DIALOG.message}
        confirmLabel={ONBOARDING_LEAVE_DIALOG.confirmLabel}
        cancelLabel={ONBOARDING_LEAVE_DIALOG.cancelLabel}
        onConfirm={confirmLeave}
        onCancel={cancelLeave}
      />

    </OnboardingFrame>
  );
}

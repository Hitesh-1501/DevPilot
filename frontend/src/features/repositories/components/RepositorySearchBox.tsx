import {
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import { AlertCircle, FolderGit2, LoaderCircle, Search } from "lucide-react";

import { classifyApiError } from "../../../api/errorMessage";
import { useProfileStore } from "../../auth/store/profileStore";
import { CONNECTION_RESTORED_EVENT } from "../../auth/utils/connectivityState";
import { getRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import {
  nextRepositorySuggestionIndex,
  shouldLoadRepositorySuggestions,
} from "../utils/repositorySearch";
import "../styles/repository-search-box.css";

const SUGGESTION_LIMIT = 8;

interface RepositorySearchBoxProps {
  value: string;
  onValueChange: (value: string) => void;
  onSubmit: (value: string) => void;
  onSelect: (repository: GitHubRepository) => void;
  className?: string;
  placeholder?: string;
  buttonLabel?: string;
}

export function RepositorySearchBox({
  value,
  onValueChange,
  onSubmit,
  onSelect,
  className = "",
  placeholder = "Search repositories",
  buttonLabel = "Search",
}: RepositorySearchBoxProps) {
  const listId = useId();
  const accountId = useProfileStore((state) => state.profile?.id ?? null);
  const rootRef = useRef<HTMLDivElement>(null);
  const requestId = useRef(0);
  const controller = useRef<AbortController | null>(null);
  const debounceTimer = useRef<number | null>(null);
  const [suggestions, setSuggestions] = useState<GitHubRepository[]>([]);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [recoveryVersion, setRecoveryVersion] = useState(0);
  const normalized = value.trim();

  useEffect(() => {
    requestId.current += 1;
    if (debounceTimer.current !== null) window.clearTimeout(debounceTimer.current);
    debounceTimer.current = null;
    controller.current?.abort();
    setSuggestions([]);
    setActiveIndex(-1);
    setOpen(false);
    setLoading(false);
    setError(null);
  }, [accountId]);

  useEffect(() => {
    if (!shouldLoadRepositorySuggestions(normalized)) {
      requestId.current += 1;
      controller.current?.abort();
      setSuggestions([]);
      setActiveIndex(-1);
      setOpen(false);
      setLoading(false);
      setError(null);
      return;
    }

    debounceTimer.current = window.setTimeout(() => {
      debounceTimer.current = null;
      controller.current?.abort();
      const nextController = new AbortController();
      controller.current = nextController;
      const context = ++requestId.current;
      setLoading(true);
      setError(null);
      setOpen(true);
      void getRepositories(1, SUGGESTION_LIMIT, normalized, undefined, {
        signal: nextController.signal,
        timeout: 8_000,
      }).then((response) => {
        if (context !== requestId.current) return;
        setSuggestions(response.repositories);
        setActiveIndex(response.repositories.length ? 0 : -1);
      }).catch((reason) => {
        if (context !== requestId.current || nextController.signal.aborted) return;
        setSuggestions([]);
        setActiveIndex(-1);
        setError(classifyApiError(reason, "Repository suggestions are unavailable.").message);
      }).finally(() => {
        if (context === requestId.current) setLoading(false);
      });
    }, 180);

    return () => {
      if (debounceTimer.current !== null) window.clearTimeout(debounceTimer.current);
      debounceTimer.current = null;
    };
  }, [accountId, normalized, recoveryVersion]);

  useEffect(() => () => {
    requestId.current += 1;
    if (debounceTimer.current !== null) window.clearTimeout(debounceTimer.current);
    controller.current?.abort();
  }, []);

  useEffect(() => {
    const handleRecovery = () => setRecoveryVersion((current) => current + 1);
    window.addEventListener(CONNECTION_RESTORED_EVENT, handleRecovery);
    return () => window.removeEventListener(CONNECTION_RESTORED_EVENT, handleRecovery);
  }, []);

  useEffect(() => {
    if (!open) return;
    const close = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [open]);

  const choose = (repository: GitHubRepository) => {
    requestId.current += 1;
    if (debounceTimer.current !== null) window.clearTimeout(debounceTimer.current);
    debounceTimer.current = null;
    controller.current?.abort();
    setOpen(false);
    setActiveIndex(-1);
    setLoading(false);
    onSelect(repository);
  };

  const handleKeyDown = (event: ReactKeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Escape") {
      if (open) event.preventDefault();
      setOpen(false);
      setActiveIndex(-1);
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      if (!suggestions.length) return;
      event.preventDefault();
      setOpen(true);
      const direction = event.key as "ArrowDown" | "ArrowUp";
      setActiveIndex((current) => nextRepositorySuggestionIndex(current, direction, suggestions.length));
      return;
    }
    if (event.key === "Enter" && open && activeIndex >= 0 && suggestions[activeIndex]) {
      event.preventDefault();
      choose(suggestions[activeIndex]);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    requestId.current += 1;
    if (debounceTimer.current !== null) window.clearTimeout(debounceTimer.current);
    debounceTimer.current = null;
    controller.current?.abort();
    setOpen(false);
    setLoading(false);
    onSubmit(value.trim());
  };

  const showPanel = open && shouldLoadRepositorySuggestions(normalized);

  return <div className={`repository-search-box ${className}`.trim()} ref={rootRef}>
    <form role="search" onSubmit={submit}>
      <Search size={18} aria-hidden="true" />
      <input
        role="combobox"
        aria-label="Search repositories"
        aria-autocomplete="list"
        aria-expanded={showPanel}
        aria-controls={listId}
        aria-activedescendant={showPanel && activeIndex >= 0 ? `${listId}-${activeIndex}` : undefined}
        autoComplete="off"
        placeholder={placeholder}
        value={value}
        onChange={(event) => onValueChange(event.target.value)}
        onFocus={() => { if (shouldLoadRepositorySuggestions(normalized)) setOpen(true); }}
        onKeyDown={handleKeyDown}
      />
      {loading && <LoaderCircle className="repository-search-box__loader" size={15} aria-hidden="true" />}
      <button type="submit" aria-label="Submit repository search">{buttonLabel}</button>
    </form>

    {showPanel && <div id={listId} className="repository-search-box__suggestions" role="listbox" aria-label="Authorized repository suggestions">
      {loading && !suggestions.length ? <div className="repository-search-box__state" role="status">Searching authorized repositories…</div>
        : error ? <div className="repository-search-box__state is-error" role="status"><AlertCircle size={15} />{error}</div>
        : suggestions.length ? suggestions.map((repository, index) => <button
          id={`${listId}-${index}`}
          key={repository.id}
          type="button"
          role="option"
          aria-selected={index === activeIndex}
          className={index === activeIndex ? "is-active" : undefined}
          onMouseEnter={() => setActiveIndex(index)}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => choose(repository)}
        >
          <span className="repository-search-box__icon"><FolderGit2 size={17} /></span>
          <span><strong>{repository.full_name ?? `${repository.owner}/${repository.name}`}</strong><small>{repository.description?.trim() || `${repository.visibility} · ${repository.language ?? "Language unavailable"}`}</small></span>
          <em>{repository.visibility}</em>
        </button>)
        : <div className="repository-search-box__state" role="status">No authorized repositories match “{normalized}”.</div>}
    </div>}
  </div>;
}

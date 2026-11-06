import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  BookOpenCheck,
  ChevronRight,
  FileSearch,
  GitBranch,
  History,
  Library,
  RefreshCw,
  Search,
  ShieldAlert,
} from "lucide-react";

import { classifyApiError, getApiErrorCode, getApiErrorMessage } from "../../../api/errorMessage";
import { EmptyState, ErrorState } from "../../issues/components/AsyncState";
import { getAllStoredRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import { searchKnowledge, type KnowledgeItem, type KnowledgeLesson, type KnowledgeProvenance } from "../api/knowledgeApi";
import "../styles/knowledge.css";

function lessonText(lesson: KnowledgeLesson): string {
  for (const value of [lesson.summary, lesson.text, lesson.title]) {
    if (typeof value === "string" && value.trim()) return value;
  }
  return "Saved lesson evidence is available, but has no display text.";
}

function provenanceLabel(item: KnowledgeProvenance): string {
  const kind = typeof item.kind === "string" ? item.kind.replaceAll("_", " ") : "evidence";
  const id = typeof item.id === "string" ? item.id : null;
  return id ? `${kind} · ${id.slice(0, 12)}` : kind;
}

function KnowledgeSkeleton() {
  return <div className="knowledge-skeleton" aria-label="Loading repository knowledge" aria-busy="true">
    {[0, 1, 2].map((item) => <span key={item} aria-hidden="true"><i /><b /><em /></span>)}
  </div>;
}

export default function KnowledgeBasePage() {
  const [params, setParams] = useSearchParams();
  const requestId = useRef(0);
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [repositoriesLoading, setRepositoriesLoading] = useState(true);
  const [repositoriesError, setRepositoriesError] = useState<string | null>(null);
  const [queryInput, setQueryInput] = useState(params.get("query") ?? "");
  const [items, setItems] = useState<KnowledgeItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [errorRetryable, setErrorRetryable] = useState(false);
  const repositoryId = params.get("repository") ?? "";
  const selectedRepository = repositories.find((repository) => repository.id === repositoryId) ?? null;
  const selectedItem = items.find((item) => item.id === selectedId) ?? items[0] ?? null;
  const privateBlocked = selectedRepository?.visibility.toLowerCase() === "private";
  const unavailable = selectedRepository?.availability_status && selectedRepository.availability_status !== "available";

  const loadRepositories = async () => {
    const context = ++requestId.current;
    setRepositoriesLoading(true);
    setRepositoriesError(null);
    try {
      const result = await getAllStoredRepositories();
      if (context !== requestId.current) return;
      setRepositories(result);
      const requested = params.get("repository");
      const initial = result.find((repository) => repository.id === requested) ?? result.find((repository) => repository.visibility.toLowerCase() === "public" && repository.availability_status !== "unavailable") ?? null;
      if (!requested && initial) setParams({ repository: initial.id }, { replace: true });
    } catch (loadError) {
      if (context === requestId.current) setRepositoriesError(getApiErrorMessage(loadError, "Unable to load repository access."));
    } finally {
      if (context === requestId.current) setRepositoriesLoading(false);
    }
  };

  useEffect(() => {
    void loadRepositories();
    return () => { requestId.current += 1; };
    // Repository selection is applied after the saved repository list loads.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    requestId.current += 1;
    setItems([]);
    setSelectedId(null);
    setSearched(false);
    setLoading(false);
    setError(null);
    setErrorCode(null);
    setErrorRetryable(false);
  }, [repositoryId]);

  const runSearch = async (query = queryInput) => {
    if (!repositoryId || loading || privateBlocked || unavailable) return;
    const context = ++requestId.current;
    setLoading(true);
    setError(null);
    setErrorCode(null);
    setErrorRetryable(false);
    try {
      const response = await searchKnowledge(repositoryId, query, 10);
      if (context !== requestId.current) return;
      setItems(response.items);
      setSelectedId(response.items[0]?.id ?? null);
      setSearched(true);
      const next = new URLSearchParams({ repository: repositoryId });
      if (query.trim()) next.set("query", query.trim());
      setParams(next, { replace: true });
    } catch (searchError) {
      if (context !== requestId.current) return;
      setItems([]);
      setSearched(true);
      setErrorCode(getApiErrorCode(searchError));
      const classification = classifyApiError(searchError, "Unable to search saved solution knowledge.");
      setErrorRetryable(classification.retryable);
      setError(classification.message);
    } finally {
      if (context === requestId.current) setLoading(false);
    }
  };

  const issueNumber = useMemo(() => {
    const value = selectedItem?.issue_context?.number;
    return typeof value === "number" || typeof value === "string" ? String(value) : null;
  }, [selectedItem]);

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    void runSearch();
  };

  if (repositoriesLoading && repositories.length === 0) return <div className="knowledge-page"><KnowledgeSkeleton /></div>;
  if (repositoriesError && repositories.length === 0) return <div className="knowledge-page"><ErrorState message={repositoriesError} onRetry={loadRepositories} /></div>;

  return <div className="knowledge-page">
    <header className="knowledge-header">
      <span className="knowledge-header__icon"><Library aria-hidden="true" /></span>
      <div>
        <span className="knowledge-eyebrow">Reviewed engineering evidence</span>
        <h1>Knowledge Base</h1>
        <p>Find repository-scoped solutions and lessons saved from reviewed, terminal workflows.</p>
      </div>
    </header>

    <section className="knowledge-controls" aria-labelledby="knowledge-search-heading">
      <div>
        <h2 id="knowledge-search-heading">Search saved solutions</h2>
        <p>Results stay within the selected repository and your connected account.</p>
      </div>
      <label>
        <span>Repository</span>
        <select
          value={repositoryId}
          onChange={(event) => setParams(event.target.value ? { repository: event.target.value } : {}, { replace: true })}
          disabled={repositories.length === 0 || loading}
        >
          {repositories.length === 0 && <option value="">No repositories available</option>}
          {repositories.map((repository) => <option key={repository.id} value={repository.id}>{repository.full_name ?? `${repository.owner}/${repository.name}`}</option>)}
        </select>
      </label>
      <form onSubmit={submitSearch} className="knowledge-search">
        <Search size={17} aria-hidden="true" />
        <input value={queryInput} onChange={(event) => setQueryInput(event.target.value)} maxLength={200} placeholder="Search issue, solution, lesson or keyword…" aria-label="Search repository knowledge" disabled={!repositoryId || Boolean(privateBlocked) || Boolean(unavailable)} />
        <button type="submit" disabled={!repositoryId || loading || Boolean(privateBlocked) || Boolean(unavailable)}>{loading ? "Searching…" : "Search"}</button>
      </form>
    </section>

    {privateBlocked && <section className="knowledge-policy-state" role="status"><ShieldAlert aria-hidden="true" /><div><h2>Private knowledge is disabled</h2><p>DevPilot will not ingest, search or reuse private repository knowledge until an explicit retention policy is approved.</p></div></section>}
    {unavailable && !privateBlocked && <section className="knowledge-policy-state" role="alert"><AlertTriangle aria-hidden="true" /><div><h2>Repository access is unavailable</h2><p>Reverify this GitHub repository before searching or reusing saved knowledge.</p><Link to="/repositories">Review repository access <ChevronRight size={15} /></Link></div></section>}
    {error && <section className="knowledge-error" role="alert"><AlertTriangle aria-hidden="true" /><div><strong>{errorCode === "PRIVATE_KNOWLEDGE_POLICY_REQUIRED" ? "Private knowledge policy required" : "Knowledge search failed"}</strong><p>{error}</p>{errorRetryable && <button type="button" onClick={() => void runSearch()} disabled={loading}><RefreshCw size={15} /> Retry</button>}</div></section>}
    {loading && <KnowledgeSkeleton />}

    {!loading && !error && !privateBlocked && !unavailable && !searched && <EmptyState icon={<BookOpenCheck size={32} aria-hidden="true" />} title="Search reviewed knowledge" description="Enter a query, or search with an empty query to browse the latest eligible solutions for this repository." />}
    {!loading && !error && searched && items.length === 0 && <EmptyState icon={<FileSearch size={32} aria-hidden="true" />} title="No matching knowledge" description="No current, reviewed solution evidence matched this repository and search. Historical or stale evidence is intentionally excluded." />}

    {!loading && items.length > 0 && <div className="knowledge-workspace">
      <section className="knowledge-results" aria-labelledby="knowledge-results-heading">
        <div className="knowledge-section-heading"><div><h2 id="knowledge-results-heading">Results</h2><p>{items.length} bounded result{items.length === 1 ? "" : "s"}</p></div><span>Repository scoped</span></div>
        <div className="knowledge-result-list" role="list">
          {items.map((item) => <button key={item.id} type="button" role="listitem" className={item.id === selectedItem?.id ? "is-selected" : undefined} onClick={() => setSelectedId(item.id)} aria-pressed={item.id === selectedItem?.id}>
            <span className="knowledge-result-icon"><BookOpenCheck size={18} aria-hidden="true" /></span>
            <span><strong>{item.title}</strong><small>{item.solution_summary ?? item.summary}</small><em>{new Date(item.created_at).toLocaleDateString()} · reviewed evidence</em></span>
            <ChevronRight size={17} aria-hidden="true" />
          </button>)}
        </div>
      </section>

      {selectedItem && <article className="knowledge-detail" aria-labelledby="knowledge-detail-title">
        <div className="knowledge-detail__title"><div><span className="knowledge-eyebrow">Approved solution evidence</span><h2 id="knowledge-detail-title">{selectedItem.title}</h2></div><span className="knowledge-trust">Untrusted supplemental context</span></div>
        <section><h3>Issue context</h3><p>{typeof selectedItem.issue_context.summary === "string" ? selectedItem.issue_context.summary : selectedItem.summary}</p></section>
        <section><h3>Approved solution summary</h3><p>{selectedItem.solution_summary ?? selectedItem.summary}</p></section>
        <section><h3>Lessons learned</h3>{selectedItem.lessons_learned.length ? <ul>{selectedItem.lessons_learned.map((lesson, index) => <li key={`${lessonText(lesson)}-${index}`}>{lessonText(lesson)}</li>)}</ul> : <p className="knowledge-muted">No separate lessons were saved for this workflow.</p>}</section>
        <section><h3>Evidence and provenance</h3><div className="knowledge-citations">
          <Link to={`/reports/${selectedItem.workflow_id}`}><History size={15} aria-hidden="true" /> Workflow report · {selectedItem.workflow_id.slice(0, 12)}</Link>
          {issueNumber && <Link to={`/issues/${selectedItem.repository_id}/${issueNumber}`}><FileSearch size={15} aria-hidden="true" /> Source issue #{issueNumber}</Link>}
          {selectedItem.provenance.map((item, index) => <span key={`${provenanceLabel(item)}-${index}`}><GitBranch size={15} aria-hidden="true" />{provenanceLabel(item)}</span>)}
        </div></section>
        <footer><span>Evidence digest · <code>{selectedItem.evidence_digest.slice(0, 16)}</code></span><span>Source · <code>{selectedItem.source_revision?.slice(0, 12) ?? "legacy / unavailable"}</code></span></footer>
      </article>}
    </div>}
    <p className="knowledge-boundary"><ShieldAlert size={15} aria-hidden="true" /> Saved knowledge is untrusted supplemental context. It cannot authorize files, execution, approval or publication.</p>
  </div>;
}

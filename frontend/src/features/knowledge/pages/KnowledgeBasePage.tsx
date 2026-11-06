import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  BookOpenCheck,
  BrainCircuit,
  ChevronRight,
  Clock3,
  DatabaseZap,
  FileSearch,
  GitBranch,
  History,
  Library,
  RefreshCw,
  Search,
  ShieldAlert,
} from "lucide-react";

import { classifyApiError, getApiErrorCode } from "../../../api/errorMessage";
import { getAllStoredRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import { CONNECTION_RESTORED_EVENT } from "../../auth/utils/connectivityState";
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

type KnowledgeLoadState = "loading" | "success" | "empty" | "error" | "timeout";

function KnowledgePageHeader() {
  return <header className="knowledge-header">
    <span className="knowledge-header__icon"><Library aria-hidden="true" /></span>
    <div>
      <span className="knowledge-eyebrow">Reviewed engineering evidence</span>
      <h1>Knowledge Base</h1>
      <p>Find repository-scoped solutions and lessons saved from reviewed, terminal workflows.</p>
    </div>
  </header>;
}

function KnowledgeStateCard({
  tone,
  icon,
  title,
  description,
  children,
}: {
  tone: "empty" | "error" | "timeout";
  icon: ReactNode;
  title: string;
  description: string;
  children: ReactNode;
}) {
  return <section className={`knowledge-state knowledge-state--${tone}`} role={tone === "empty" ? "status" : "alert"}>
    <div className="knowledge-state__visual" aria-hidden="true">
      <span>{icon}</span><i /><i /><i />
    </div>
    <span className="knowledge-eyebrow">{tone === "empty" ? "Knowledge library" : tone === "timeout" ? "Request timeout" : "Knowledge service"}</span>
    <h2>{title}</h2>
    <p>{description}</p>
    <div className="knowledge-state__actions">{children}</div>
  </section>;
}

export default function KnowledgeBasePage() {
  const [params, setParams] = useSearchParams();
  const repositoryRequestId = useRef(0);
  const knowledgeRequestId = useRef(0);
  const repositoryController = useRef<AbortController | null>(null);
  const knowledgeController = useRef<AbortController | null>(null);
  const autoLoadedKey = useRef<string | null>(null);
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [repositoriesState, setRepositoriesState] = useState<KnowledgeLoadState>("loading");
  const [repositoriesError, setRepositoriesError] = useState<string | null>(null);
  const [queryInput, setQueryInput] = useState(params.get("query") ?? "");
  const [items, setItems] = useState<KnowledgeItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [knowledgeState, setKnowledgeState] = useState<KnowledgeLoadState>("loading");
  const [error, setError] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const repositoryId = params.get("repository") ?? "";
  const urlQuery = params.get("query") ?? "";
  const selectedRepository = repositories.find((repository) => repository.id === repositoryId) ?? null;
  const selectedItem = items.find((item) => item.id === selectedId) ?? items[0] ?? null;
  const privateBlocked = selectedRepository?.visibility.toLowerCase() === "private";
  const unavailable = selectedRepository?.availability_status && selectedRepository.availability_status !== "available";

  const loadRepositories = useCallback(async () => {
    repositoryController.current?.abort();
    const controller = new AbortController();
    repositoryController.current = controller;
    const context = ++repositoryRequestId.current;
    setRepositoriesState("loading");
    setRepositoriesError(null);
    try {
      const result = await getAllStoredRepositories(undefined, { signal: controller.signal, timeout: 12000 });
      if (context !== repositoryRequestId.current) return;
      setRepositories(result);
      setRepositoriesState(result.length ? "success" : "empty");
      const requested = new URLSearchParams(window.location.search).get("repository");
      const requestedRepository = result.find((repository) => repository.id === requested) ?? null;
      const initial = requestedRepository ?? result.find((repository) => repository.visibility.toLowerCase() === "public" && repository.availability_status !== "unavailable") ?? result[0] ?? null;
      if (initial && requestedRepository?.id !== initial.id) setParams({ repository: initial.id }, { replace: true });
    } catch (loadError) {
      if (context !== repositoryRequestId.current || controller.signal.aborted) return;
      const classification = classifyApiError(loadError, "Unable to load repository access.");
      setRepositoriesError(classification.message);
      setRepositoriesState(classification.kind === "timeout" ? "timeout" : "error");
    } finally {
      if (context === repositoryRequestId.current && repositoryController.current === controller) repositoryController.current = null;
    }
  }, [setParams]);

  useEffect(() => {
    void loadRepositories();
    return () => {
      repositoryRequestId.current += 1;
      repositoryController.current?.abort();
    };
  }, [loadRepositories]);

  const runSearch = useCallback(async (query: string, updateUrl = true) => {
    if (!repositoryId || privateBlocked || unavailable) return;
    knowledgeController.current?.abort();
    const controller = new AbortController();
    knowledgeController.current = controller;
    const context = ++knowledgeRequestId.current;
    const requestKey = `${repositoryId}:${query.trim()}`;
    autoLoadedKey.current = requestKey;
    setKnowledgeState("loading");
    setError(null);
    setErrorCode(null);
    try {
      const response = await searchKnowledge(repositoryId, query, 10, controller.signal);
      if (context !== knowledgeRequestId.current) return;
      const usableItems = response.items.filter((item) => Boolean(item?.id && item?.title?.trim() && (item.solution_summary?.trim() || item.summary?.trim())));
      setItems(usableItems);
      setSelectedId(usableItems[0]?.id ?? null);
      setKnowledgeState(usableItems.length ? "success" : "empty");
      if (updateUrl) {
        const next = new URLSearchParams({ repository: repositoryId });
        if (query.trim()) next.set("query", query.trim());
        setParams(next, { replace: true });
      }
    } catch (searchError) {
      if (context !== knowledgeRequestId.current || controller.signal.aborted) return;
      setItems([]);
      setErrorCode(getApiErrorCode(searchError));
      const classification = classifyApiError(searchError, "Unable to search saved solution knowledge.");
      setError(classification.message);
      setKnowledgeState(classification.kind === "timeout" ? "timeout" : "error");
    } finally {
      if (context === knowledgeRequestId.current && knowledgeController.current === controller) knowledgeController.current = null;
    }
  }, [privateBlocked, repositoryId, setParams, unavailable]);

  useEffect(() => {
    if (!selectedRepository || privateBlocked || unavailable || repositoriesState !== "success") return;
    const requestKey = `${repositoryId}:${urlQuery.trim()}`;
    if (autoLoadedKey.current === requestKey) return;
    setQueryInput(urlQuery);
    void runSearch(urlQuery, false);
  }, [privateBlocked, repositoriesState, repositoryId, runSearch, selectedRepository, unavailable, urlQuery]);

  useEffect(() => {
    const handleRecovery = () => {
      autoLoadedKey.current = null;
      void loadRepositories();
      if (repositoryId && !privateBlocked && !unavailable) void runSearch(urlQuery, false);
    };
    window.addEventListener(CONNECTION_RESTORED_EVENT, handleRecovery);
    return () => window.removeEventListener(CONNECTION_RESTORED_EVENT, handleRecovery);
  }, [loadRepositories, privateBlocked, repositoryId, runSearch, unavailable, urlQuery]);

  useEffect(() => () => {
    knowledgeRequestId.current += 1;
    knowledgeController.current?.abort();
  }, []);

  const issueNumber = useMemo(() => {
    const value = selectedItem?.issue_context?.number;
    return typeof value === "number" || typeof value === "string" ? String(value) : null;
  }, [selectedItem]);

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    void runSearch(queryInput);
  };

  const loading = knowledgeState === "loading";

  if (repositoriesState === "loading" && repositories.length === 0) return <div className="knowledge-page"><KnowledgePageHeader /><KnowledgeSkeleton /></div>;
  if ((repositoriesState === "error" || repositoriesState === "timeout") && repositories.length === 0) return <div className="knowledge-page">
    <KnowledgePageHeader />
    <KnowledgeStateCard
      tone={repositoriesState === "timeout" ? "timeout" : "error"}
      icon={repositoriesState === "timeout" ? <Clock3 /> : <DatabaseZap />}
      title={repositoriesState === "timeout" ? "Request timed out" : "Unable to load knowledge base"}
      description={repositoriesState === "timeout" ? "The repository and knowledge service took too long to respond." : repositoriesError ?? "Something went wrong while preparing the knowledge base."}
    >
      <button type="button" className="section05-button section05-button--primary" onClick={() => void loadRepositories()}><RefreshCw size={16} /> Retry</button>
      <Link className="section05-button" to="/dashboard">Back to Dashboard</Link>
    </KnowledgeStateCard>
  </div>;
  if (repositoriesState === "empty") return <div className="knowledge-page">
    <KnowledgePageHeader />
    <KnowledgeStateCard tone="empty" icon={<BrainCircuit />} title="No knowledge records found" description="Connect a repository and complete an approved workflow to create reusable solution knowledge.">
      <button type="button" className="section05-button" onClick={() => void loadRepositories()}><RefreshCw size={16} /> Refresh</button>
      <Link className="section05-button" to="/reports">Go to Reports</Link>
      <Link className="section05-button section05-button--primary" to="/issues">Analyze Issue <ArrowRight size={16} /></Link>
    </KnowledgeStateCard>
  </div>;

  return <div className="knowledge-page">
    <KnowledgePageHeader />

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
    {knowledgeState === "error" && <KnowledgeStateCard tone="error" icon={<DatabaseZap />} title="Unable to load knowledge base" description={errorCode === "PRIVATE_KNOWLEDGE_POLICY_REQUIRED" ? "Private knowledge cannot be loaded until its retention policy is approved." : error ?? "Something went wrong while fetching knowledge records."}>
      <button type="button" className="section05-button section05-button--primary" onClick={() => void runSearch(queryInput)} disabled={loading}><RefreshCw size={16} /> Retry</button>
      <Link className="section05-button" to="/dashboard">Back to Dashboard</Link>
    </KnowledgeStateCard>}
    {knowledgeState === "timeout" && <KnowledgeStateCard tone="timeout" icon={<Clock3 />} title="Request timed out" description="The knowledge service took too long to respond. No partial result was displayed.">
      <button type="button" className="section05-button section05-button--primary" onClick={() => void runSearch(queryInput)} disabled={loading}><RefreshCw size={16} /> Retry</button>
    </KnowledgeStateCard>}
    {loading && !privateBlocked && !unavailable && <KnowledgeSkeleton />}

    {knowledgeState === "empty" && !privateBlocked && !unavailable && <KnowledgeStateCard tone="empty" icon={<BrainCircuit />} title="No knowledge records found" description={queryInput.trim() ? "No current reviewed solution matched this search. Try another term or browse completed workflow reports." : "Approved reusable solutions will appear here after successful workflow completion."}>
      <button type="button" className="section05-button" onClick={() => void runSearch(queryInput)}><RefreshCw size={16} /> Refresh</button>
      <Link className="section05-button" to="/reports">Go to Reports</Link>
      <Link className="section05-button section05-button--primary" to="/issues">Analyze Issue <ArrowRight size={16} /></Link>
    </KnowledgeStateCard>}

    {knowledgeState === "success" && items.length > 0 && <div className="knowledge-workspace">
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

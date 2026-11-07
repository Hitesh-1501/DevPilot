import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Activity, ArrowDown, ArrowUp, BarChart3, CheckCircle2, ChevronLeft,
  ChevronRight, CircleX, Clock3, Filter, GitBranch, RefreshCw, Search,
  SlidersHorizontal,
} from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import reportsEmptyIllustration from "../../../assets/reports-empty.svg";
import { getAllStoredRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import { getReports, type ReportsResponse } from "../api/applicationApi";
import { PremiumMetricCard } from "../components/PremiumMetricCard";
import { ThemedDatePicker } from "../../../components/ThemedDatePicker";
import {
  formatDuration, formatStage, formatStatus, reportStatusTone, trendPath,
} from "../utils/reportPresentation";
import {
  DEFAULT_REPORTS_URL_STATE, parseReportsUrlState, serializeReportsUrlState,
  nextReportsSort, reportsAriaSort, reportsSortActionLabel, updateReportsUrlState,
  type ReportsSortKey,
} from "../utils/reportsUrlState";
import "../styles/application.css";

type FilterDraft = { status: string; repositoryId: string; dateFrom: string; dateTo: string };
const STAGE_COLORS = ["#8b5cf6", "#06b6d4", "#22c55e", "#f59e0b", "#ef4444", "#64748b"];

function ReportsSkeleton() {
  return <div className="reports-skeleton" aria-label="Loading workflow reports" aria-busy="true">
    <div className="reports-skeleton__metrics">{[0, 1, 2, 3].map((item) => <span key={item} />)}</div>
    <div className="reports-skeleton__charts"><span /><span /></div>
    <div className="reports-skeleton__table">{[0, 1, 2, 3, 4].map((item) => <span key={item} />)}</div>
  </div>;
}

function SuccessTrend({ data }: { data: ReportsResponse["trend"] }) {
  const points = trendPath(data);
  if (!points) return <div className="reports-chart-empty"><Activity size={22} /><span>Not enough dated workflow history to draw a trend.</span></div>;
  return <div className="reports-trend" role="img" aria-label="Successful workflows by start date">
    <svg viewBox="0 0 620 185" preserveAspectRatio="none" aria-hidden="true">
      <line x1="35" y1="20" x2="35" y2="155" /><line x1="35" y1="155" x2="600" y2="155" />
      <line x1="35" y1="87" x2="600" y2="87" className="reports-trend__grid" />
      <path d={`${points.area} L ${points.lastX} 155 L 35 155 Z`} className="reports-trend__area" />
      <path d={points.line} className="reports-trend__line" pathLength={1} />
      {points.points.map((point) => <circle key={point.date} cx={point.x} cy={point.y} r="4" />)}
    </svg>
    <div className="reports-trend__labels"><span>{data[0]?.date}</span><span>{data.at(-1)?.date}</span></div>
  </div>;
}

function StageDistribution({ counts }: { counts: Record<string, number> }) {
  const entries = Object.entries(counts).filter(([, count]) => count > 0).sort((a, b) => b[1] - a[1]);
  const total = entries.reduce((sum, [, count]) => sum + count, 0);
  if (!total) return <div className="reports-chart-empty"><GitBranch size={22} /><span>No saved stage data for these filters.</span></div>;
  let cursor = 0;
  const stops = entries.map(([, count], index) => {
    const start = cursor; cursor += count / total * 100;
    return `${STAGE_COLORS[index % STAGE_COLORS.length]} ${start}% ${cursor}%`;
  }).join(", ");
  return <div className="reports-stage-chart">
    <div className="reports-donut" style={{ background: `conic-gradient(${stops})` }}><span><strong>{total}</strong>runs</span></div>
    <ul>{entries.map(([stage, count], index) => <li key={stage}><i style={{ background: STAGE_COLORS[index % STAGE_COLORS.length] }} /><span>{formatStage(stage)}</span><strong>{count}</strong></li>)}</ul>
  </div>;
}

export default function ReportsPage() {
  const [urlParams, setUrlParams] = useSearchParams();
  const urlKey = urlParams.toString();
  const applied = useMemo(() => parseReportsUrlState(new URLSearchParams(urlKey)), [urlKey]);
  const appliedFilters: FilterDraft = {
    status: applied.status,
    repositoryId: applied.repositoryId,
    dateFrom: applied.dateFrom,
    dateTo: applied.dateTo,
  };
  const [data, setData] = useState<ReportsResponse | null>(null);
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [draft, setDraft] = useState<FilterDraft>(appliedFilters);
  const [searchDraft, setSearchDraft] = useState(applied.search);
  const [retryKey, setRetryKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const manualRefresh = useRef(false);
  const [refreshNotice, setRefreshNotice] = useState<string | null>(null);
  const dateError = draft.dateFrom && draft.dateTo && draft.dateFrom > draft.dateTo
    ? "From date must be on or before To date." : null;

  useEffect(() => { void getAllStoredRepositories().then(setRepositories).catch(() => setRepositories([])); }, []);
  useEffect(() => {
    setDraft({
      status: applied.status,
      repositoryId: applied.repositoryId,
      dateFrom: applied.dateFrom,
      dateTo: applied.dateTo,
    });
    setSearchDraft(applied.search);
  }, [applied.dateFrom, applied.dateTo, applied.repositoryId, applied.search, applied.status]);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(null);
    void getReports({
      status: applied.status || undefined, repository_id: applied.repositoryId || undefined,
      date_from: applied.dateFrom || undefined, date_to: applied.dateTo || undefined,
      search: applied.search || undefined, sort_by: applied.sortBy, sort_direction: applied.sortDirection,
      page: applied.page, per_page: 20,
    }).then((result) => { if (active) { setData(result); if (manualRefresh.current) setRefreshNotice("Reports refreshed."); } })
      .catch((reason) => { if (active) setError(getApiErrorMessage(reason, "Reports are unavailable.")); })
      .finally(() => { if (active) { setLoading(false); manualRefresh.current = false; } });
    return () => { active = false; };
  }, [applied.dateFrom, applied.dateTo, applied.page, applied.repositoryId, applied.search, applied.sortBy, applied.sortDirection, applied.status, retryKey]);

  const hasFilters = Boolean(Object.values(appliedFilters).some(Boolean) || applied.search);
  const applyFilters = (event: FormEvent) => {
    event.preventDefault();
    if (dateError) return;
    setUrlParams(updateReportsUrlState(applied, draft, true));
  };
  const applySearch = (event: FormEvent) => {
    event.preventDefault();
    setUrlParams(updateReportsUrlState(applied, { search: searchDraft.trim().slice(0, 120) }, true));
  };
  const clearFilters = () => setUrlParams(serializeReportsUrlState(DEFAULT_REPORTS_URL_STATE));
  const changeSort = (key: ReportsSortKey) => {
    if (loading) return;
    setUrlParams(updateReportsUrlState(applied, nextReportsSort(applied, key), true));
  };
  const sortIcon = (key: ReportsSortKey) => applied.sortBy === key
    ? (applied.sortDirection === "asc" ? <ArrowUp size={13} /> : <ArrowDown size={13} />) : null;
  const canonicalParams = serializeReportsUrlState(applied).toString();
  const returnTo = `/reports${canonicalParams ? `?${canonicalParams}` : ""}`;

  return <main className="application-page reports-page">
    <header className="reports-heading">
      <div className="reports-heading__title"><span><BarChart3 size={25} /></span><div><h1>Reports</h1><p>Measure saved workflow outcomes from approved plans through post-change review.</p></div></div>
      <div className="reports-heading__actions"><span>Last updated <strong>{data?.last_updated_at ? new Date(data.last_updated_at).toLocaleString() : "Unavailable"}</strong></span><button type="button" onClick={() => { setRefreshNotice(null); manualRefresh.current = true; setRetryKey((value) => value + 1); }} disabled={loading}><RefreshCw size={16} className={loading ? "is-spinning" : ""} />Refresh</button></div>
    </header>
    {refreshNotice && <p className="sr-only" role="status" aria-live="polite">{refreshNotice}</p>}

    <form className="reports-filters" onSubmit={applyFilters} aria-label="Report filters">
      <div className="reports-filters__label"><SlidersHorizontal size={17} /><span><strong>Filter reports</strong><small>Metrics and charts update from the same saved runs.</small></span></div>
      <label>Status<select value={draft.status} onChange={(e) => setDraft({ ...draft, status: e.target.value })}><option value="">All statuses</option><option value="running">Running</option><option value="ready_for_execution">Ready for coding</option><option value="coding_complete">Coding complete</option><option value="validation_failed">Validation failed</option><option value="awaiting_publication">Awaiting publication</option><option value="completed">Published</option><option value="failed">Failed</option><option value="cancelled">Cancelled</option></select></label>
      <label>Repository<select value={draft.repositoryId} onChange={(e) => setDraft({ ...draft, repositoryId: e.target.value })}><option value="">All repositories</option>{repositories.map((repository) => <option value={repository.id} key={repository.id}>{repository.full_name}</option>)}</select></label>
      <label>From<ThemedDatePicker ariaLabel="From date" value={draft.dateFrom} onChange={(dateFrom) => setDraft({ ...draft, dateFrom })} invalid={Boolean(dateError)} /></label>
      <label>To<ThemedDatePicker ariaLabel="To date" value={draft.dateTo} onChange={(dateTo) => setDraft({ ...draft, dateTo })} invalid={Boolean(dateError)} /></label>
      <button type="submit" disabled={Boolean(dateError) || loading}><Filter size={15} />Apply</button>
      {dateError && <p className="reports-filters__error" role="alert">{dateError}</p>}
    </form>

    {error && <div className="application-error reports-error" role="alert"><span><strong>Unable to load reports.</strong>{error}{data ? " Previously loaded report data remains visible." : ""}</span><button onClick={() => setRetryKey((value) => value + 1)}>Try again</button></div>}
    {loading && !data ? <ReportsSkeleton /> : data && <div className={`reports-loaded${loading ? " is-refreshing" : ""}`} aria-busy={loading}>
      <section className="reports-metric-grid" aria-label="Workflow report summary">
        <PremiumMetricCard icon={BarChart3} label="Total workflows" value={data.pagination.total_count} helper="Matching the active filters" tone="blue" />
        <PremiumMetricCard icon={CheckCircle2} label="Successful" value={data.successful_run_count} helper={data.success_rate_percent === null ? "No terminal runs" : `${data.success_rate_percent}% of terminal runs`} tone="green" />
        <PremiumMetricCard icon={CircleX} label="Failed" value={data.failed_run_count} helper="Run, task, or validation failure" tone="red" />
        <PremiumMetricCard icon={Clock3} label="Avg. execution" value={formatDuration(data.average_duration_seconds)} helper="Finished runs with valid timestamps" tone="violet" />
      </section>

      {data.runs.length === 0 ? <section className="reports-empty-showcase" aria-labelledby="reports-empty-title">
        <img src={reportsEmptyIllustration} alt="" />
        <h2 id="reports-empty-title">{hasFilters ? "No reports found" : "No reports yet"}</h2>
        <p>{hasFilters ? "No saved workflow reports match the current filters. Clear them to review all recorded runs." : "Completed and failed workflow evidence will appear here after a saved engineering run records results."}</p>
        <div><Link to="/engineering-plan" className="is-primary"><GitBranch size={16} />Go to AI Workflow</Link><button type="button" onClick={clearFilters} disabled={!hasFilters}><Filter size={16} />Clear filters</button></div>
      </section> : <>
      <section className="reports-charts">
        <article><header><div><h2>Success trend</h2><p>Validated workflow outcomes by start date</p></div><span>{data.successful_run_count} successful</span></header><SuccessTrend data={data.trend} /></article>
        <article><header><div><h2>Stage distribution</h2><p>Persisted current stage for matching runs</p></div></header><StageDistribution counts={data.stage_counts} /></article>
      </section>

      <section className="reports-table-panel">
        <header><div><h2>Workflow history</h2><p>{data.pagination.total_count} saved {data.pagination.total_count === 1 ? "run" : "runs"}</p></div><form onSubmit={applySearch}><Search size={16} /><input value={searchDraft} onChange={(e) => setSearchDraft(e.target.value)} maxLength={120} placeholder="Search issue or repository" aria-label="Search reports" /><button type="submit">Search</button></form></header>
        <div className="application-table-wrap reports-table-wrap"><table><thead><tr><th aria-sort={reportsAriaSort("issue", applied)}><button type="button" disabled={loading} aria-label={reportsSortActionLabel("issue or repository", "issue", applied)} onClick={() => changeSort("issue")}>Issue / repository {sortIcon("issue")}</button></th><th aria-sort={reportsAriaSort("status", applied)}><button type="button" disabled={loading} aria-label={reportsSortActionLabel("workflow status", "status", applied)} onClick={() => changeSort("status")}>Workflow status {sortIcon("status")}</button></th><th>Tasks</th><th>Code changes</th><th>Validation</th><th aria-sort={reportsAriaSort("started", applied)}><button type="button" disabled={loading} aria-label={reportsSortActionLabel("start time", "started", applied)} onClick={() => changeSort("started")}>Started {sortIcon("started")}</button></th><th aria-sort={reportsAriaSort("updated", applied)}><button type="button" disabled={loading} aria-label={reportsSortActionLabel("last update", "updated", applied)} onClick={() => changeSort("updated")}>Updated {sortIcon("updated")}</button></th><th>Actions</th></tr></thead><tbody>{data.runs.map((run) => <tr key={run.id}>
          <td data-label="Issue / repository"><strong>#{run.issue_number} {run.issue_title}</strong><small>{run.repository_full_name}</small></td>
          <td data-label="Workflow status"><span className={`application-status application-status--${reportStatusTone(run.status)}`}>{formatStatus(run.status)}</span><small>{formatStage(run.current_stage)}</small></td>
          <td data-label="Tasks"><strong>{run.completed_tasks}/{run.task_count}</strong><small>{run.failed_tasks ? `${run.failed_tasks} failed` : "completed"}</small></td>
          <td data-label="Code changes"><strong>{run.code_changes}</strong><small>saved {run.code_changes === 1 ? "proposal" : "proposals"}</small></td>
          <td data-label="Validation">{run.validation_status ? <><span className={`application-status application-status--${reportStatusTone(run.validation_status)}`}>{formatStatus(run.validation_status)}</span><small>Tests: {formatStatus(run.test_status)}{run.review_findings === null ? "" : ` · ${run.review_findings} findings`}</small></> : <><span className="application-status">Not run</span><small>No saved post-change result</small></>}</td>
          <td data-label="Started"><time dateTime={run.created_at}>{new Date(run.created_at).toLocaleDateString()}</time><small>{new Date(run.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</small></td>
          <td data-label="Updated"><time dateTime={run.updated_at}>{new Date(run.updated_at).toLocaleDateString()}</time><small>{new Date(run.updated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</small></td>
          <td data-label="Actions"><div className="application-links"><Link className="is-primary" to={`/reports/${run.id}?${new URLSearchParams({ from: returnTo })}`}>Report</Link><Link to={`/issues/${run.repository_id}/${run.issue_number}/workflow?runId=${run.id}`}>Workflow</Link><Link to={`/issues/${run.repository_id}/${run.issue_number}/analysis`}>Analysis</Link><Link to={`/issues/${run.repository_id}/${run.issue_number}/engineering-plan?plan=${encodeURIComponent(run.plan_id)}`}>Plan</Link></div></td>
        </tr>)}</tbody></table></div>
      </section>
      </>}
    </div>}
    {data && data.pagination.total_pages > 1 && <nav className="application-pagination" aria-label="Reports pagination"><button disabled={!data.pagination.has_previous || loading} onClick={() => setUrlParams(updateReportsUrlState(applied, { page: applied.page - 1 }))}><ChevronLeft size={16} />Previous</button><span>Page {applied.page} of {data.pagination.total_pages}</span><button disabled={!data.pagination.has_next || loading} onClick={() => setUrlParams(updateReportsUrlState(applied, { page: applied.page + 1 }))}>Next<ChevronRight size={16} /></button></nav>}
  </main>;
}

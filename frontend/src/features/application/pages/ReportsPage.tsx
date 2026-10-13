import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BarChart3, ChevronLeft, ChevronRight } from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { getAllStoredRepositories, type GitHubRepository } from "../../onboarding/api/githubApi";
import { getReports, type ReportsResponse } from "../api/applicationApi";
import "../styles/application.css";

export default function ReportsPage() {
  const [data, setData] = useState<ReportsResponse | null>(null);
  const [repositories, setRepositories] = useState<GitHubRepository[]>([]);
  const [status, setStatus] = useState("");
  const [repositoryId, setRepositoryId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);
  const [retryKey, setRetryKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { void getAllStoredRepositories().then(setRepositories).catch(() => setRepositories([])); }, []);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(null);
    void getReports({ status: status || undefined, repository_id: repositoryId || undefined, date_from: dateFrom || undefined, date_to: dateTo || undefined, page, per_page: 20 })
      .then((result) => { if (active) setData(result); })
      .catch((reason) => { if (active) setError(getApiErrorMessage(reason, "Reports are unavailable.")); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [status, repositoryId, dateFrom, dateTo, page, retryKey]);

  const changeFilter = (setter: (value: string) => void, value: string) => { setter(value); setPage(1); };
  return <div className="application-page">
    <header className="application-heading"><div><h1><BarChart3 size={22} /> Reports</h1><p>Persisted workflow execution history and measured task outcomes.</p></div></header>
    <section className="application-filters" aria-label="Report filters">
      <label>Status<select value={status} onChange={(e) => changeFilter(setStatus, e.target.value)}><option value="">All statuses</option><option value="running">Running</option><option value="ready_for_execution">Ready</option><option value="completed">Completed</option><option value="failed">Failed</option><option value="cancelled">Cancelled</option></select></label>
      <label>Repository<select value={repositoryId} onChange={(e) => changeFilter(setRepositoryId, e.target.value)}><option value="">All repositories</option>{repositories.map((repository) => <option value={repository.id} key={repository.id}>{repository.full_name}</option>)}</select></label>
      <label>From<input type="date" value={dateFrom} onChange={(e) => changeFilter(setDateFrom, e.target.value)} /></label>
      <label>To<input type="date" value={dateTo} onChange={(e) => changeFilter(setDateTo, e.target.value)} /></label>
    </section>
    {data && <section className="reports-summary" aria-label="Workflow report summary">
      <div><span>Matching workflows</span><strong>{data.pagination.total_count}</strong></div>
      <div title="Completed runs divided by completed, failed, and cancelled runs"><span>Workflow success</span><strong>{data.success_rate_percent === null ? "Unavailable" : `${data.success_rate_percent}%`}</strong><small>{data.terminal_run_count} terminal runs</small></div>
      <details><summary>Status breakdown</summary><div>{Object.entries(data.status_counts).map(([key, count]) => <span key={key}>{key.replaceAll("_", " ")} <strong>{count}</strong></span>)}</div></details>
    </section>}
    {error && <div className="application-error" role="alert">{error}<button onClick={() => setRetryKey((value) => value + 1)}>Try again</button></div>}
    {loading ? <div className="application-state">Loading workflow reports…</div> : data?.runs.length === 0 ? <div className="application-state"><h2>No matching workflow history</h2><p>Completed and active workflows will appear here once plans are executed.</p></div> : <div className="application-table-wrap"><table><thead><tr><th>Issue</th><th>Status</th><th>Tasks</th><th>Code changes</th><th>Validation</th><th>Started</th><th>Links</th></tr></thead><tbody>{data?.runs.map((run) => <tr key={run.id}><td><strong>#{run.issue_number} {run.issue_title}</strong><small>{run.repository_full_name}</small></td><td><span className={`application-status application-status--${run.status}`}>{run.status.replaceAll("_", " ")}</span></td><td>{run.completed_tasks}/{run.task_count} completed{run.failed_tasks ? ` · ${run.failed_tasks} failed` : ""}</td><td>{run.code_changes}</td><td>{run.validation_status ? <><span className={`application-status application-status--${run.validation_status}`}>{run.validation_status}</span><small>Tests: {run.test_status?.replaceAll("_", " ") ?? "unavailable"}{run.review_findings === null ? "" : ` · ${run.review_findings} finding(s)`}</small></> : <span>Not run</span>}</td><td>{new Date(run.created_at).toLocaleString()}</td><td><div className="application-links"><Link to={`/issues/${run.repository_id}/${run.issue_number}/workflow?runId=${run.id}`}>Workflow</Link><Link to={`/issues/${run.repository_id}/${run.issue_number}/analysis`}>Analysis</Link><Link to={`/issues/${run.repository_id}/${run.issue_number}/engineering-plan`}>Plan</Link></div></td></tr>)}</tbody></table></div>}
    {data && data.pagination.total_pages > 1 && <div className="application-pagination"><button disabled={!data.pagination.has_previous} onClick={() => setPage((value) => value - 1)}><ChevronLeft size={16} /> Previous</button><span>Page {page} of {data.pagination.total_pages}</span><button disabled={!data.pagination.has_next} onClick={() => setPage((value) => value + 1)}>Next <ChevronRight size={16} /></button></div>}
  </div>;
}

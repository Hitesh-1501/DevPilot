import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Ban, Bot, Check, CheckCircle2, CircleAlert, Clock3, GitBranch, ListChecks, Play, Search, Workflow } from "lucide-react";

import { Badge } from "../../issues/components/Badge";
import { ErrorState, LoadingState } from "../../issues/components/AsyncState";
import { ThemedSelect } from "../../../components/ThemedSelect";
import type { WorkflowRun } from "../api/workflowApi";
import { useMyWorkflows } from "../hooks/useWorkflows";
import { RUN_LABEL, RUN_TONE } from "../utils/runStatus";
import workflowEmptyIllustration from "../../../assets/workflow-empty.svg";
import "../../issues/styles/issues-shared.css";
import "../../issues/styles/ai-analysis.css";
import "../styles/workflow.css";
import "../styles/workflow-workspace.css";

type RunFilter = "all" | "active" | "completed" | "attention" | "cancelled";

const stageName = (run: WorkflowRun) => run.stages.find((stage) => stage.key === run.current_stage)?.label
  ?? (run.status === "completed" ? "Publication complete" : "Workflow overview");

const filterMatches = (run: WorkflowRun, filter: RunFilter) => {
  if (filter === "active") return ["pending", "ready_for_execution", "running", "coding_complete", "awaiting_publication"].includes(run.status);
  if (filter === "completed") return run.status === "completed";
  if (filter === "attention") return ["failed", "validation_failed"].includes(run.status) || run.tasks.some((task) => task.status === "failed");
  if (filter === "cancelled") return run.status === "cancelled";
  return true;
};

export default function WorkflowsListPage() {
  const query = useMyWorkflows();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<RunFilter>("all");
  const [sort, setSort] = useState<"newest" | "oldest">("newest");

  const visibleRuns = useMemo(() => {
    const term = search.trim().toLocaleLowerCase();
    return [...(query.data ?? [])]
      .filter((run) => filterMatches(run, filter))
      .filter((run) => !term || `${run.issue_number} ${run.issue_title} ${run.repository_full_name} ${stageName(run)}`.toLocaleLowerCase().includes(term))
      .sort((a, b) => (sort === "newest" ? -1 : 1) * (new Date(a.updated_at).getTime() - new Date(b.updated_at).getTime()));
  }, [filter, query.data, search, sort]);

  if (query.isError) return <ErrorState message="Couldn't load your AI workflows." onRetry={() => void query.refetch()} />;
  if (query.isPending) return <LoadingState label="Loading AI workflows…" />;

  const runs = query.data;
  const activeRuns = runs.filter((run) => ["pending", "ready_for_execution", "running", "coding_complete", "awaiting_publication"].includes(run.status)).length;
  const completedRuns = runs.filter((run) => run.status === "completed").length;
  const attentionRuns = runs.filter((run) => ["failed", "validation_failed"].includes(run.status) || run.tasks.some((task) => task.status === "failed")).length;
  const cancelledRuns = runs.filter((run) => run.status === "cancelled").length;
  return <div className="ai-analysis-page workflow-index">
    <header className="workflow-index__hero">
      <span className="workflow-index__hero-icon"><Workflow size={26} aria-hidden="true" /></span>
      <div><h1>AI Workflow</h1><p>Inspect every saved engineering run from approved plan through publication readiness.</p></div>
      <div className="workflow-index__context"><Bot size={20} /><span><strong>Human-controlled execution</strong><small>Agents only run from explicit actions inside a saved workflow.</small></span></div>
    </header>

    {runs.length > 0 && <section className="workflow-index__status-strip" aria-label="Saved workflow status summary">
        <div className="is-active"><span><Play size={21} /></span><div><small>Active runs</small><strong>{activeRuns}</strong><p><i />Ready or currently executing</p></div></div>
        <div className="is-complete"><span><CheckCircle2 size={21} /></span><div><small>Published workflows</small><strong>{completedRuns}</strong><p><i />Pull request created</p></div></div>
        <div className="is-attention"><span><CircleAlert size={21} /></span><div><small>Needs attention</small><strong>{attentionRuns}</strong><p><i />Failed run or task recorded</p></div></div>
        <div className="is-cancelled"><span><Ban size={21} /></span><div><small>Cancelled</small><strong>{cancelledRuns}</strong><p><i />Preserved as read-only history</p></div></div>
      </section>}
      <section className="workflow-index__toolbar" aria-label="Workflow filters">
        <label className="workflow-index__search"><Search size={17} /><span className="sr-only">Search workflows</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search issues, repositories, or stages…" /></label>
        <div className="workflow-index__filters" role="group" aria-label="Status filter">{(["all", "active", "completed", "attention", "cancelled"] as RunFilter[]).map((value) => <button type="button" key={value} className={filter === value ? "is-active" : ""} onClick={() => setFilter(value)}>{value === "all" ? "All runs" : value === "attention" ? "Needs attention" : value}</button>)}</div>
        <div className="workflow-index__sort"><span>Sort</span><ThemedSelect ariaLabel="Sort workflows" value={sort} options={[{ value: "newest", label: "Last updated" }, { value: "oldest", label: "Oldest updated" }]} onChange={(next) => setSort(next as typeof sort)} /></div>
      </section>
    {runs.length === 0 ? <>
      <section className="workflow-index-empty" aria-labelledby="workflow-empty-title">
        <img src={workflowEmptyIllustration} alt="" />
        <h2 id="workflow-empty-title">No workflows yet</h2>
        <p>Start with an issue analysis, approve its engineering plan, and your saved run will appear here.</p>
        <div><Link to="/issues" className="workflow-index-empty__primary"><Bot size={16} />Analyze issue</Link><Link to="/repositories" className="workflow-index-empty__secondary"><GitBranch size={16} />View repositories</Link></div>
      </section>
      <section className="workflow-index-empty__support" aria-label="Workflow information">
        <article><Clock3 size={19} /><div><h3>Workflow History</h3><p>Every approved run remains available as persisted history.</p></div></article>
        <article><Play size={19} /><div><h3>Recent Runs</h3><p>Active and completed runs will be listed with their latest stage.</p></div></article>
        <article><CheckCircle2 size={19} /><div><h3>Success Metrics</h3><p>Metrics appear only after real workflow results are recorded.</p></div></article>
      </section>
    </> : <section className="workflow-run-table" aria-label="Saved workflow runs">
        <div className="workflow-run-table__head"><span>Issue / run</span><span>Repository</span><span>Tasks</span><span>Current stage</span><span>Last updated</span><span>Status</span><span aria-hidden="true" /></div>
        {visibleRuns.length ? <ul>{visibleRuns.map((run) => {
          const prepared = run.tasks.filter((task) => task.status === "completed").length;
          const percent = run.tasks.length ? Math.round(prepared / run.tasks.length * 100) : 0;
          const failed = ["failed", "validation_failed"].includes(run.status) || run.tasks.some((task) => task.status === "failed");
          return <li key={run.id}><Link to={`/issues/${run.repository_id}/${run.issue_number}/workflow?runId=${run.id}`}>
            <span className="workflow-run-table__issue"><i><ListChecks size={17} /></i><span><strong>#{run.issue_number} {run.issue_title}</strong><small>Run {run.id.slice(0, 8)}</small></span></span>
            <span className="workflow-run-table__repo"><GitBranch size={15} /><span>{run.repository_full_name}</span></span>
            <span className="workflow-run-table__progress"><strong>{prepared}/{run.tasks.length} tasks</strong><i aria-label={`${percent}% of tasks prepared`}><b style={{width: `${percent}%`}} /></i></span>
            <span className="workflow-run-table__stage">{failed ? <CircleAlert size={17} /> : run.status === "completed" ? <Check size={17} /> : <Clock3 size={17} />}<span><strong>{stageName(run)}</strong><small>{RUN_LABEL[run.status]}</small></span></span>
            <time dateTime={run.updated_at}><strong>{new Date(run.updated_at).toLocaleDateString()}</strong><small>{new Date(run.updated_at).toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"})}</small></time>
            <Badge tone={failed ? "red" : RUN_TONE[run.status]}>{failed ? "Needs attention" : RUN_LABEL[run.status]}</Badge><ArrowRight size={17} />
          </Link></li>;
        })}</ul> : <div className="workflow-run-table__empty"><Search size={24} /><strong>No matching workflows</strong><span>Change the search or status filter to see other saved runs.</span><button type="button" onClick={() => {setSearch(""); setFilter("all");}}>Clear filters</button></div>}
      </section>}
  </div>;
}

import axios from "axios";
import { useMemo, type CSSProperties } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  AlertCircle, ArrowLeft, BarChart3, CheckCircle2, CircleDot, Clock3, Code2,
  ExternalLink, FileCode2, FileText, GitBranch, RefreshCw, ShieldCheck,
  TestTube2, TriangleAlert,
} from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import type { PublicationLifecycle, WorkflowRun, WorkflowTask } from "../../workflow/api/workflowApi";
import { usePublicationLifecycle, useWorkflowById } from "../../workflow/hooks/useWorkflows";
import { PremiumMetricCard } from "../components/PremiumMetricCard";
import { generateWorkflowReportArtifact, getWorkflowReportArtifact } from "../api/applicationApi";
import { formatDuration, formatStage, formatStatus, reportStatusTone } from "../utils/reportPresentation";
import {
  groupedTimelineEvents, isReportRunId, proposalCount, proposalFiles,
  reportWorkflowUrl, runDurationSeconds, safeReportsReturnTarget,
  taskDurationSeconds, taskTypeCounts, testingTotals, validationLabel,
} from "../utils/reportDetailPresentation";
import "../styles/application.css";

const CHART_COLORS = ["#8b5cf6", "#22d3ee", "#34d399", "#f59e0b", "#fb7185", "#64748b"];

function ReportDetailSkeleton() {
  return <div className="report-detail-skeleton" aria-label="Loading report details" aria-busy="true">
    <span className="report-detail-skeleton__hero" />
    <div>{[0, 1, 2, 3].map((item) => <span key={item} />)}</div>
    <section><span /><span /></section>
    <span className="report-detail-skeleton__table" />
  </div>;
}

function stageDuration(start: string | null, end: string | null) {
  if (!start || !end) return null;
  const seconds = (Date.parse(end) - Date.parse(start)) / 1000;
  return Number.isFinite(seconds) && seconds > 0 ? seconds : null;
}

function StatusIcon({ status }: { status: string }) {
  if (status === "completed") return <CheckCircle2 />;
  if (status === "failed") return <AlertCircle />;
  return <CircleDot />;
}

function Progression({ run }: { run: WorkflowRun }) {
  if (!run.stages.length) return <div className="report-detail-empty"><GitBranch /><strong>No stage records</strong><span>This run has no persisted stage state yet.</span></div>;
  return <div className="report-progression-scroll"><ol className="report-progression" aria-label="Persisted workflow stage progression">
    {run.stages.map((stage, index) => {
      const hasTimestamp = Boolean(stage.started_at || stage.finished_at);
      const duration = stageDuration(stage.started_at, stage.finished_at);
      return <li key={stage.key} data-status={stage.status} data-evidence={hasTimestamp ? "recorded" : "state-only"} style={{ "--progression-order": index } as CSSProperties}>
        <span className="report-progression__node"><StatusIcon status={stage.status} /></span>
        <div className="report-progression__copy">
          <strong>{stage.label}</strong>
          <span>{stage.status === "skipped" ? "Not run" : formatStatus(stage.status)}</span>
          <time>{stage.started_at ? new Date(stage.started_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "No recorded timestamp"}</time>
          <small>{duration === null ? "Duration unavailable" : formatDuration(duration)}</small>
        </div>
      </li>;
    })}
  </ol></div>;
}

function TaskDistribution({ run }: { run: WorkflowRun }) {
  const entries = taskTypeCounts(run);
  const total = run.tasks.length;
  if (!total) return <div className="report-detail-empty"><BarChart3 /><strong>No task distribution</strong><span>No tasks were persisted for this run.</span></div>;
  let cursor = 0;
  const stops = entries.map((entry, index) => {
    const start = cursor;
    cursor += entry.count / total * 100;
    return `${CHART_COLORS[index % CHART_COLORS.length]} ${start}% ${cursor}%`;
  }).join(", ");
  return <div className="report-detail-distribution">
    <div className="report-detail-donut" style={{ background: `conic-gradient(${stops})` }}><span><strong>{total}</strong>saved tasks</span></div>
    <ul>{entries.map((entry, index) => <li key={entry.label}><i style={{ background: CHART_COLORS[index % CHART_COLORS.length] }} /><span>{formatStatus(entry.label)}</span><strong>{entry.count}</strong><small>{Math.round(entry.count / total * 100)}%</small></li>)}</ul>
  </div>;
}

function WorkflowTimeline({ run }: { run: WorkflowRun }) {
  const groups = groupedTimelineEvents(run.events);
  if (!groups.length) return <div className="report-detail-empty"><Clock3 /><strong>No activity history</strong><span>No workflow events were saved for this run.</span></div>;
  return <ol className="report-activity-list">
    {groups.map((group) => {
      const first = group.events[0];
      const last = group.events.at(-1) ?? first;
      return <li key={`${group.key}-${first.sequence}`} data-status={reportStatusTone(last.status)}>
        <time>{new Date(first.created_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}</time>
        <span className="report-activity-list__node"><StatusIcon status={last.status} /></span>
        <div><strong>{last.agent || formatStage(last.stage)}</strong><p>{last.message}</p><small>{formatStatus(last.status)} · {formatStage(last.stage)}</small></div>
        {group.events.length > 1 ? <details><summary>{group.events.length} repeated attempts</summary><ul>{group.events.map((event) => <li key={event.sequence}><time>{new Date(event.created_at).toLocaleString()}</time><span>{event.message}</span></li>)}</ul></details> : <span />}
      </li>;
    })}
  </ol>;
}

function taskEvidence(task: WorkflowTask) {
  if (task.code_change?.files.length) return `${task.code_change.files.length} proposed ${task.code_change.files.length === 1 ? "file" : "files"}`;
  if (task.findings_artifact) return `${task.findings_artifact.findings.length} saved findings`;
  if (task.diagnostic) return task.diagnostic.code;
  return "No saved result";
}

function fileParts(path: string) {
  const slash = path.lastIndexOf("/");
  return slash < 0 ? { name: path, directory: "Repository root" } : { name: path.slice(slash + 1), directory: path.slice(0, slash) };
}

export function ReportDetailsContent({ run, publication }: { run: WorkflowRun; publication?: PublicationLifecycle }) {
  const files = proposalFiles(run);
  const completedTasks = run.tasks.filter((task) => task.status === "completed").length;
  const totals = testingTotals(run);
  const testing = run.post_change?.testing;
  const review = run.post_change?.review;
  const impact = run.post_change?.impact;
  const reviewFailed = run.post_change?.status === "failed" && run.post_change.failed_stage === "review";
  const proposalEvidence = run.tasks.filter((task) => task.code_change);
  const proposalDigests = proposalEvidence.filter((task) => task.verification?.proposal_sha256).length;
  const proposalWarnings = proposalEvidence.flatMap((task) => task.verification?.validation_warnings ?? []);
  const warnings = [...(impact?.warnings ?? []), ...(testing?.limitations ?? [])];
  const recommendations = impact?.regression_recommendations ?? testing?.recommended_tests ?? [];

  return <>
    <section className="report-detail-hero">
      <span className="report-detail-hero__icon"><FileText /></span>
      <div className="report-detail-hero__identity"><span>Saved workflow report</span><h2>#{run.issue_number} {run.issue_title}</h2><p><GitBranch />{run.repository_full_name}</p></div>
      <div className={`report-detail-hero__status is-${reportStatusTone(run.status)}`}><StatusIcon status={run.status} /><span><small>Workflow status</small><strong>{formatStatus(run.status)}</strong><em>{formatStage(run.current_stage)}</em></span></div>
      <dl><div><dt><Clock3 />Started</dt><dd>{new Date(run.created_at).toLocaleString()}</dd></div><div><dt><Clock3 />Actual duration</dt><dd>{formatDuration(runDurationSeconds(run))}</dd></div></dl>
    </section>

    <section className="report-detail-metrics" aria-label="Workflow report summary">
      <PremiumMetricCard icon={CheckCircle2} label="Tasks completed" value={`${completedTasks} / ${run.tasks.length}`} helper="Persisted task outcomes" tone="green" />
      <PremiumMetricCard icon={Code2} label="Saved code proposals" value={proposalCount(run)} helper={`${files.length} saved file ${files.length === 1 ? "version" : "versions"}`} tone="violet" />
      <PremiumMetricCard icon={ShieldCheck} label="Validation state" value={validationLabel(run)} helper="Proposal and downstream evidence" tone="blue" />
      <PremiumMetricCard icon={TriangleAlert} label="Impact risk" value={impact?.risk_level ? formatStatus(impact.risk_level) : "Unavailable"} helper={impact ? "Saved Impact Analysis" : "No saved Impact evidence"} tone="amber" />
    </section>

    <section className="report-detail-visual-grid">
      <article className="report-detail-panel report-detail-panel--progress"><header><div><h2><BarChart3 />Workflow progression</h2><p>Persisted stage state and available timing evidence</p></div><span>State only where timestamps are absent</span></header><Progression run={run} /></article>
      <article className="report-detail-panel report-detail-panel--distribution"><header><div><h2><CircleDot />Task distribution</h2><p>Saved tasks grouped by persisted category</p></div></header><TaskDistribution run={run} /></article>
      <article className="report-detail-panel report-detail-panel--timeline"><header><div><h2><Clock3 />Workflow activity</h2><p>Chronological persisted history; repeated retries remain inspectable</p></div><span>{run.events.length} events</span></header><WorkflowTimeline run={run} /></article>
    </section>

    <section className="report-detail-panel report-detail-tasks"><header><div><h2><FileText />Tasks &amp; agents</h2><p>Exact persisted tasks in approved execution order</p></div><Link to={reportWorkflowUrl(run, "tasks")}>Open task breakdown <ExternalLink /></Link></header>
      {run.tasks.length ? <div className="report-detail-table-wrap"><table><thead><tr><th>Task</th><th>Agent / category</th><th>Status</th><th>Duration</th><th>Evidence</th><th>Action</th></tr></thead><tbody>{[...run.tasks].sort((a, b) => a.order - b.order).map((task) => <tr key={task.id}><td data-label="Task"><strong>{task.id} · {task.title}</strong><small>{task.description}</small></td><td data-label="Agent / category"><strong>{formatStatus(task.agent)}</strong><small>{formatStatus(task.type)}</small></td><td data-label="Status"><span className={`application-status application-status--${reportStatusTone(task.status)}`}>{formatStatus(task.status)}</span></td><td data-label="Duration">{formatDuration(taskDurationSeconds(task, run.events))}</td><td data-label="Evidence">{taskEvidence(task)}</td><td data-label="Action"><Link to={reportWorkflowUrl(run, task.code_change ? "changes" : "coding", task.id)}>{task.code_change ? "View evidence" : "Inspect task"}<ExternalLink /></Link></td></tr>)}</tbody></table></div> : <div className="report-detail-empty"><FileText /><strong>No saved tasks</strong><span>This workflow does not contain task records.</span></div>}
    </section>

    <section className="report-evidence-grid">
      <article className="report-detail-panel report-test-evidence"><header><div><h2><TestTube2 />Actual test execution</h2><p>Commands and counts recorded by the Testing Agent</p></div>{testing && <Link to={reportWorkflowUrl(run, "testing")}>Open Testing Agent <ExternalLink /></Link>}</header>
        <div className="report-evidence-status"><span className={`application-status application-status--${reportStatusTone(testing?.status ?? null)}`}>{testing ? formatStatus(testing.status) : "Not started"}</span><p>{testing?.summary ?? "No Testing Agent result was saved."}</p></div>
        {totals ? <dl><div><dt>Passed</dt><dd>{totals.passed}</dd></div><div><dt>Failed</dt><dd>{totals.failed}</dd></div><div><dt>Skipped</dt><dd>{totals.skipped}</dd></div></dl> : <div className="report-evidence-unavailable"><strong>No executed-test totals</strong><span>{testing?.status === "not_run" ? "No disposable runner execution was recorded." : "Saved commands do not include reliable pass, fail, or skip counts."}</span></div>}
        {testing?.commands.length ? <ul className="report-command-list">{testing.commands.map((command, index) => <li key={`${command.command}-${index}`}><code>{command.command}</code><span className={`application-status application-status--${reportStatusTone(command.status)}`}>{formatStatus(command.status)}</span><small>{formatDuration(command.duration_ms / 1000)}</small></li>)}</ul> : null}
      </article>

      <article className="report-detail-panel report-validation-evidence"><header><div><h2><ShieldCheck />Proposal validation</h2><p>Recorded validation evidence for saved code proposals</p></div>{proposalEvidence.length > 0 && <Link to={reportWorkflowUrl(run, "changes")}>Open code changes <ExternalLink /></Link>}</header>
        <div className="report-validation-summary"><strong>{proposalEvidence.length} saved {proposalEvidence.length === 1 ? "proposal" : "proposals"}</strong><span>{proposalDigests} with persisted proposal digest</span></div>
        <ul>{proposalEvidence.map((task) => <li key={task.id}><span><strong>{task.id} · {task.title}</strong><small>{task.verification?.validated_files?.length ?? task.code_change?.files.length ?? 0} validated file records</small></span><span className={task.verification?.proposal_sha256 ? "is-verified" : "is-unavailable"}>{task.verification?.proposal_sha256 ? "Evidence saved" : "Digest unavailable"}</span></li>)}</ul>
        {proposalWarnings.length > 0 && <div className="report-inline-warning"><TriangleAlert />{proposalWarnings.join(" · ")}</div>}
      </article>

      <article className="report-detail-panel report-review-evidence"><header><div><h2><CircleDot />Review Agent outcome</h2><p>Review state is separate from test execution</p></div>{(review || reviewFailed) && <Link to={reportWorkflowUrl(run, "review")}>Open Review Agent <ExternalLink /></Link>}</header>
        {review ? <div className="report-review-result is-complete"><CheckCircle2 /><div><strong>Review completed · {review.findings.length} {review.findings.length === 1 ? "finding" : "findings"}</strong><p>{review.summary}</p><small>Maintainability {review.maintainability_score}/100 · {review.analysis_mode === "mock" ? "Deterministic mock result" : "AI review"}</small></div></div>
          : reviewFailed ? <div className="report-review-result is-failed"><AlertCircle /><div><strong>Review Agent failed</strong><p>{run.post_change?.error ?? "The saved Review attempt did not complete."}</p><small>Testing state above is unchanged by this Review failure.</small></div></div>
          : <div className="report-evidence-unavailable"><strong>Review not available</strong><span>No completed Review Agent result was saved for this run.</span></div>}
      </article>
    </section>

    <section className="report-detail-bottom-grid">
      <article className="report-detail-panel report-detail-files"><header><div><h2><FileCode2 />Changed files &amp; proposals</h2><p>Saved proposal versions; these are not confirmed GitHub commits</p></div><span>{files.length} files</span></header>
        {files.length ? <ul>{files.map((file, index) => { const parts = fileParts(file.path); return <li key={`${file.taskId}-${file.path}-${index}`}><span className="report-detail-file-icon"><FileCode2 /></span><div><strong>{parts.name}</strong><code>{parts.directory}</code><small>{file.taskId} · {file.taskTitle}</small></div><span className={`report-detail-action is-${file.action}`}>{formatStatus(file.action)}</span><span className={file.verified ? "is-verified" : "is-unverified"}>{file.verified ? "Repository evidence" : "Unverified scope"}</span><Link to={reportWorkflowUrl(run, "diff", file.taskId, file.path)}>View diff <ExternalLink /></Link></li>; })}</ul> : <div className="report-detail-empty"><FileCode2 /><strong>No saved proposals</strong><span>No proposed file changes exist for this run.</span></div>}
      </article>

      <article className="report-detail-panel report-detail-notes"><header><div><h2><TriangleAlert />Findings &amp; notes</h2><p>Persisted downstream evidence, separated by source</p></div></header>
        {!impact && !review && !warnings.length && !recommendations.length && !publication ? <div className="report-detail-empty"><CircleDot /><strong>No downstream findings</strong><span>Impact, Review, and publication evidence is not available yet.</span></div> : <div className="report-detail-notes__body">
          <section className="is-impact"><span><TriangleAlert /></span><div><strong>Impact risk</strong><p>{impact?.risk_rationale ?? "Impact risk evidence is unavailable."}</p>{impact?.risk_level && <small>{formatStatus(impact.risk_level)} risk</small>}</div></section>
          {warnings.length > 0 && <section className="is-warning"><span><AlertCircle /></span><div><strong>Warnings</strong><ul>{warnings.map((warning, index) => <li key={`warning-${index}`}>{warning}</li>)}</ul></div></section>}
          {recommendations.length > 0 && <section className="is-recommendation"><span><TestTube2 /></span><div><strong>Recommended verification</strong><ul>{recommendations.map((recommendation, index) => <li key={`recommendation-${index}`}>{recommendation}</li>)}</ul></div></section>}
          {review?.findings.length ? <section className="is-review"><span><ShieldCheck /></span><div><strong>Review findings</strong><ul>{review.findings.map((finding, index) => <li key={`${finding.path}-${index}`}><b>{formatStatus(finding.severity)} · {finding.title}</b><p>{finding.description}</p><small>{finding.path} · {finding.recommendation}</small></li>)}</ul></div></section> : reviewFailed ? <section className="is-failure"><span><AlertCircle /></span><div><strong>Review findings unavailable</strong><p>{run.post_change?.error ?? "The Review Agent did not finish."}</p></div></section> : null}
          {run.post_change?.documentation && <section className="is-documentation"><span><FileText /></span><div><strong>Documentation preview available</strong><p>{run.post_change.documentation.pr_title}</p><Link to={reportWorkflowUrl(run, "documentation")}>Open saved documentation</Link></div></section>}
          {publication?.publication?.status === "pr_created" && publication.publication.pr_url ? <section className="is-publication"><span><ExternalLink /></span><div><strong>Pull request confirmed</strong><p>PR #{publication.publication.pr_number ?? "—"} is recorded for this exact proposal.</p><a href={publication.publication.pr_url} target="_blank" rel="noreferrer">Open pull request</a></div></section>
            : publication?.ready ? <section className="is-publication"><span><ShieldCheck /></span><div><strong>Publication prerequisites ready</strong><p>Separate human approval and an explicit publish action are still required.</p><Link to={reportWorkflowUrl(run, "publication")}>Inspect publication state</Link></div></section>
            : publication?.blockers.length ? <section className="is-warning"><span><TriangleAlert /></span><div><strong>Publication blocked</strong><p>{publication.blockers.join(" · ")}</p></div></section> : null}
        </div>}
      </article>
    </section>
  </>;
}

function EvidenceArtifact({ runId }: { runId: string }) {
  const queryClient = useQueryClient();
  const artifact = useQuery({
    queryKey: ["workflow-report-artifact", runId],
    queryFn: () => getWorkflowReportArtifact(runId),
    retry: false,
  });
  const generate = useMutation({
    mutationFn: () => generateWorkflowReportArtifact(runId),
    onSuccess: (value) => queryClient.setQueryData(["workflow-report-artifact", runId], value),
  });
  const missing = axios.isAxiosError(artifact.error) && artifact.error.response?.status === 404;
  const stale = axios.isAxiosError(artifact.error) && artifact.error.response?.status === 409;
  const current = artifact.data;
  return <section className="report-artifact-banner" aria-live="polite">
    <span><ShieldCheck /></span>
    <div>
      <strong>{current ? `Evidence report v${current.version}` : "Versioned evidence report"}</strong>
      <p>{current
        ? `Bound to source ${current.source_revision?.slice(0, 12) ?? "unavailable"} and ${current.artifact.provenance?.length ?? 0} persisted provenance records.`
        : missing ? "No evidence artifact has been generated for this saved run yet."
        : stale ? "Saved workflow evidence changed. Generate a new report version before using it."
        : artifact.isError ? getApiErrorMessage(artifact.error, "Saved report provenance is unavailable.")
        : "Checking saved report provenance…"}</p>
      {current?.artifact.pending_steps?.length ? <small>{current.artifact.pending_steps.join(" · ")}</small> : null}
      {generate.isError ? <small className="is-error">{getApiErrorMessage(generate.error, "The evidence report could not be generated.")}</small> : null}
    </div>
    <button type="button" onClick={() => generate.mutate()} disabled={generate.isPending || artifact.isPending}>
      <RefreshCw className={generate.isPending ? "is-spinning" : ""} />
      {generate.isPending ? "Generating…" : current ? "Refresh evidence" : "Generate evidence report"}
    </button>
  </section>;
}

export default function ReportDetailsPage() {
  const { runId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const validRunId = isReportRunId(runId);
  const workflow = useWorkflowById(validRunId ? runId : null);
  const publication = usePublicationLifecycle(workflow.data?.id ?? null, workflow.data?.post_change?.status === "completed");
  const from = useMemo(() => safeReportsReturnTarget(searchParams.get("from")), [searchParams]);
  const status = axios.isAxiosError(workflow.error) ? workflow.error.response?.status : null;
  const refresh = () => { void workflow.refetch(); if (publication.isEnabled) void publication.refetch(); };

  return <main className="application-page report-detail-page">
    <nav className="report-detail-breadcrumb" aria-label="Breadcrumb"><Link to={from}>Reports</Link><span>/</span><span>{workflow.data ? `#${workflow.data.issue_number} ${workflow.data.issue_title}` : "Report details"}</span></nav>
    <header className="report-detail-heading"><div><span><BarChart3 /></span><div><h1>Report Details</h1><p>Execution summary, validation evidence, and saved workflow outcomes.</p></div></div><div><Link to={from}><ArrowLeft />Back to Reports</Link><button type="button" onClick={refresh} disabled={workflow.isFetching || !validRunId}><RefreshCw className={workflow.isFetching ? "is-spinning" : ""} />Refresh</button></div></header>
    {!validRunId ? <section className="report-detail-state"><AlertCircle /><h2>Invalid report link</h2><p>The report URL does not contain a valid workflow run ID.</p><Link to={from}>Return to Reports</Link></section>
      : workflow.isPending ? <ReportDetailSkeleton />
      : workflow.isError ? <section className="report-detail-state is-error"><AlertCircle /><h2>{status === 404 ? "Report not found" : status === 403 ? "Report access denied" : "Report unavailable"}</h2><p>{status === 404 ? "This workflow report does not exist or is not available to your account." : getApiErrorMessage(workflow.error, "The saved workflow report could not be loaded.")}</p><div><button onClick={() => void workflow.refetch()}>Try again</button><Link to={from}>Back to Reports</Link></div></section>
      : workflow.data && <><EvidenceArtifact runId={workflow.data.id} /><ReportDetailsContent run={workflow.data} publication={publication.data} /></>}
  </main>;
}

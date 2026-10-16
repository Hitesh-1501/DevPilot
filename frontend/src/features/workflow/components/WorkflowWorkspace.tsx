import {
  AlertTriangle,
  ArrowRight,
  Bot,
  Braces,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Circle,
  Clock3,
  Code2,
  FileCode2,
  Files,
  GitBranch,
  History,
  ListChecks,
  Loader2,
  Play,
  RotateCcw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { useId, useState, type ReactNode } from "react";

import { Badge, PriorityBadge, TaskTypeBadge, type BadgeTone } from "../../issues/components/Badge";
import type {
  FileChange,
  WorkflowEvent,
  WorkflowRun,
  WorkflowStage,
  WorkflowTask,
} from "../api/workflowApi";
import { RepositoryUnderstandingCard } from "./RepositoryUnderstandingCard";
import { activeStageView, codingProgress, currentWorkspaceView, eventIndicator, isTaskEligible, nextWorkflowTask, proposalProgress, type WorkflowWorkspaceView } from "../utils/workflowWorkspaceState";
import { diffCounts, parseUnifiedDiff } from "../utils/unifiedDiff";

const STATUS_TONE: Record<WorkflowTask["status"], BadgeTone> = {
  pending: "gray",
  ready: "cyan",
  in_progress: "blue",
  completed: "green",
  failed: "red",
};

const STATUS_LABEL: Record<WorkflowTask["status"], string> = {
  pending: "Waiting",
  ready: "Ready",
  in_progress: "In progress",
  completed: "Completed",
  failed: "Failed",
};

const stageLabel = (run: WorkflowRun, key: string | null) =>
  run.stages.find((stage) => stage.key === key)?.label ?? "Workflow overview";

const eventTime = (value: string) =>
  new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });

const readableFailure = (message: string) =>
  message.replace(/Gemini API error \([^)]*\): (\d{3}) ([A-Z_]+)\.[\s\S]*/i, (_match, code: string, status: string) =>
    `AI provider request failed (HTTP ${code} ${status}). The request could not complete.`);

function StageMark({ status, active = true }: { status: WorkflowStage["status"]; active?: boolean }) {
  if (status === "completed") return <Check size={14} aria-hidden="true" />;
  if (status === "running") return active ? <Loader2 size={14} className="workflow-spin" aria-hidden="true" /> : <Clock3 size={14} aria-hidden="true" />;
  if (status === "failed") return <XCircle size={14} aria-hidden="true" />;
  return <Circle size={10} aria-hidden="true" />;
}

export function WorkflowStageRail({
  run,
  view,
  onSelect,
}: {
  run: WorkflowRun;
  view: WorkflowWorkspaceView;
  onSelect: (view: WorkflowWorkspaceView) => void;
}) {
  const coding = codingProgress(run);
  const activeView = activeStageView(run);
  const proposals = proposalProgress(run);
  const stages: Array<{ view: WorkflowWorkspaceView; label: string; stage?: WorkflowStage }> = [
    { view: "overview", label: "Overview" },
    { view: "repository", label: "Repository Understanding", stage: run.stages.find((item) => item.key === "repository_analysis") },
    { view: "tasks", label: "Task Breakdown", stage: run.stages.find((item) => item.key === "task_breakdown") },
    { view: "coordinator", label: "Coordinator Execution", stage: run.stages.find((item) => item.key === "coordinator") },
    { view: "coding", label: "Coding Agent", stage: run.stages.find((item) => item.key === "coding") },
    { view: "changes", label: "Code Changes", stage: run.stages.find((item) => item.key === "coding") },
  ];

  return (
    <aside className="workflow-workspace__rail" aria-label="Workflow views">
      <div className="workflow-workspace__rail-title"><GitBranch size={17} /><span>Execution stages</span></div>
      <ol>
        {stages.map((item) => {
          const status = item.view === "coding" ? coding.status : item.view === "changes"
            ? proposals.status
            : item.stage?.status ?? "pending";
          const cancelled = run.status === "cancelled" && status !== "completed" && item.view !== "changes";
          const label = item.view === "overview" ? "Saved run" : cancelled ? "Cancelled" : item.view === "coding" ? coding.label : item.view === "changes" ? proposals.label : status.replaceAll("_", " ");
          return (
            <li key={item.view}>
              <button type="button" aria-current={view === item.view ? "page" : undefined} className={`${view === item.view ? "is-selected" : ""} ${activeView === item.view ? "is-current" : ""}`} onClick={() => onSelect(item.view)}>
                <span className={`workflow-stage-mark workflow-stage-mark--${cancelled ? "skipped" : status}`}>
                  {cancelled ? <XCircle size={14} /> : item.view === "overview" ? <Bot size={15} /> : <StageMark status={status} active={item.view === "coding" ? coding.active : item.view !== "changes"} />}
                </span>
                <span><strong>{item.label}</strong><small>{label}{activeView === item.view ? " · Current" : ""}</small></span>
              </button>
            </li>
          );
        })}
      </ol>
    </aside>
  );
}

export function WorkflowActivityPanel({ run }: { run: WorkflowRun }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const contentId = useId();
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  const currentTask = run.tasks.find((task) => task.id === run.current_task_id);
  const events = [...run.events].sort((a, b) => b.sequence - a.sequence);

  return (
    <aside className="workflow-activity" aria-label="Workflow activity">
      <div className="workflow-activity__heading"><History size={17} /><div><strong>Activity history</strong><span>Saved events for this run</span></div></div>
      <button type="button" className="workflow-activity__mobile-toggle" aria-expanded={mobileOpen} aria-controls={contentId} onClick={() => setMobileOpen((open) => !open)}><History size={17} /><span>Activity history <small>{events.length} saved events</small></span><ChevronDown size={17} aria-hidden="true" /></button>
      <div id={contentId} className={`workflow-activity__content${mobileOpen ? " is-open" : ""}`}>
      <div className="workflow-activity__summary">
        <div><span>{run.status === "cancelled" ? "Last recorded stage" : "Recorded stage"}</span><strong>{stageLabel(run, run.current_stage)}</strong></div>
        <div><span>Tasks prepared</span><strong>{completed} / {run.tasks.length}</strong></div>
        {currentTask && <div><span>{run.status === "cancelled" ? "Last selected task" : "Current task"}</span><strong>{currentTask.id}</strong></div>}
      </div>
      <ol className="workflow-activity__events">
        {events.length ? events.map((event) => <ActivityEvent key={event.sequence} event={event} />) : <li className="workflow-activity__empty">No events have been persisted for this run.</li>}
      </ol>
      </div>
    </aside>
  );
}

function ActivityEvent({ event }: { event: WorkflowEvent }) {
  const status = eventIndicator(event.status);
  return (
    <li className={`is-${status}`}>
      <span className="workflow-activity__dot">{status === "completed" ? <Check size={12} /> : status === "failed" || status === "cancelled" ? <XCircle size={13} /> : status === "running" ? <Clock3 size={12} /> : <Circle size={9} />}</span>
      <div><strong>{event.agent}</strong><p>{readableFailure(event.message)}</p><time dateTime={event.created_at} title={new Date(event.created_at).toLocaleString()}>{eventTime(event.created_at)} · {event.stage.replaceAll("_", " ")} · {event.status.replaceAll("_", " ")}</time></div>
    </li>
  );
}

export function WorkflowOverview({ run, onSelect, onOpen }: { run: WorkflowRun; onSelect: (view: WorkflowWorkspaceView) => void; onOpen: (task: WorkflowTask) => void }) {
  const nextTask = nextWorkflowTask(run);
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  const terminal = ["cancelled", "completed", "failed"].includes(run.status);
  return <div className="workflow-overview-v3">
    <section className="workflow-panel workflow-v3-hero">
      <div className="workflow-v3-hero__title"><span className="workflow-panel__icon"><Bot size={25} /></span><div><span className="workflow-kicker">Approved plan execution</span><h2>{run.status === "cancelled" ? "Workflow cancelled" : run.status === "failed" ? "Workflow needs attention" : run.status === "completed" ? "Task preparation complete" : "Execution overview"}</h2><p>{terminal ? "Saved tasks, repository context and activity remain available for inspection." : "Follow the saved task graph and choose the next execution action."}</p></div></div>
      <div className="workflow-v3-progress"><div><strong>{completed}<span> / {run.tasks.length}</span></strong><span>tasks prepared</span></div><div><strong>{run.tasks.length - completed}</strong><span>remaining</span></div>{run.status !== "cancelled" && <button type="button" className="workflow-button workflow-button--primary" onClick={() => onSelect(currentWorkspaceView(run))}>{terminal ? "Inspect run outcome" : "Open current stage"}<ArrowRight size={16} /></button>}</div>
    </section>
    <section className="workflow-panel workflow-v3-snapshot">
      <div className="workflow-panel__heading"><div><ListChecks size={20} /><span><strong>Approved task snapshot</strong><small>{run.tasks.length} saved tasks · exact workflow run</small></span></div><button type="button" onClick={() => onSelect("tasks")}>View all <ChevronRight size={15} /></button></div>
      {run.tasks.length ? <ol className="workflow-v3-task-list">{[...run.tasks].sort((a,b) => a.order - b.order).slice(0,4).map((task) => <li key={task.id}><button type="button" onClick={() => onOpen(task)}><span className={`workflow-v3-task-number ${task.status === "completed" ? "is-complete" : ""}`}>{task.status === "completed" ? <Check size={14} /> : task.order}</span><span><strong>{task.title}</strong><small>{task.id} · {task.dependencies.length ? `Depends on ${task.dependencies.join(", ")}` : "No prerequisites"}</small></span><Badge tone={STATUS_TONE[task.status]}>{task.findings_artifact?.status === "review_required" ? "Review required" : task.diagnostic?.blocked ? "Clarification required" : STATUS_LABEL[task.status]}</Badge><ChevronRight size={15} /></button></li>)}</ol> : <p>No runtime tasks have been saved yet.</p>}
    </section>
    <section className="workflow-panel workflow-v3-next"><div className="workflow-panel__heading"><div><Clock3 size={20} /><span><strong>{terminal ? "Saved run" : "Next eligible action"}</strong><small>{terminal ? "Execution is stopped" : "Dependencies and scope checked"}</small></span></div></div>{nextTask ? <><h3>{nextTask.title}</h3><p>{nextTask.description}</p><button type="button" className="workflow-button" onClick={() => onOpen(nextTask)}>{nextTask.findings_artifact ? "Review saved findings" : "Inspect task"}<ArrowRight size={15} /></button></> : <><h3>{terminal ? "Inspect the saved task graph" : "No executable task is ready"}</h3><p>{terminal ? "Viewing this run does not restart agents or publish changes." : "Review pending preparation, required clarification or failed dependencies."}</p><button type="button" className="workflow-button" onClick={() => onSelect("tasks")}>View tasks<ChevronRight size={15} /></button></>}</section>
    <section className="workflow-panel workflow-v3-rules"><div className="workflow-panel__heading"><div><ShieldCheck size={20} /><span><strong>Execution rules</strong><small>You control every handoff</small></span></div></div><ul><li><CheckCircle2 size={16} /><span><strong>Approved scope only</strong>Tasks follow the saved plan and dependency order.</span></li><li><Files size={16} /><span><strong>Verify before coding</strong>Repository evidence and authorized file scope are checked independently.</span></li><li><ShieldCheck size={16} /><span><strong>Separate publication approval</strong>Prepared patches remain proposals until reviewed and approved.</span></li></ul></section>
  </div>;
}

export function RepositoryView({ run }: { run: WorkflowRun }) {
  if (!run.repository_understanding) return <EmptyPanel icon={<Files />} title="Repository context unavailable" text="This saved run does not contain a repository-understanding snapshot." />;
  return <RepositoryUnderstandingCard understanding={run.repository_understanding} />;
}

export function CoordinatorView({ run, onOpen, onSelect }: { run: WorkflowRun; onOpen: (task: WorkflowTask) => void; onSelect: (view: WorkflowWorkspaceView) => void }) {
  const ready = run.tasks.filter((task) => task.status === "ready").length;
  const blocked = run.tasks.filter((task) => task.status === "pending").length;
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  return <div className="workflow-coordinator-v3">
    <section className="workflow-panel workflow-v3-hero"><div className="workflow-v3-hero__title"><span className="workflow-panel__icon"><Braces size={25} /></span><div><span className="workflow-kicker">Workflow coordinator</span><h2>Coordinator Execution</h2><p>Saved execution order, task dependencies and agent ownership.</p></div></div><div className="workflow-v3-progress"><div><strong>{completed}<span> / {run.tasks.length}</span></strong><span>tasks prepared</span></div><button type="button" className="workflow-button" onClick={() => onSelect("repository")}>Repository context<ChevronRight size={15} /></button></div></section>
    <section className="workflow-panel workflow-coordinator-status"><div><span>{run.status === "cancelled" ? "Ready when cancelled" : "Ready tasks"}</span><strong>{ready}</strong></div><div><span>Waiting on dependencies</span><strong>{blocked}</strong></div><div><span>Prepared tasks</span><strong>{completed}</strong></div></section>
    <section className="workflow-panel workflow-v3-queue"><div className="workflow-panel__heading"><div><ListChecks size={20} /><span><strong>Execution queue</strong><small>Ordered by the saved task graph</small></span></div><Badge tone="purple">{run.tasks.length} tasks</Badge></div>{run.tasks.length ? <TaskRows tasks={[...run.tasks].sort((a,b) => a.order - b.order)} compact onOpen={onOpen} /> : <p>No runtime tasks have been saved for this run.</p>}</section>
    <div className="workflow-v3-footnote"><ShieldCheck size={16} /><span>Inspecting a task does not execute it. Prepared proposals still require implementation review and separate publication approval.</span></div>
  </div>;
}

function TaskRows({ tasks, compact = false, onOpen }: { tasks: WorkflowTask[]; compact?: boolean; onOpen?: (task: WorkflowTask) => void }) {
  return <ol className={`workflow-task-rows${compact ? " is-compact" : ""}`}>
    {tasks.map((task) => <li key={task.id} className={task.status === "ready" ? "is-ready" : ""}>
      <span className="workflow-task-rows__order">{task.order}</span>
      <div className="workflow-task-rows__body">
        <div><strong>{task.title}</strong><Badge tone={STATUS_TONE[task.status]}>{task.findings_artifact?.status === "review_required" ? "Review required" : task.diagnostic?.blocked ? "Clarification required" : STATUS_LABEL[task.status]}</Badge></div>
        {!compact && <p>{task.description}</p>}
        <small>{task.id} · {task.agent.replaceAll("_", " ")}{task.dependencies.length ? ` · Depends on ${task.dependencies.join(", ")}` : " · No prerequisites"}</small>
        {!compact && task.related_files.length > 0 && <div className="workflow-task-rows__files"><Files size={14} />{task.related_files.length} scoped {task.related_files.length === 1 ? "file" : "files"} · {task.related_files_verified ? "repository verified" : task.authorized_create_files.length ? "approved create scope" : "unverified"}</div>}
      </div>
      <div className="workflow-task-rows__meta"><TaskTypeBadge type={task.type} /><PriorityBadge priority={task.priority} /><span>{task.estimated_complexity}</span>{onOpen && <button type="button" onClick={() => onOpen(task)}>Inspect task <ChevronRight size={14} /></button>}</div>
    </li>)}
  </ol>;
}

export function TasksView({ run, onOpen }: { run: WorkflowRun; onOpen: (task: WorkflowTask) => void }) {
  return <section className="workflow-panel"><div className="workflow-panel__heading"><div><ListChecks size={18} /><span><strong>Task Breakdown</strong><small>Runtime tasks persisted for this exact workflow run</small></span></div></div>{run.status === "cancelled" && <p className="workflow-muted">This run was cancelled. Task labels below show the saved state at cancellation; they do not permit execution.</p>}{run.tasks.length ? <TaskRows tasks={run.tasks} onOpen={onOpen} /> : <p className="workflow-muted">No runtime tasks were saved for this run.</p>}</section>;
}

export function CodingView({
  run,
  task,
  isExecuting,
  requestError,
  onExecute,
}: {
  run: WorkflowRun;
  task: WorkflowTask | null;
  isExecuting: boolean;
  requestError: boolean;
  onExecute: (taskId: string, review?: boolean) => void;
}) {
  if (!task) return <EmptyPanel icon={<Code2 />} title="No coding task selected" text="This run does not contain a coding task." />;
  const inspection = task.agent === "repository_inspection";
  const eligible = isTaskEligible(run, task);
  const active = run.status !== "cancelled" && (isExecuting || (run.status === "running" && task.status === "in_progress"));
  return (
    <div className="workflow-view-grid">
      <section className="workflow-panel workflow-panel--hero"><div className="workflow-panel__icon"><Code2 size={22} /></div><div><span className="workflow-kicker">Coding Agent · {task.id}</span><h2>{task.title}</h2><p>{task.description}</p></div><Badge tone={STATUS_TONE[task.status]}>{active ? "In progress" : task.findings_artifact?.status === "review_required" ? "Review required" : task.diagnostic?.blocked ? "Clarification required" : STATUS_LABEL[task.status]}</Badge></section>
      {active && <div className="workflow-running-notice"><Loader2 className="workflow-spin" size={18} /><div><strong>Coding Agent request is running</strong><span>Waiting for a validated proposal. DevPilot does not report a percentage because the provider does not expose measurable progress.</span></div></div>}
      {requestError && <div className="workflow-running-notice workflow-running-notice--error"><AlertTriangle size={18} /><div><strong>This Coding Agent request did not complete</strong><span>Refresh to read the saved task outcome. If the request failed before execution, no proposal was saved.</span></div></div>}
      {task.findings_artifact && <section className="workflow-panel"><h3>Repository inspection findings</h3><p>{task.findings_artifact.limitations}</p><code>{task.findings_artifact.source_revision}</code><ul>{task.findings_artifact.findings.map((finding) => <li key={finding.path}><code>{finding.path}</code><p>{finding.observation}</p><small>Saved AI inference · content fetched at pinned revision</small></li>)}</ul>{task.findings_artifact.status === "review_required" && run.status === "ready_for_execution" && <button className="workflow-button" disabled={isExecuting} onClick={() => onExecute(task.id, true)}>Confirm findings reviewed</button>}</section>}
      {task.verification && <section className="workflow-panel"><h3>Proposal verification</h3><p>Proposal generated · patch validated · implementation acceptance requires human review · tests not run · human review pending.</p></section>}
      {task.diagnostic && <div className="workflow-running-notice workflow-running-notice--error"><AlertTriangle size={18} /><div><strong>{task.findings_artifact?.status === "review_required" ? "Findings await your review" : task.diagnostic.blocked ? "Clarification or repair required" : task.diagnostic.code}</strong><span>{task.diagnostic.message} ({task.diagnostic.phase})</span></div></div>}
      {run.status === "cancelled" && <div className="workflow-running-notice workflow-running-notice--cancelled"><XCircle size={18} /><div><strong>This workflow was cancelled</strong><span>The selected task is a saved snapshot. Start a new approved run to execute it.</span></div></div>}
      <section className="workflow-panel workflow-coding-scope"><div className="workflow-panel__heading"><div><Files size={18} /><span><strong>Authorized file scope</strong><small>{task.related_files_verified ? "Existing paths checked at the pinned revision" : "Create paths authorized by the approved plan"}</small></span></div></div>{task.related_files.length ? <ul>{task.related_files.map((path) => <li key={path}><FileCode2 size={14} /><code>{path}</code>{task.authorized_create_files.includes(path) ? <Badge tone="purple">Authorized create</Badge> : <Badge tone="green">Repository verified</Badge>}</li>)}</ul> : <p>No verified or authorized file scope is recorded.</p>}</section>
      <section className="workflow-panel workflow-coding-details"><h3>Expected outcome</h3><p>{task.expected_outcome}</p><dl><div><dt>Complexity</dt><dd>{task.estimated_complexity}</dd></div><div><dt>Dependencies</dt><dd>{task.dependencies.length ? task.dependencies.join(", ") : "None"}</dd></div><div><dt>Branch status</dt><dd>{task.branch ? `${task.branch.name} · ${task.branch.status.replaceAll("_", " ")}` : "No branch record"}</dd></div></dl></section>
      {run.status !== "cancelled" && task.status !== "completed" && (eligible || (!task.diagnostic?.blocked && task.diagnostic?.retryable !== false)) && !task.findings_artifact && <section className="workflow-panel workflow-coding-action"><h3>{task.status === "failed" ? "Retry this task" : "Generate a reviewable proposal"}</h3><p>The backend will revalidate the current plan, task dependencies, pinned revision, and file scope before calling the Coding Agent.</p><button type="button" className="workflow-button workflow-button--primary" disabled={!eligible || active} onClick={() => onExecute(task.id)}><Play size={15} />{active ? "Coding Agent running…" : task.status === "failed" ? "Retry Coding Agent" : inspection ? "Prepare inspection findings" : "Run Coding Agent"}</button>{!eligible && !active && <small className="workflow-inline-warning"><AlertTriangle size={13} />This task is not currently eligible. Check dependencies and verified file scope.</small>}</section>}
    </div>
  );
}

const lineCounts = (file: FileChange) => diffCounts(file.patch);

export function ChangesView({ run, onDiff }: { run: WorkflowRun; onDiff: (task: WorkflowTask, file: FileChange) => void }) {
  const changedTasks = run.tasks.filter((task) => task.code_change);
  const files = changedTasks.flatMap((task) => (task.code_change?.files ?? []).map((file) => ({ task, file })));
  if (!files.length) return <EmptyPanel icon={<Code2 />} title="No code proposal yet" text="Code changes appear here only after a Coding Agent task returns a validated proposal." />;
  const added = files.reduce((sum, item) => sum + lineCounts(item.file).added, 0);
  const removed = files.reduce((sum, item) => sum + lineCounts(item.file).removed, 0);
  return <div className="workflow-view-grid"><section className="workflow-panel workflow-panel--hero"><div className="workflow-panel__icon"><Code2 size={21} /></div><div><span className="workflow-kicker">Validated proposals</span><h2>Code Changes</h2><p>{files.length} changed {files.length === 1 ? "file" : "files"} across {changedTasks.length} completed coding {changedTasks.length === 1 ? "task" : "tasks"}.</p></div><div className="workflow-change-counts"><span>+{added}</span><span>−{removed}</span></div></section><section className="workflow-panel workflow-panel--wide"><div className="workflow-panel__heading"><div><Files size={18} /><span><strong>Changed files</strong><small>Saved coding proposals</small></span></div></div><ul className="workflow-change-list">{files.map(({ task, file }) => { const counts = lineCounts(file); return <li key={`${task.id}:${file.path}`}><FileCode2 size={17} /><div><strong>{file.path}</strong><small>{task.id} · {file.explanation || "No explanation recorded"}</small></div><Badge tone={file.action === "delete" ? "red" : file.action === "create" ? "green" : "blue"}>{file.action}</Badge><span className="workflow-change-counts"><em>+{counts.added}</em><em>−{counts.removed}</em></span><button type="button" onClick={() => onDiff(task, file)}>Review diff <ChevronRight size={14} /></button></li>; })}</ul></section></div>;
}

function DiffLines({ file }: { file: FileChange }) {
  const lines = parseUnifiedDiff(file.patch);
  if (!lines.length) return <p className="workflow-muted">No validated unified diff was saved for this file.</p>;
  return <div className="workflow-diff" role="table" aria-label={`Unified diff for ${file.path}`}>
    {lines.map((line, index) => <div className={`workflow-diff__row workflow-diff__${line.kind}`} role="row" key={`${index}:${line.text}`}>
      <span role="cell" className="workflow-diff__number" aria-label={line.oldNumber === null ? "No old line" : `Old line ${line.oldNumber}`}>{line.oldNumber ?? ""}</span>
      <span role="cell" className="workflow-diff__number" aria-label={line.newNumber === null ? "No new line" : `New line ${line.newNumber}`}>{line.newNumber ?? ""}</span>
      <code role="cell">{line.text || " "}</code>
    </div>)}
  </div>;
}

export function DiffView({ run, task, file, onSelect }: { run: WorkflowRun; task: WorkflowTask | null; file: FileChange | null; onSelect: (task: WorkflowTask, file: FileChange) => void }) {
  const files = run.tasks.flatMap((item) => (item.code_change?.files ?? []).map((candidate) => ({ task: item, file: candidate })));
  if (!task || !file) return <EmptyPanel icon={<Code2 />} title="No diff selected" text="Select a persisted changed file from Code Changes." />;
  return <div className="workflow-diff-layout"><nav className="workflow-diff-files" aria-label="Proposed changed files"><div><Files size={16} /><strong>Files ({files.length})</strong></div>{files.map((entry) => <button type="button" className={entry.task.id === task.id && entry.file.path === file.path ? "is-active" : ""} key={`${entry.task.id}:${entry.file.path}`} onClick={() => onSelect(entry.task, entry.file)}><FileCode2 size={14} /><span>{entry.file.path}<small>{entry.file.action} · {entry.task.id}</small></span></button>)}</nav><section className="workflow-panel workflow-diff-main"><div className="workflow-diff-header"><div><strong>{file.path}</strong><span>{file.explanation || "No explanation recorded"}</span></div><Badge tone={file.action === "delete" ? "red" : file.action === "create" ? "green" : "blue"}>{file.action}</Badge></div><DiffLines file={file} /></section></div>;
}

export function CompletedView({ run, onSelect, onContinue }: { run: WorkflowRun; onSelect: (view: WorkflowWorkspaceView) => void; onContinue: () => void }) {
  const files = run.tasks.flatMap((task) => task.code_change?.files ?? []);
  const completedTasks = run.tasks.filter((task) => task.status === "completed").length;
  return <div className="workflow-result workflow-result--success"><div className="workflow-result__icon"><CheckCircle2 size={28} /></div><span className="workflow-kicker">Task preparation complete</span><h2>{files.length ? "Validated proposals are ready for review" : "Inspection findings reviewed"}</h2><p>{completedTasks} of {run.tasks.length} tasks completed. Generated code still requires implementation review; inspection findings have their own review record.</p><div className="workflow-result__facts"><div><span>Tasks completed</span><strong>{completedTasks} / {run.tasks.length}</strong></div><div><span>Proposed files</span><strong>{files.length}</strong></div><div><span>Post-coding review</span><strong>{run.post_change?.status ?? "Not started"}</strong></div></div>{files.length > 0 && <div className="workflow-result__files"><strong>Proposed output</strong>{files.map((file) => <div key={file.path}><FileCode2 size={15} /><span>{file.path}</span><small>{file.action}</small></div>)}</div>}<div className="workflow-result__actions">{files.length > 0 && <><button type="button" className="workflow-button" onClick={() => onSelect("changes")}>View code changes</button><button type="button" className="workflow-button" onClick={() => onSelect("diff")}>Review diffs</button><button type="button" className="workflow-button workflow-button--primary" onClick={onContinue}>{run.post_change ? "View post-coding review" : "Continue to post-coding review"} <ArrowRight size={15} /></button></>}</div></div>;
}

export function FailedView({ run, task, canRetry, isRetrying, onRetryTask, onRetryRun }: { run: WorkflowRun; task: WorkflowTask | null; canRetry: boolean; isRetrying: boolean; onRetryTask: (taskId: string) => void; onRetryRun: () => void }) {
  const messages = Array.from(new Set((run.errors.length ? run.errors : run.events.filter((event) => event.status === "failed").map((event) => event.message)).map(readableFailure)));
  const failureTitle = task
    ? `${task.id} could not produce a valid proposal`
    : run.current_stage
      ? `${stageLabel(run, run.current_stage)} could not complete`
      : "Workflow initialization failed";
  return <div className="workflow-result workflow-result--failed"><div className="workflow-result__icon"><XCircle size={28} /></div><span className="workflow-kicker">{run.status === "cancelled" ? "Historical failure" : "Action required"}</span><h2>{failureTitle}</h2><p>{run.status === "cancelled" ? "This saved run was later cancelled. A new approved run is required for more coding." : "The recorded failure stopped this action safely. Existing approved data and completed task proposals remain available."}</p><div className="workflow-failure-details"><strong>Persisted failure details</strong>{messages.length ? <ul>{messages.map((message, index) => <li key={`${index}:${message}`}>{message}</li>)}</ul> : <p>No safe error detail was persisted.</p>}</div><div className="workflow-result__actions">{task && task.status === "failed" && task.diagnostic?.retryable !== false && run.status === "ready_for_execution" && <button type="button" className="workflow-button workflow-button--primary" disabled={isRetrying} onClick={() => onRetryTask(task.id)}><RotateCcw size={15} />{isRetrying ? "Retrying…" : "Retry failed task"}</button>}{!task && canRetry && <button type="button" className="workflow-button workflow-button--primary" disabled={isRetrying} onClick={onRetryRun}><RotateCcw size={15} />{isRetrying ? "Retrying…" : "Start a fresh retry run"}</button>}</div></div>;
}

function EmptyPanel({ icon, title, text }: { icon: ReactNode; title: string; text: string }) {
  return <section className="workflow-empty-panel"><span>{icon}</span><h2>{title}</h2><p>{text}</p></section>;
}


import {
  AlertCircle,
  PauseCircle,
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
  FileText,
  FlaskConical,
  Files,
  GitBranch,
  GitPullRequest,
  History,
  ListChecks,
  RotateCcw,
  ShieldCheck,
  ScanSearch,
  XCircle,
} from "lucide-react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

import { Badge, PriorityBadge, type BadgeTone } from "../../issues/components/Badge";
import type {
  FileChange,
  WorkflowEvent,
  WorkflowRun,
  WorkflowTask,
  PublicationLifecycle,
} from "../api/workflowApi";
import { RepositoryUnderstandingCard } from "./RepositoryUnderstandingCard";
import { currentWorkspaceView, eventIndicator, executionCounts, isTaskEligible, newlyCompletedTimelineViews, nextWorkflowTask, taskExecutionState, taskLabel, timelineStage, type TaskExecutionState, type TimelineState, type WorkflowWorkspaceView } from "../utils/workflowWorkspaceState";
import { diffCounts, parseUnifiedDiff } from "../utils/unifiedDiff";
import { AIWorkingState } from "../../../components/AIWorkingState";

const STATUS_TONE: Record<WorkflowTask["status"], BadgeTone> = {
  pending: "gray",
  ready: "cyan",
  in_progress: "blue",
  completed: "green",
  failed: "red",
};

const stageLabel = (run: WorkflowRun, key: string | null) =>
  run.stages.find((stage) => stage.key === key)?.label ?? "Workflow overview";

const eventTime = (value: string) =>
  new Date(value).toLocaleString([], { month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit" });

const readableFailure = (message: string) =>
  message.replace(/Gemini API error \([^)]*\): (\d{3}) ([A-Z_]+)\.[\s\S]*/i, (_match, code: string, status: string) =>
    `AI provider request failed (HTTP ${code} ${status}). The request could not complete.`);

function StageMark({ state, number }: { state: TimelineState; number: number }) {
  if (state === "completed") return <Check size={16} aria-hidden="true" />;
  if (state === "failed") return <XCircle size={16} aria-hidden="true" />;
  if (state === "blocked") return <AlertCircle size={16} aria-hidden="true" />;
  if (state === "cancelled") return <PauseCircle size={16} aria-hidden="true" />;
  if (state === "available") return <Files size={15} aria-hidden="true" />;
  if (!number) return <Bot size={16} aria-hidden="true" />;
  return <span aria-hidden="true">{number}</span>;
}

export function WorkflowStageRail({ run, view, publication, onSelect }: {
  run: WorkflowRun; view: WorkflowWorkspaceView; publication?: PublicationLifecycle | null; onSelect: (view: WorkflowWorkspaceView) => void;
}) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const contentId = useId();
  const inspectedView = view === "diff" ? "changes" : view;
  const stages = [
    { view: "overview", label: "Overview", icon: Bot },
    { view: "repository", label: "Repository Understanding", icon: Files },
    { view: "tasks", label: "Task Breakdown", icon: ListChecks },
    { view: "coordinator", label: "Coordinator Execution", icon: Braces },
    { view: "coding", label: "Coding Agent", icon: Code2 },
    { view: "changes", label: "Code Changes", icon: FileCode2 },
    { view: "impact", label: "Impact Analysis", icon: ScanSearch },
    { view: "testing", label: "Testing Agent", icon: FlaskConical },
    { view: "review", label: "Review Agent", icon: ShieldCheck },
    { view: "documentation", label: "Documentation Agent", icon: FileText },
    { view: "publication", label: "Publication Agent", icon: GitPullRequest },
  ] as const;
  const stageStates = Object.fromEntries(stages.map((stage) => [stage.view, timelineStage(run, stage.view, publication).state])) as Record<string, TimelineState>;
  const stageSignature = stages.map((stage) => `${stage.view}:${stageStates[stage.view]}`).join("|");
  const previousStageStates = useRef<Record<string, TimelineState>>(stageStates);
  const [newlyCompleted, setNewlyCompleted] = useState<ReadonlySet<string>>(() => new Set());
  useEffect(() => {
    const transitioned = newlyCompletedTimelineViews(previousStageStates.current, stageStates);
    previousStageStates.current = stageStates;
    if (transitioned.length) setNewlyCompleted(new Set(transitioned));
    // Selected historical views are intentionally absent from this persisted-state dependency.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stageSignature]);
  const currentStage = stages.find((stage) => timelineStage(run, stage.view, publication).current);
  const summary = currentStage?.label ?? (run.status === "cancelled" ? "Run cancelled" : run.status === "failed" ? "Run failed" : run.status === "completed" ? "Publication complete" : run.post_change?.status === "completed" ? "Post-change review complete" : run.status === "coding_complete" ? "Coding complete" : "Saved workflow");
  return <aside className="workflow-workspace__rail" aria-label="Workflow views">
    <div className="workflow-workspace__rail-title"><GitBranch size={19} /><div><strong>Execution stages</strong><small>Saved progress · select to inspect</small></div></div>
    <button type="button" className="workflow-timeline-toggle" aria-expanded={mobileOpen} aria-controls={contentId} onClick={() => setMobileOpen((open) => !open)}><GitBranch size={19} /><span><strong>Execution stages</strong><small>{summary}</small></span><ChevronDown size={17} /></button>
    <ol id={contentId} className={mobileOpen ? "is-open" : undefined}>
      {stages.map((item, index) => {
        const stage = timelineStage(run, item.view, publication);
        const selected = inspectedView === item.view;
        const Icon = item.icon;
        return <li key={item.view} data-state={stage.state} data-current={stage.current} data-newly-completed={newlyCompleted.has(item.view)} data-overview={item.view === "overview"}>
          <button type="button" aria-current={selected ? "page" : undefined} className={`${selected ? "is-selected" : ""} ${stage.current ? "is-current" : ""}`} onClick={() => { setMobileOpen(false); onSelect(item.view); }}>
            <span className={`workflow-stage-mark workflow-stage-mark--${stage.state}`}><StageMark state={stage.state} number={index} /></span>
            <span className="workflow-stage-card"><span className="workflow-stage-icon"><Icon size={18} aria-hidden="true" /></span><span className="workflow-stage-copy"><strong>{item.label}</strong><small>{stage.label}</small><span className="workflow-stage-tags">{stage.current && <span className="workflow-stage-current">Current</span>}{selected && <span className="workflow-stage-selected">Viewing</span>}</span></span></span>
          </button>
        </li>;
      })}
    </ol>
  </aside>;
}

export function WorkflowActivityPanel({ run }: { run: WorkflowRun }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const contentId = useId();
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  const currentTask = run.tasks.find((task) => task.id === run.current_task_id);
  const events = [...run.events].sort((a, b) => b.sequence - a.sequence);
  const summaryItems = [
    { label: run.status === "cancelled" ? "Last recorded stage" : "Recorded stage", value: stageLabel(run, run.current_stage) },
    ...(run.tasks.length ? [{ label: "Tasks completed", value: `${completed} / ${run.tasks.length}` }] : []),
    ...(currentTask ? [{ label: run.status === "cancelled" ? "Last selected task" : "Current task", value: `${currentTask.id} · ${currentTask.status.replaceAll("_", " ")}` }] : []),
  ];

  return (
    <aside className="workflow-activity" aria-label="Workflow activity">
      <div className="workflow-activity__heading"><History size={19} /><div><strong>Activity history</strong><span>Newest first · local time</span></div><b aria-label={`${events.length} saved events`}>{events.length}</b></div>
      <button type="button" className="workflow-activity__mobile-toggle" aria-expanded={mobileOpen} aria-controls={contentId} onClick={() => setMobileOpen((open) => !open)}><History size={17} /><span>Activity history <small>{events.length} saved events</small></span><ChevronDown size={17} aria-hidden="true" /></button>
      <div id={contentId} className={`workflow-activity__content${mobileOpen ? " is-open" : ""}`}>
      <div className={`workflow-activity__summary${summaryItems.length === 1 ? " is-single" : ""}${summaryItems.length > 1 && summaryItems.length % 2 === 1 ? " is-odd" : ""}`}>
        {summaryItems.map((item) => <div key={item.label}><span>{item.label}</span><strong>{item.value}</strong></div>)}
      </div>
      <ol className="workflow-activity__events" tabIndex={0} aria-label="Saved workflow events, newest first">
        {events.length ? events.map((event) => <ActivityEvent key={event.sequence} event={event} />) : <li className="workflow-activity__empty">No events have been persisted for this run.</li>}
      </ol>
      </div>
    </aside>
  );
}

function ActivityEvent({ event }: { event: WorkflowEvent }) {
  const status = eventIndicator(event.status);
  const [expanded, setExpanded] = useState(false);
  const messageId = useId();
  const message = readableFailure(event.message);
  const long = message.length > 180;
  return (
    <li className={`is-${status}`}>
      <span className="workflow-activity__dot">{status === "completed" ? <Check size={12} /> : status === "failed" || status === "cancelled" ? <XCircle size={13} /> : status === "running" ? <Clock3 size={12} /> : status === "blocked" ? <AlertCircle size={13} /> : <Circle size={9} />}</span>
      <div><strong>{event.agent}{event.task_id ? ` · ${event.task_id}` : ""}</strong><p id={messageId} className={long && !expanded ? "is-collapsed" : undefined}>{message}</p>{long && <button type="button" className="workflow-event-expand" aria-expanded={expanded} aria-controls={messageId} onClick={() => setExpanded((open) => !open)}>{expanded ? "Show less" : "Show full message"}</button>}<time dateTime={event.created_at} title={new Date(event.created_at).toLocaleString()}>{eventTime(event.created_at)}</time><div className="workflow-activity__event-meta"><span>{event.stage.replaceAll("_", " ")}</span><span>{event.status.replaceAll("_", " ")}</span></div></div>
    </li>
  );
}

export function WorkflowOverview({ run, onSelect, onOpen }: { run: WorkflowRun; onSelect: (view: WorkflowWorkspaceView) => void; onOpen: (task: WorkflowTask) => void }) {
  const nextTask = nextWorkflowTask(run);
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  const terminal = ["cancelled", "completed", "failed"].includes(run.status);
  return <div className="workflow-overview-v3">
    <section className="workflow-panel workflow-v3-hero">
      <div className="workflow-v3-hero__title"><span className="workflow-panel__icon"><Bot size={25} /></span><div><span className="workflow-kicker">Approved plan execution</span><h2>{run.status === "cancelled" ? "Workflow cancelled" : run.status === "failed" ? "Workflow needs attention" : run.status === "completed" ? "Workflow published" : run.status === "coding_complete" ? "Coding complete" : "Execution overview"}</h2><p>{terminal ? "Saved tasks, repository context and activity remain available for inspection." : "Follow the saved task graph and choose the next execution action."}</p></div></div>
      <div className="workflow-v3-progress"><div><strong>{completed}<span> / {run.tasks.length}</span></strong><span>tasks prepared</span></div><div><strong>{run.tasks.length - completed}</strong><span>remaining</span></div>{run.status !== "cancelled" && <button type="button" className="workflow-button workflow-button--primary" onClick={() => onSelect(currentWorkspaceView(run))}>{terminal ? "Inspect run outcome" : "Open current stage"}<ArrowRight size={16} /></button>}</div>
    </section>
    <section className="workflow-panel workflow-v3-snapshot">
      <div className="workflow-panel__heading"><div><ListChecks size={20} /><span><strong>Approved task snapshot</strong><small>{run.tasks.length} saved tasks · exact workflow run</small></span></div><button type="button" onClick={() => onSelect("tasks")}>View all <ChevronRight size={15} /></button></div>
      {run.tasks.length ? <ol className="workflow-v3-task-list">{[...run.tasks].sort((a,b) => a.order - b.order).slice(0,4).map((task) => <li key={task.id}><button type="button" onClick={() => onOpen(task)}><span className={`workflow-v3-task-number ${task.status === "completed" ? "is-complete" : ""}`}>{task.status === "completed" ? <Check size={14} /> : task.order}</span><span><strong>{task.title}</strong><small>{task.id} · {task.dependencies.length ? `Depends on ${task.dependencies.join(", ")}` : "No prerequisites"}</small></span><Badge tone={task.diagnostic?.blocked || task.findings_artifact?.status === "review_required" ? "amber" : STATUS_TONE[task.status]}>{taskLabel(task)}</Badge><ChevronRight size={15} /></button></li>)}</ol> : <p>No runtime tasks have been saved yet.</p>}
    </section>
    <section className="workflow-panel workflow-v3-next"><div className="workflow-panel__heading"><div><Clock3 size={20} /><span><strong>{terminal ? "Saved run" : "Next eligible action"}</strong><small>{terminal ? "Execution is stopped" : "Dependencies and scope checked"}</small></span></div></div>{nextTask ? <><h3>{nextTask.title}</h3><p>{nextTask.description}</p><button type="button" className="workflow-button" onClick={() => onOpen(nextTask)}>{nextTask.findings_artifact ? "Review saved findings" : "Open task details"}<ArrowRight size={15} /></button></> : <><h3>{terminal ? "Inspect the saved task graph" : "No executable task is ready"}</h3><p>{terminal ? "Viewing this run does not restart agents or publish changes." : "Review pending preparation, required clarification or failed dependencies."}</p><button type="button" className="workflow-button" onClick={() => onSelect("tasks")}>View tasks<ChevronRight size={15} /></button></>}</section>
    <section className="workflow-panel workflow-v3-rules"><div className="workflow-panel__heading"><div><ShieldCheck size={20} /><span><strong>Execution rules</strong><small>You control every handoff</small></span></div></div><ul><li><CheckCircle2 size={16} /><span><strong>Approved scope only</strong>Tasks follow the saved plan and dependency order.</span></li><li><Files size={16} /><span><strong>Verify before coding</strong>Repository evidence and authorized file scope are checked independently.</span></li><li><ShieldCheck size={16} /><span><strong>Separate publication approval</strong>Prepared patches remain proposals until reviewed and approved.</span></li></ul></section>
  </div>;
}

export function RepositoryView({ run }: { run: WorkflowRun }) {
  const repositoryStage = run.stages.find((stage) => stage.key === "repository_analysis");
  if (repositoryStage?.status === "running" && !run.repository_understanding) return <AIWorkingState heading="Inspecting repository evidence" description="Reading the bounded repository context for this exact saved workflow run." detail="File evidence appears only after the backend persists the repository-understanding result." />;
  if (!run.repository_understanding) return <EmptyPanel icon={<Files />} title="Repository context unavailable" text="This saved run does not contain a repository-understanding snapshot." />;
  return <RepositoryUnderstandingCard understanding={run.repository_understanding} sourceRevision={run.source_revision} />;
}

export function CoordinatorView({ run, onOpen, onSelect }: { run: WorkflowRun; onOpen: (task: WorkflowTask) => void; onSelect: (view: WorkflowWorkspaceView) => void }) {
  const counts = executionCounts(run);
  const ready = counts.ready;
  const completed = run.tasks.filter((task) => task.status === "completed").length;
  return <div className="workflow-coordinator-v3">
    {run.stages.find((stage) => stage.key === "coordinator")?.status === "running" && <AIWorkingState compact heading="Preparing eligible tasks" description="The coordinator is checking saved dependencies, verified scope and task readiness." />}
    <section className="workflow-panel workflow-v3-hero"><div className="workflow-v3-hero__title"><span className="workflow-panel__icon"><Braces size={25} /></span><div><span className="workflow-kicker">Workflow coordinator</span><h2>Coordinator Execution</h2><p>Checks task readiness, dependency order and the next action permitted by this saved run.</p></div></div><div className="workflow-v3-progress"><div><strong>{completed}<span> / {run.tasks.length}</span></strong><span>tasks prepared</span></div><button type="button" className="workflow-button" onClick={() => onSelect("repository")}>Repository context<ChevronRight size={15} /></button></div></section>
    <section className="workflow-panel workflow-coordinator-guide" aria-label="How the coordinator works"><div><ListChecks size={18} /><span><strong>1. Check readiness</strong><small>Uses saved dependencies, scope and task results.</small></span></div><div><Clock3 size={18} /><span><strong>2. Choose the next task</strong><small>Ready tasks may be opened; blocked tasks explain what is missing.</small></span></div><div><Code2 size={18} /><span><strong>3. Open details safely</strong><small>Opening a task never runs an agent. You explicitly start an allowed action.</small></span></div></section>
    <section className="workflow-panel workflow-coordinator-status"><div><span>Ready now</span><strong>{ready}</strong></div><div><span>Waiting on dependencies</span><strong>{counts.waiting}</strong></div><div><span>Completed</span><strong>{completed}</strong></div><div><span>Blocked / review</span><strong>{counts.blocked}</strong></div><div><span>Executing</span><strong>{counts.running}</strong></div><div><span>Failed</span><strong>{counts.failed}</strong></div></section>
    <section className="workflow-panel workflow-v3-queue"><div className="workflow-panel__heading"><div><ListChecks size={20} /><span><strong>Execution queue</strong><small>Dependency order and eligibility from the saved run</small></span></div><Badge tone="purple">{run.tasks.length} tasks</Badge></div>{run.tasks.length ? <TaskRows run={run} tasks={[...run.tasks].sort((a,b) => a.order - b.order)} compact onOpen={onOpen} /> : <p>No runtime tasks have been saved for this run.</p>}</section>
    <div className="workflow-v3-footnote"><ShieldCheck size={16} /><span>Inspecting a task does not execute it. Prepared proposals still require implementation review and separate publication approval.</span></div>
  </div>;
}

const TASK_STATE_LABEL: Record<TaskExecutionState, string> = {completed: "Completed", executing: "Executing", ready: "Ready now", waiting: "Waiting", blocked: "Blocked", failed: "Failed", cancelled: "Cancelled"};
const TASK_STATE_TONE: Record<TaskExecutionState, BadgeTone> = {completed: "green", executing: "blue", ready: "cyan", waiting: "gray", blocked: "amber", failed: "red", cancelled: "gray"};

function TaskRows({ run, tasks, compact = false, onOpen }: { run: WorkflowRun; tasks: WorkflowTask[]; compact?: boolean; onOpen?: (task: WorkflowTask) => void }) {
  return <ol className={`workflow-task-rows${compact ? " is-compact" : ""}`}>
    {tasks.map((task) => { const state = taskExecutionState(run, task); const pathEvidence = task.diagnostic?.path_resolution; return <li key={task.id} className={`is-${state}`}>
      <span className="workflow-task-rows__order">{task.order}</span>
      <div className="workflow-task-rows__body">
        <div><span className="workflow-task-rows__eyebrow">{task.id} · {task.type.replaceAll("_", " ")}</span><strong>{task.title}</strong><Badge tone={TASK_STATE_TONE[state]}>{state === "failed" && task.diagnostic?.retryable ? "Retryable failure" : TASK_STATE_LABEL[state]}</Badge></div>
        {!compact && <p>{task.description}</p>}
        <small>{task.agent.replaceAll("_", " ")}{task.dependencies.length ? ` · Depends on ${task.dependencies.join(", ")}` : " · No prerequisites"}</small>
        {!compact && <div className="workflow-task-rows__files"><Files size={14} />{task.related_files.length ? `${task.related_files.length} scoped ${task.related_files.length === 1 ? "file" : "files"} · ${task.related_files_verified ? "repository evidence available" : task.authorized_create_files.length ? "approved create scope" : "unverified scope"}` : "No saved file scope"}</div>}
        {pathEvidence && <div className="workflow-task-rows__scope-diagnostic"><AlertCircle size={14} /><span><code>{pathEvidence.requested_path}</code>{pathEvidence.resolved_path ? <> uniquely matches <code>{pathEvidence.resolved_path}</code>; approve that full path in a new plan.</> : pathEvidence.matches.length > 1 ? <> matches {pathEvidence.matches.length} files; select one full path in a new plan.</> : <> was not found; correct it in a new plan.</>}</span></div>}
      </div>
      <div className="workflow-task-rows__meta"><PriorityBadge priority={task.priority} /><span>{task.estimated_complexity}</span>{onOpen && <button type="button" onClick={() => onOpen(task)} aria-label={`Open task details for ${task.id}: ${task.title}`}>Open task details <ChevronRight size={14} /></button>}</div>
    </li>})}
  </ol>;
}

export function TasksView({ run, onOpen }: { run: WorkflowRun; onOpen: (task: WorkflowTask) => void }) {
  const taskStageRunning = run.stages.find((stage) => stage.key === "task_breakdown")?.status === "running";
  return <section className="workflow-panel workflow-task-breakdown"><div className="workflow-panel__heading"><div><ListChecks size={18} /><span><strong>Task Breakdown</strong><small>Persisted tasks, dependencies and current execution readiness</small></span></div><Badge tone="purple">{run.tasks.length} tasks</Badge></div>{run.status === "cancelled" && <p className="workflow-muted">This run was cancelled. Task labels below show the saved state at cancellation; they do not permit execution.</p>}{taskStageRunning && !run.tasks.length ? <AIWorkingState compact heading="Preparing task breakdown" description="The workflow is saving executable tasks and dependency evidence from the approved plan." /> : run.tasks.length ? <TaskRows run={run} tasks={[...run.tasks].sort((a,b) => a.order - b.order)} onOpen={onOpen} /> : <p className="workflow-muted">No runtime tasks were saved for this run.</p>}</section>;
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

export function CompletedView({ run, publication, onSelect, onContinue }: { run: WorkflowRun; publication?: PublicationLifecycle | null; onSelect: (view: WorkflowWorkspaceView) => void; onContinue: () => void }) {
  const files = run.tasks.flatMap((task) => task.code_change?.files ?? []);
  const completedTasks = run.tasks.filter((task) => task.status === "completed").length;
  const published = publication?.publication?.status === "pr_created";
  return <div className="workflow-result workflow-result--success"><div className="workflow-result__icon"><CheckCircle2 size={28} /></div><span className="workflow-kicker">{published ? "Workflow complete" : "Coding stage complete"}</span><h2>{published ? "Pull request created successfully" : files.length ? "Validated proposals are ready for review" : "Inspection findings reviewed"}</h2><p>{published ? "The separately approved publication completed and the saved pull request details are available below." : `${completedTasks} of ${run.tasks.length} tasks completed. Generated code remains a proposal until downstream review and separate publication approval.`}</p><div className="workflow-result__facts"><div><span>Tasks completed</span><strong>{completedTasks} / {run.tasks.length}</strong></div><div><span>Proposed files</span><strong>{files.length}</strong></div><div><span>{published ? "Pull request" : "Impact analysis"}</span><strong>{published ? `#${publication?.publication?.pr_number ?? "saved"}` : run.post_change ? "Recorded" : "Not started"}</strong></div></div>{files.length > 0 && <div className="workflow-result__files"><strong>Proposed output</strong>{files.map((file) => <div key={file.path}><FileCode2 size={15} /><span>{file.path}</span><small>{file.action}</small></div>)}</div>}<div className="workflow-result__actions">{files.length > 0 && <><button type="button" className="workflow-button" onClick={() => onSelect("changes")}>View code changes</button><button type="button" className="workflow-button" onClick={() => onSelect("diff")}>Review diffs</button>{published ? <button type="button" className="workflow-button workflow-button--primary" onClick={() => onSelect("publication")}>View publication <ArrowRight size={15} /></button> : <button type="button" className="workflow-button workflow-button--primary" onClick={onContinue}>{run.post_change ? "Open Impact Analysis" : "Continue to Impact Analysis"} <ArrowRight size={15} /></button>}</>}</div></div>;
}

export function FailedView({ run, task, canRetry, isRetrying, onRetryTask, onRetryRun }: { run: WorkflowRun; task: WorkflowTask | null; canRetry: boolean; isRetrying: boolean; onRetryTask: (taskId: string) => void; onRetryRun: () => void }) {
  const messages = Array.from(new Set((run.errors.length ? run.errors : run.events.filter((event) => event.status === "failed").map((event) => event.message)).map(readableFailure)));
  const failureTitle = task
    ? `${task.id} could not produce a valid proposal`
    : run.current_stage
      ? `${stageLabel(run, run.current_stage)} could not complete`
      : "Workflow initialization failed";
  return <div className="workflow-result workflow-result--failed"><div className="workflow-result__icon"><XCircle size={28} /></div><span className="workflow-kicker">{run.status === "cancelled" ? "Historical failure" : "Action required"}</span><h2>{failureTitle}</h2><p>{run.status === "cancelled" ? "This saved run was later cancelled. A new approved run is required for more coding." : "The recorded failure stopped this action safely. Existing approved data and completed task proposals remain available."}</p><div className="workflow-failure-details"><strong>Persisted failure details</strong>{messages.length ? <ul>{messages.map((message, index) => <li key={`${index}:${message}`}>{message}</li>)}</ul> : <p>No safe error detail was persisted.</p>}</div><div className="workflow-result__actions">{task && isTaskEligible(run, task) && <button type="button" className="workflow-button workflow-button--primary" disabled={isRetrying} onClick={() => onRetryTask(task.id)}><RotateCcw size={15} />{isRetrying ? "Retrying…" : "Retry failed task"}</button>}{!task && canRetry && <button type="button" className="workflow-button workflow-button--primary" disabled={isRetrying} onClick={onRetryRun}><RotateCcw size={15} />{isRetrying ? "Retrying…" : "Start a fresh retry run"}</button>}</div></div>;
}

function EmptyPanel({ icon, title, text }: { icon: ReactNode; title: string; text: string }) {
  return <section className="workflow-empty-panel"><span>{icon}</span><h2>{title}</h2><p>{text}</p></section>;
}


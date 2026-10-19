import { AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, Code2, FileCode2, Files, ListChecks, Loader2, Play, ShieldCheck } from "lucide-react";
import { Badge, PriorityBadge, TaskTypeBadge } from "../../issues/components/Badge";
import type { WorkflowRun, WorkflowTask } from "../api/workflowApi";
import { isTaskEligible, taskLabel, taskProgress, type WorkflowWorkspaceView } from "../utils/workflowWorkspaceState";

export function CodingView({ run, task, isExecuting, requestError, onExecute, onSelect, onPlan, onRefresh }: {
  run: WorkflowRun; task: WorkflowTask | null; isExecuting: boolean; requestError: string | null;
  onExecute: (taskId: string, review?: boolean) => void;
  onSelect: (view: WorkflowWorkspaceView, extras?: {task?: string; file?: string}) => void; onPlan: () => void; onRefresh: () => void;
}) {
  if (!task) return <section className="workflow-empty-panel"><Code2 size={30} /><h2>No task selected</h2><p>Choose a saved task from Task Breakdown.</p><button className="workflow-button" onClick={() => onSelect("tasks")}>View task breakdown</button></section>;
  const eligible = isTaskEligible(run, task);
  const active = !["cancelled", "completed", "failed"].includes(run.status)
    && (run.status === "running" && task.status === "in_progress" || isExecuting);
  const progress = taskProgress(run);
  const inspection = task.agent === "repository_inspection" || Boolean(task.findings_artifact);
  const review = task.findings_artifact?.status === "review_required";
  const canReview = review && run.status === "ready_for_execution" && task.dependencies.every((id) => run.tasks.some((dep) => dep.id === id && dep.status === "completed"));
  const inspectionRepair = eligible && inspection && task.diagnostic?.code === "NON_CODE_TASK_UNSUPPORTED";
  const waiting = task.dependencies.some((id) => !run.tasks.some((dep) => dep.id === id && dep.status === "completed"));
  const blocked = Boolean(task.diagnostic?.blocked) && !inspectionRepair;
  const dependencies = task.dependencies.map((id) => ({id, task: run.tasks.find((candidate) => candidate.id === id)}));
  const nextPermittedAction = run.status === "cancelled" ? "Inspect saved results only"
    : task.code_change ? "Review the saved proposal and unified diff"
    : review ? "Review and confirm the saved inspection findings"
    : eligible ? inspection ? "Prepare repository inspection findings" : "Run the Coding Agent for this task"
    : blocked ? "Revise and approve the engineering plan"
    : waiting ? "Wait for prerequisite tasks to complete"
    : "Resolve saved task scope or workflow state";
  const tone = active ? "purple" : blocked || review ? "amber" : task.status === "failed" ? "red" : task.status === "completed" ? "green" : "gray";
  return <div className="workflow-coding">
    <section className="workflow-panel workflow-coding__hero">
      <div className="workflow-coding__title"><span className="workflow-panel__icon"><Code2 size={25} /></span><div><span className="workflow-kicker">{inspection ? "Repository inspection" : "Coding Agent"} · {task.id}</span><h2>{task.title}</h2></div><Badge tone={run.status === "cancelled" ? "gray" : tone}>{run.status === "cancelled" ? "Cancelled run" : active ? "Executing" : inspectionRepair ? "Ready for inspection" : !task.code_change && !task.findings_artifact && waiting && !task.diagnostic && ["pending", "ready"].includes(task.status) ? "Waiting on dependencies" : taskLabel(task)}</Badge></div>
      <p>{task.description}</p>
      <div className="workflow-coding__metadata"><TaskTypeBadge type={task.type} /><PriorityBadge priority={task.priority} /><span>Complexity: {task.estimated_complexity}</span><span>Dependencies: {task.dependencies.join(", ") || "None"}</span></div>
      <div className="workflow-coding__progress"><ListChecks size={16} /><span><strong>{progress.prepared}/{progress.total} tasks prepared</strong> · {progress.proposals} code proposals · {progress.inspections} inspections reviewed</span></div>
    </section>

    {task.status === "completed" && !task.code_change && !task.findings_artifact && <div className="workflow-coding__notice" role="status"><AlertTriangle size={19} /><div><strong>No result artifact recorded</strong><p>The saved task is marked prepared, but this record has no code proposal or inspection findings. Completion of the implementation and tests cannot be established from this record.</p></div></div>}
    {run.status === "cancelled" && <div className="workflow-coding__notice" role="status"><AlertTriangle size={19} /><div><strong>This run is cancelled</strong><p>Saved task state: {taskLabel(task)}. Inspection is available; execution requires a new approved run.</p></div></div>}
    {inspectionRepair && <div className="workflow-coding__notice" role="status"><ListChecks size={19} /><div><strong>Inspection recovery available</strong><p>This saved task was blocked by the former file-change path. Prepare findings through repository inspection, then review them explicitly. This does not generate code.</p></div></div>}
    {active && <div className="workflow-coding__notice is-running" role="status"><Loader2 className="workflow-spin" size={19} /><div><strong>{inspection ? "Preparing saved inspection findings" : "Preparing a code proposal"}</strong><p>Waiting for the backend result. Progress percentages and execution logs are not supplied by the provider.</p></div></div>}
    {requestError && <div className="workflow-coding__notice is-error" role="alert"><AlertTriangle size={19} /><div><strong>Request did not complete</strong><p>{requestError} Refresh the saved run before retrying an interrupted request.</p><button className="workflow-button" onClick={onRefresh}>Refresh saved run</button></div></div>}

    {task.diagnostic && !review && !inspectionRepair && <section className={`workflow-coding__notice ${blocked ? "is-blocked" : "is-error"}`}><AlertTriangle size={20} /><div><strong>{blocked ? "Clarification or repair required" : "Task execution failed"}</strong><p>{task.diagnostic.message}</p><small>{task.diagnostic.code} · {task.diagnostic.phase}</small>{(blocked || !task.diagnostic.retryable) && <button className="workflow-button" onClick={onPlan}>Review / revise engineering plan<ArrowRight size={15} /></button>}</div></section>}

    {!task.code_change && !task.findings_artifact && run.status !== "cancelled" && task.status !== "completed" && <section className="workflow-panel workflow-coding__action"><div><h3>{eligible ? inspection ? "Prepare inspection findings" : task.status === "failed" ? "Retry code proposal" : "Generate a reviewable proposal" : "Execution is unavailable"}</h3><p>{eligible ? "The backend rechecks plan approval, dependencies, pinned source and file scope. Nothing is published." : active ? "A task request is already executing." : blocked || task.diagnostic?.retryable === false ? "Repair the saved requirements or context through an explicitly revised and approved plan." : "Review the task dependencies, saved run state and authorized file scope."}</p></div>{(eligible || active) && <button className="workflow-button workflow-button--primary" disabled={!eligible || active} onClick={() => onExecute(task.id)}><Play size={16} />{active ? "Task executing…" : inspection ? "Prepare findings" : task.status === "failed" ? "Retry Coding Agent" : "Run Coding Agent"}</button>}</section>}

    {task.code_change && <section className="workflow-panel workflow-coding__result"><div className="workflow-panel__heading"><div><CheckCircle2 size={20} /><span><strong>Code proposal saved</strong><small>{task.verification?.patch === "validated" ? "Patch validated · implementation review required" : "Historical proposal · validation provenance unavailable"}</small></span></div></div><p>{task.code_change.summary}</p><div className="workflow-coding__review"><span>Human review: {task.verification?.human_review ?? "Not recorded"}</span><span>Tests: {task.verification?.tests ?? "Not recorded"}</span>{task.verification?.validated_files && <span>Validated files: {task.verification.validated_files.length}</span>}{task.verification?.model_used && <span>Model: {task.verification.model_used}</span>}</div>{task.verification?.source_revision && <div className="workflow-coding__revision"><span>Validated against pinned revision</span><code>{task.verification.source_revision}</code></div>}{Boolean(task.verification?.validation_warnings?.length) && <div className="workflow-coding__notice is-blocked"><AlertTriangle size={17} /><div><strong>Validation warnings</strong><p>{task.verification!.validation_warnings!.join(" ")}</p></div></div>}<button className="workflow-button workflow-button--primary" onClick={() => onSelect("changes", {task: task.id})}>View this task's code changes<ArrowRight size={16} /></button>{task.code_change.files[0] && <button className="workflow-button" onClick={() => onSelect("diff", {task: task.id, file: task.code_change!.files[0].path})}>View unified diff<Code2 size={16} /></button>}</section>}

    <section className="workflow-panel workflow-coding__scope"><div className="workflow-panel__heading"><div><Files size={20} /><span><strong>Repository file scope</strong><small>Checked independently again before code generation</small></span></div></div>
      {task.related_files.length ? <ul>{task.related_files.map((path) => <li key={path}><FileCode2 size={17} /><code>{path}</code><Badge tone={task.authorized_create_files.includes(path) ? "purple" : task.related_files_verified ? "green" : "amber"}>{task.authorized_create_files.includes(path) ? "Authorized create" : task.related_files_verified ? "Repository verified" : "Unverified candidate"}</Badge></li>)}</ul> : <p>No verified or authorized file scope is saved. A plan/context repair is required before implementation.</p>}
      {task.branch && <p className="workflow-coding__branch">Branch record: <code>{task.branch.name}</code> · {task.branch.status.replaceAll("_", " ")}</p>}
    </section>
    <section className="workflow-panel workflow-coding__requirements"><div className="workflow-panel__heading"><div><ShieldCheck size={20} /><span><strong>Task objective & acceptance</strong><small>Saved task information; no inferred requirements</small></span></div></div><p>{task.expected_outcome === "Task completed as described." ? "No specific acceptance checks were saved. Review the approved description." : task.expected_outcome || "No separate expected outcome was saved. The approved title and description define the task."}</p><small>Implementation acceptance and test success require separate evidence and review.</small></section>
    <section className="workflow-panel workflow-coding__task-state"><div className="workflow-panel__heading"><div><ListChecks size={20} /><span><strong>Dependency status & next action</strong><small>Derived from this saved run; opening this page does not execute an agent</small></span></div></div>
      {dependencies.length ? <ul>{dependencies.map(({id, task: dependency}) => <li key={id}><span><strong>{id}</strong>{dependency?.title ?? "Dependency record unavailable"}</span><Badge tone={dependency?.status === "completed" ? "green" : dependency?.status === "failed" ? "red" : "gray"}>{dependency?.status === "completed" ? "Completed" : dependency?.status === "failed" ? "Failed" : dependency ? taskLabel(dependency) : "Missing"}</Badge></li>)}</ul> : <p>No prerequisites are saved for this task.</p>}
      <div className="workflow-coding__next-action"><ArrowRight size={17} /><span><small>Next permitted action</small><strong>{nextPermittedAction}</strong></span></div>
    </section>

    {task.findings_artifact && <section className="workflow-panel workflow-coding__result"><div className="workflow-panel__heading"><div><ListChecks size={20} /><span><strong>Saved inspection findings</strong><small>{task.findings_artifact.status.replaceAll("_", " ")}</small></span></div></div><p>{task.findings_artifact.limitations}</p><div className="workflow-coding__revision"><span>Pinned source revision</span><code>{task.findings_artifact.source_revision}</code></div><ul>{task.findings_artifact.findings.map((finding) => <li key={finding.path}><code>{finding.path}</code><p>{finding.observation}</p><small>Saved AI inference · content fetched at the pinned revision</small></li>)}</ul>{canReview && <button className="workflow-button workflow-button--primary" disabled={isExecuting} onClick={() => onExecute(task.id, true)}><CheckCircle2 size={16} />{isExecuting ? "Saving review…" : "Confirm findings reviewed"}</button>}</section>}





    <footer className="workflow-coding__navigation"><button className="workflow-button" onClick={() => onSelect("tasks")}><ArrowLeft size={15} />Task breakdown</button><span>Proposals are not commits, test results or publication approval.</span></footer>
  </div>;
}

import { useQuery } from "@tanstack/react-query";
import { Bot, CheckCircle2, ChevronRight, ClipboardList, FileText, GitBranch, GitFork, LockKeyhole, Play, ShieldCheck, Workflow } from "lucide-react";
import { getIssue } from "../../issues/api/issuesApi";
import type { EngineeringPlan } from "../../issues/api/engineeringPlanApi";
import { getRepository } from "../../onboarding/api/githubApi";
import { getApiErrorMessage } from "../../../api/errorMessage";

const stages = ["Repository context", "Task breakdown", "Coordinator", "Task execution", "Testing & review", "Publication"];

export function WorkflowStart({ plan, isLatest, repositoryId, issueNo, pending, onStart, onPlan }: {
  plan: EngineeringPlan | null; repositoryId: string; issueNo: number;
  isLatest: boolean; pending: boolean; onStart: () => void; onPlan: () => void;
}) {
  const context = useQuery({ queryKey: ["workflow-start-context", repositoryId, issueNo], queryFn: async () => {
    const [issue, repository] = await Promise.all([getIssue(repositoryId, issueNo), getRepository(repositoryId)]);
    return { issue, repository };
  } });
  const approved = isLatest && plan?.status === "completed" && plan.approval_status === "approved";
  return <div className="workflow-launch">
    {context.isError && <div role="alert" className="ai-analysis-alert">{getApiErrorMessage(context.error, "Unable to load issue context.")}<button className="workflow-button" onClick={() => void context.refetch()}>Retry</button></div>}
    <section className="workflow-launch__summary">
      <div className="workflow-launch__issue"><span className="workflow-panel__icon"><FileText size={30} /></span><div><span className="workflow-kicker">Issue #{issueNo}</span><h2>{context.data?.issue.title ?? (context.isPending ? "Loading issue…" : "Issue context unavailable")}</h2><p>{plan?.summary ?? "Complete the engineering plan to prepare this workflow."}</p><div className="workflow-launch__metadata"><span><GitFork size={15} />{context.data?.repository.full_name ?? "Repository context pending"}</span>{plan?.source_branch ? <span><GitBranch size={15} />{plan.source_branch} @ {plan.source_revision?.slice(0, 8) ?? "unverified"}</span> : context.data && <span><GitBranch size={15} />Legacy plan has no pinned source</span>}</div></div></div>
      <div className="workflow-launch__ready"><div className="workflow-launch__stats"><div><CheckCircle2 size={24} /><span>Plan status<strong className={approved ? "workflow-launch__approved" : ""}>{approved ? "Approved" : !isLatest && plan ? "Historical version" : "Approval required"}</strong></span></div><div><ClipboardList size={24} /><span>Approved tasks<strong>{approved ? plan.tasks.length : "—"}</strong></span></div></div>{!isLatest && plan && <p className="workflow-launch__binding-note">This saved plan is read-only history. Review and approve the latest plan before starting a new workflow.</p>}<button className="workflow-button workflow-button--primary" disabled={pending || !approved || !context.data} onClick={onStart}><Play size={18} />{pending ? "Preparing workflow…" : "Start AI Workflow"}<ChevronRight size={18} /></button><button className="workflow-launch__plan-link" onClick={onPlan}>View saved plan & task breakdown <ChevronRight size={14} /></button></div>
    </section>
    <div className="workflow-launch__columns">
      <section className="workflow-panel workflow-launch__stages"><h2><Workflow size={22} />Workflow stages</h2><p>Preparation starts after your click. Task execution remains under your control.</p><ol>{stages.map((stage, index) => <li key={stage}><span>{index + 1}</span><strong>{stage}</strong><small>{index < 3 ? "On start" : index === 3 ? "Explicit task action" : index === 4 ? "Separate review action" : "Separate approval"}</small></li>)}</ol></section>
      <section className="workflow-panel workflow-launch__tasks"><h2><ClipboardList size={22} />Approved task snapshot</h2><p>{approved ? `${plan.tasks.length} tasks from the approved engineering plan.` : "Approve the current plan before execution."}</p><ol>{(plan?.tasks ?? []).map((task, index) => <li key={task.id}><span>{index + 1}</span><div><strong>{task.title}</strong><small>{task.id} · {task.dependencies.length ? `Depends on ${task.dependencies.join(", ")}` : "No prerequisites"}</small></div><em>{task.priority}</em></li>)}</ol></section>
    </div>
    <section className="workflow-panel workflow-launch__rules"><h2><ShieldCheck size={22} />Execution rules</h2><div><p><Bot size={20} /><span><strong>Prepare from repository evidence</strong>Starting saves a run, pins the source revision, reads bounded repository context and prepares the task graph.</span></p><p><Play size={20} /><span><strong>You choose each task action</strong>Code generation requires an explicit action. Inspection findings require review; missing specifications require clarification.</span></p><p><LockKeyhole size={20} /><span><strong>Review before publication</strong>A validated patch remains a proposal. Tests, human review and GitHub publication have separate gates.</span></p></div></section>
  </div>;
}

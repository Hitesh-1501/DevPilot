import "../src/styles/globals.css";
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Bot, GitBranch, ListChecks, ShieldCheck } from "lucide-react";
import { CodingView } from "../src/features/workflow/components/WorkflowCoding";
import { ChangesView, DiffView } from "../src/features/workflow/components/WorkflowCodeReview";
import { PostChangePanel } from "../src/features/workflow/components/PostChangePanel";
import { CoordinatorView, RepositoryView, TasksView, WorkflowActivityPanel, WorkflowOverview, WorkflowStageRail } from "../src/features/workflow/components/WorkflowWorkspace";
import { selectDiffProposal, workspaceSearch, type WorkflowWorkspaceView } from "../src/features/workflow/utils/workflowWorkspaceState";
import { workflowFixture } from "./workflowFixtures";
import "../src/styles/theme.css";
import "../src/features/dashboard/styles/dashboard-shell.css";
import "../src/features/issues/styles/issues-shared.css";
import "../src/features/issues/styles/ai-analysis.css";
import "../src/features/workflow/styles/workflow.css";
import "../src/features/workflow/styles/workflow-execution.css";
import "../src/features/workflow/styles/workflow-execution-refinements.css";
import "../src/features/workflow/styles/workflow-workspace.css";
import "../src/features/workflow/styles/workflow-coding.css";

export default function FixturePage() {
  const [params, setParams] = useState(new URLSearchParams(window.location.search));
  const [notice, setNotice] = useState("");
  useEffect(() => { const restore = () => setParams(new URLSearchParams(window.location.search)); window.addEventListener("popstate", restore); return () => window.removeEventListener("popstate", restore); }, []);
  const run = workflowFixture(params.get("scenario") ?? "ready");
  const view = (params.get("view") ?? "coding") as WorkflowWorkspaceView;
  const selected = (params.has("task") ? run.tasks.find((task) => task.id === params.get("task")) : run.tasks.find((task) => task.id === run.current_task_id)) ?? null;
  const proposal = selectDiffProposal(run, params.get("task"), params.get("file"));
  const owner = view === "diff" ? proposal.task : selected;
  const file = view === "diff" ? proposal.file : null;
  const navigate = (view: WorkflowWorkspaceView, extras?: {task?: string; file?: string}) => { const next = workspaceSearch(params, run.id, view, extras); window.history.pushState(null, "", `?${next}`); setParams(next); };
  return <div className="app-shell"><aside className="app-sidebar"><div className="app-sidebar__brand"><h2>DevPilot</h2><span>Deterministic fixture workspace</span></div><nav className="app-sidebar__nav"><button className="workflow-button" onClick={() => navigate("overview")}><Bot size={18} />Overview</button><button className="workflow-button" onClick={() => navigate("coordinator")}><GitBranch size={18} />Coordinator</button><button className="workflow-button" onClick={() => navigate("coding")}><ListChecks size={18} />Coding Agent</button><button className="workflow-button" onClick={() => navigate("changes")}>Code changes</button></nav></aside><div className="app-shell__main"><header className="app-header"><strong>Deterministic UI fixtures · No API, Gemini or GitHub calls</strong></header><main className="app-shell__content"><div className="ai-analysis-page workflow-workspace"><nav className="issue-detail-breadcrumb">Fixture workspace / Issue #3 / {view}</nav><header className="workflow-workspace__header"><div><span className="workflow-kicker">Approved plan execution · Fixture</span><h1>{view === "diff" ? "Code Diff Viewer" : view === "changes" ? "Code Changes" : view === "coding" ? "Coding Agent Execution" : "Workflow workspace"}</h1><p>{run.repository_full_name} · Saved run: {run.id} · {run.status}</p></div></header>{notice && <div role="status" className="workflow-coding__notice">{notice}</div>}<div className="workflow-workspace__layout"><WorkflowStageRail run={run} view={view} onSelect={navigate} /><div className="workflow-workspace__main">
    {view === "coding" && <CodingView run={run} task={selected} isExecuting={false} requestError={null} scopeRepairError={null} isRepairingScope={false} onRepairScope={() => setNotice("Fixture only: scope correction is disabled. API behavior is tested separately.")} onExecute={() => setNotice("Fixture only: execution/review mutations are disabled. API behavior is tested separately.")} onSelect={navigate} onPlan={() => setNotice("Fixture plan: revise requirements and explicitly approve a new plan before execution.")} onRefresh={() => window.location.reload()} />}
    {view === "changes" && <ChangesView run={run} taskId={params.get("task")} onAll={() => navigate("changes")} onDiff={(task, file) => navigate("diff", {task: task.id, file: file.path})} />}
    {view === "diff" && <DiffView onTask={(task) => navigate("coding", {task: task.id})} run={run} task={owner} file={file} onSelect={(task, file) => navigate("diff", {task: task.id, file: file.path})} onBack={() => navigate("changes", owner ? {task: owner.id} : undefined)} />}
    {view === "tasks" && <TasksView run={run} onOpen={(task) => navigate("coding", {task: task.id})} />}
    {view === "overview" && <WorkflowOverview run={run} onSelect={navigate} onOpen={(task) => navigate("coding", {task: task.id})} />}
    {view === "coordinator" && <CoordinatorView run={run} onSelect={navigate} onOpen={(task) => navigate("coding", {task: task.id})} />}
    {view === "repository" && <RepositoryView run={run} />}
    {["impact", "testing", "review", "documentation"].includes(view) && run.post_change && <PostChangePanel result={run.post_change} focus={view as "impact" | "testing" | "review" | "documentation"} />}
    {["impact", "testing", "review", "documentation"].includes(view) && !run.post_change && <section className="workflow-empty-panel"><ShieldCheck /><h2>Not started</h2><p>No saved result exists for this fixture stage. Visiting it does not start an agent.</p></section>}
    </div><WorkflowActivityPanel run={run} /></div></div></main></div></div>;
}
createRoot(document.getElementById("root")!).render(<FixturePage />);

import { useState } from "react";
import { ArrowLeft, Check, ChevronRight, Code2, Copy, FileCode2, FileText, Files, Search, ShieldCheck } from "lucide-react";
import type { FileChange, WorkflowRun, WorkflowTask } from "../api/workflowApi";
import { inspectFilePatch, parseUnifiedDiff } from "../utils/unifiedDiff";
import { copyTextWithFeedback } from "../../../utils/actionFeedback";

type Entry = { task: WorkflowTask; file: FileChange };
const entriesFor = (run: WorkflowRun, taskId?: string | null): Entry[] => run.tasks
  .filter((task) => !taskId || task.id === taskId)
  .flatMap((task) => (task.code_change?.files ?? []).map((file) => ({ task, file })));
const patchFor = (file: FileChange) => inspectFilePatch(file.patch, file.path, file.action);
const FileIcon = ({path}: {path: string}) => /\.(md|txt|xml|json|ya?ml)$/i.test(path) ? <FileText size={19} /> : <FileCode2 size={19} />;

function CopyPatch({ patch, valid }: {patch: string | null; valid: boolean}) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  const copy = async () => {
    const feedback = await copyTextWithFeedback(patch ?? "", "Patch copied to the clipboard.", "Clipboard unavailable. Expand Raw patch below to select the exact patch.");
    setState(feedback.tone === "success" ? "copied" : "failed");
  };
  return <div className="workflow-patch-copy"><button type="button" className="workflow-button" disabled={!valid} onClick={() => void copy()}>{state === "copied" ? <Check size={15} /> : <Copy size={15} />}{state === "copied" ? "Copied" : "Copy patch"}</button><span role="status" aria-live="polite">{state === "copied" ? "Patch copied to the clipboard." : state === "failed" ? "Clipboard unavailable. Expand Raw patch below to select the exact patch." : ""}</span></div>;
}

/** Lightweight tokens preserve the exact displayed diff text; no HTML injection. */
function SourceLine({text, enabled}: {text: string; enabled: boolean}) {
  if (!enabled || text.length > 10000) return <>{text || " "}</>;
  return <>{text.split(/("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:fun|val|var|class|const|let|def|return|if|else|import|from|async|await|function|export|interface|type|public|private|null|None|true|false)\b)/g).map((token, index) => <span key={index} className={/^["']/.test(token) ? "syntax-string" : /^(fun|val|var|class|const|let|def|return|if|else|import|from|async|await|function|export|interface|type|public|private|null|None|true|false)$/.test(token) ? "syntax-keyword" : undefined}>{token}</span>)}</>;
}

export function ChangesView({ run, taskId, onDiff, onAll }: { run: WorkflowRun; taskId?: string | null; onDiff: (task: WorkflowTask, file: FileChange) => void; onAll?: () => void }) {
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("all");
  const entries = entriesFor(run, taskId);
  const visible = entries.filter(({task, file}) => (action === "all" || file.action === action) && `${file.path} ${task.id}`.toLowerCase().includes(search.toLowerCase()));
  if (!entries.length) return <section className="workflow-empty-panel"><Code2 size={30} /><h2>No code proposal yet</h2><p>{taskId ? `Task ${taskId} has no saved code proposal. Inspection findings and clarification results do not create diffs.` : "This run has no saved code proposal. Inspect a task to see its outcome or recovery requirements."}</p>{taskId && onAll && <button className="workflow-button" onClick={onAll}>View all run proposals</button>}</section>;
  const valid = entries.filter(({file}) => patchFor(file).valid);
  const totals = valid.reduce((sum, {file}) => { const patch = patchFor(file); return {added: sum.added + patch.added, removed: sum.removed + patch.removed}; }, {added: 0, removed: 0});
  const unique = new Set(entries.map(({file}) => file.path)).size;
  return <div className="workflow-review workflow-review--proposals">
    <header className="workflow-review__hero"><span className="workflow-panel__icon"><Code2 size={26} /></span><div><span className="workflow-kicker">{taskId ? `Task ${taskId}` : "Exact saved run"} · Proposed changes</span><h2>Code changes</h2><p>{unique} unique files · {entries.length} saved file versions. Each patch retains its task baseline.</p></div>{taskId && onAll && <button className="workflow-button" onClick={onAll}>All run proposals</button>}</header>
    <div className="workflow-review__stats" aria-label="Saved file proposal totals"><div><strong>{unique}</strong><span>Unique files</span></div>{(["create", "modify", "delete"] as const).map((action) => <div key={action}><strong>{entries.filter(({file}) => file.action === action).length}</strong><span>{({create: "Created", modify: "Modified", delete: "Deleted"})[action]} versions</span></div>)}<div className="is-added"><strong>+{totals.added}</strong><span>Patch lines added</span></div><div className="is-removed"><strong>−{totals.removed}</strong><span>Patch lines removed</span></div></div>
    {valid.length !== entries.length && <div className="workflow-coding__notice is-error" role="alert">{entries.length - valid.length} saved file patches are missing or structurally inconsistent. Their line totals are unavailable.</div>}
    {entries.some(({task}) => task.verification?.patch !== "validated") && <div className="workflow-coding__notice" role="status"><ShieldCheck size={17} /><span>Historical proposals are included. Repository baseline validation was not recorded for every version; structural patch counts do not establish provenance.</span></div>}
    <section className="workflow-panel workflow-review__files"><div className="workflow-panel__heading"><div><Files size={20} /><span><strong>Proposed files</strong><small>Choose a saved file version to inspect its unified diff</small></span></div></div>
      <div className="workflow-review__filters"><label className="workflow-diff-search"><Search size={15} /><input aria-label="Search changed files" placeholder="Search files or task ID…" value={search} onChange={(event) => setSearch(event.target.value)} /></label><select aria-label="Filter proposed file action" value={action} onChange={(event) => setAction(event.target.value)}><option value="all">All actions</option><option value="create">Create</option><option value="modify">Modify</option><option value="delete">Delete</option></select></div>
      {!visible.length && <p role="status">No files match these filters.</p>}
      {visible.map(({task, file}) => { const patch = patchFor(file); return <button className="workflow-review__file" type="button" key={`${task.id}:${file.path}`} onClick={() => onDiff(task, file)}><FileIcon path={file.path} /><span><strong>{file.path}</strong><small>{task.id} · {file.explanation || "No explanation recorded"}</small></span><b className={`workflow-review__action is-${file.action}`}>{file.action}</b><em>{patch.valid ? `+${patch.added} / −${patch.removed}` : "Patch unavailable"}</em><ChevronRight size={18} /></button>; })}
    </section><p className="workflow-review__note"><ShieldCheck size={16} />Totals describe saved patches, not a combined final commit. Tests, implementation review and publication remain separate.</p>
  </div>;
}

export function DiffView({ run, task: selectedTask, file, onSelect, onBack, onTask }: { run: WorkflowRun; task: WorkflowTask | null; file: FileChange | null; onSelect: (task: WorkflowTask, file: FileChange) => void; onBack?: () => void; onTask?: (task: WorkflowTask) => void }) {
  const [search, setSearch] = useState("");
  const entries = entriesFor(run);
  const task = entries.find((entry) => entry.file === file)?.task ?? selectedTask;
  if (!task || !file) return <section className="workflow-empty-panel"><Code2 size={30} /><h2>No diff selected</h2><p>Choose a saved proposed file from Code Changes.</p>{onBack && <button className="workflow-button" onClick={onBack}>View code changes</button>}</section>;
  const patch = patchFor(file);
  const lines = patch.valid ? parseUnifiedDiff(file.patch) : [];
  const assessment = task.code_change?.requirement_evidence?.filter((item) => item.paths.includes(file.path)) ?? [];
  return <div className="workflow-review workflow-review--diff">
    <header className="workflow-review__hero"><span className="workflow-panel__icon"><Code2 size={26} /></span><div><span className="workflow-kicker">Saved proposal · {task.id}</span><h2>Unified diff</h2><p>{task.verification?.patch === "validated" ? "Backend patch validation recorded. Implementation acceptance still requires review." : "Historical patch · trusted baseline validation was not recorded."}</p></div>{onBack && <button className="workflow-button" onClick={onBack}><ArrowLeft size={15} />Code changes</button>}</header>
    <div className="workflow-diff-layout">
      <aside className="workflow-diff-browser"><nav className="workflow-diff-files" aria-label="Proposed changed files"><div><Files size={18} /><strong>Files ({entries.length} versions)</strong></div><label className="workflow-diff-search"><Search size={15} /><input aria-label="Search proposed files" placeholder="Search files…" value={search} onChange={(event) => setSearch(event.target.value)} /></label>{entries.filter(({file}) => file.path.toLowerCase().includes(search.toLowerCase())).map((entry) => { const selected = entry.task.id === task.id && entry.file.path === file.path; const candidate = patchFor(entry.file); return <button type="button" aria-current={selected ? "true" : undefined} className={selected ? "is-active" : ""} key={`${entry.task.id}:${entry.file.path}`} onClick={() => onSelect(entry.task, entry.file)}><FileIcon path={entry.file.path} /><span><strong>{entry.file.path.split("/").at(-1)}</strong><small>{entry.file.path} · {entry.task.id}</small><small>{entry.file.action} · {candidate.valid ? `+${candidate.added} / −${candidate.removed}` : "Patch unavailable"}</small></span></button>; })}{!entries.some(({file}) => file.path.toLowerCase().includes(search.toLowerCase())) && <p className="workflow-review__missing">No files match this search.</p>}</nav>
      <section className="workflow-diff-provenance"><h3><ShieldCheck size={17} />Review status</h3><dl><div><dt>Patch</dt><dd>{task.verification?.patch ?? "Not recorded"}</dd></div><div><dt>Human review</dt><dd>{task.verification?.human_review ?? "Not recorded"}</dd></div><div><dt>Tests</dt><dd>{task.verification?.tests ?? "Not recorded"}</dd></div></dl><details><summary>About validation</summary><p>Structural display checks do not prove repository provenance or implementation correctness.</p></details></section></aside>
      <section key={`${task.id}:${file.path}`} className="workflow-panel workflow-diff-main workflow-diff-main--revealed"><div className="workflow-diff-header"><FileIcon path={file.path} /><div><strong>{file.path}</strong><details className="workflow-diff-rationale"><summary>Change rationale</summary><p>{file.explanation || "No explanation recorded"}</p></details></div><span className={`workflow-review__action is-${file.action}`}>{file.action}</span></div><div className="workflow-diff__toolbar"><span>Unified view · {task.id}</span>{onTask && <button className="workflow-button" onClick={() => onTask(task)}>View task</button>}{patch.valid && <><strong className="is-added">+{patch.added}</strong><strong className="is-removed">−{patch.removed}</strong></>}<CopyPatch key={`${run.id}:${task.id}:${file.path}`} patch={file.patch} valid={patch.valid} /></div>
        {patch.valid && <div className="workflow-diff-paths"><span>Original <code>{patch.oldPath}</code></span><span>Proposed <code>{patch.newPath}</code></span></div>}
        {lines.length ? <div className="workflow-diff" role="table" tabIndex={0} aria-label={`Unified diff for ${file.path}`}>{lines.map((line, index) => <div role="row" className={`workflow-diff__row workflow-diff__${line.kind}`} key={`${index}:${line.text}`}><span role="cell" className="workflow-diff__number" aria-label={line.oldNumber === null ? "No old line" : `Old line ${line.oldNumber}`}>{line.oldNumber ?? ""}</span><span role="cell" className="workflow-diff__number" aria-label={line.newNumber === null ? "No new line" : `New line ${line.newNumber}`}>{line.newNumber ?? ""}</span><code role="cell"><SourceLine text={line.text} enabled={["add", "delete", "context"].includes(line.kind) && /\.(kt|java|xml|tsx?|jsx?|py|css|html)$/i.test(file.path)} /></code></div>)}</div> : <p role="alert" className="workflow-review__missing">{patch.reason} Proposed content is not substituted for a diff.</p>}
        {patch.valid && <details className="workflow-raw-patch"><summary>Raw patch</summary><textarea readOnly aria-label="Exact saved patch" value={file.patch ?? ""} spellCheck={false} /></details>}
      </section>
    </div><p className="workflow-review__note">Green + lines add content; red − lines remove content. Unchanged context, hunk headers and original/proposed line numbers retain the saved patch structure.</p>
    <details className="workflow-panel workflow-assessment"><summary>AI requirement assessment</summary><p>Saved AI explanations await human review; they do not prove requirement completion.</p>{assessment.length ? <ul>{assessment.map((item, index) => <li key={index}><strong>{item.requirement}</strong><p>{item.explanation}</p></li>)}</ul> : <p>No assessment for this file was recorded.</p>}</details>
  </div>;
}

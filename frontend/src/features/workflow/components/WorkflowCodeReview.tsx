import { ChevronRight, Code2, FileCode2, Files } from "lucide-react";
import type { FileChange, WorkflowRun, WorkflowTask } from "../api/workflowApi";
import { diffCounts, parseUnifiedDiff } from "../utils/unifiedDiff";

type Entry = { task: WorkflowTask; file: FileChange };
const entriesFor = (run: WorkflowRun): Entry[] => run.tasks.flatMap((task) =>
  (task.code_change?.files ?? []).map((file) => ({ task, file })));
const totalsFor = (entries: Entry[]) => entries.reduce((totals, { file }) => {
  const counts = diffCounts(file.patch);
  totals.added += counts.added;
  totals.removed += counts.removed;
  totals[file.action] += 1;
  return totals;
}, { added: 0, removed: 0, create: 0, modify: 0, delete: 0 });

export function ChangesView({ run, onDiff }: { run: WorkflowRun; onDiff: (task: WorkflowTask, file: FileChange) => void }) {
  const entries = entriesFor(run);
  if (!entries.length) return <section className="workflow-empty-panel"><Code2 size={30} /><h2>No code proposal yet</h2><p>Validated file changes will appear after a Coding Agent task succeeds. This run has no saved code diff.</p></section>;
  const totals = totalsFor(entries);
  return <div className="workflow-review">
    <header className="workflow-review__hero"><div className="workflow-panel__icon"><Code2 size={26} /></div><div><span className="workflow-kicker">Saved coding proposals</span><h2>Review code changes</h2><p>{entries.length} changed {entries.length === 1 ? "file" : "files"} across {new Set(entries.map(({ task }) => task.id)).size} coding tasks. Publication is tracked separately.</p></div></header>
    <div className="workflow-review__stats" aria-label="Change totals"><div><strong>{entries.length}</strong><span>Files</span></div><div><strong>{totals.create}</strong><span>Created</span></div><div><strong>{totals.modify}</strong><span>Modified</span></div><div><strong>{totals.delete}</strong><span>Deleted</span></div><div className="is-added"><strong>+{totals.added}</strong><span>Lines added</span></div><div className="is-removed"><strong>−{totals.removed}</strong><span>Lines removed</span></div></div>
    <section className="workflow-panel workflow-review__files"><div className="workflow-panel__heading"><div><Files size={20} /><span><strong>Proposed files</strong><small>Choose a file to inspect the saved unified diff</small></span></div></div>
      {entries.map(({ task, file }) => { const counts = diffCounts(file.patch); return <button className="workflow-review__file" type="button" key={`${task.id}:${file.path}`} onClick={() => onDiff(task, file)}><FileCode2 size={20} /><span><strong>{file.path}</strong><small>{task.id} · {file.explanation || "No explanation recorded"}</small></span><b className={`workflow-review__action is-${file.action}`}>{file.action}</b><em>+{counts.added} / −{counts.removed}</em><ChevronRight size={18} /></button>; })}
    </section>
    <p className="workflow-review__note">Line totals come from saved patches. Tests and publication are separate steps; no validation result is implied here.</p>
  </div>;
}

export function DiffView({ run, task: selectedTask, file, onSelect }: { run: WorkflowRun; task: WorkflowTask | null; file: FileChange | null; onSelect: (task: WorkflowTask, file: FileChange) => void }) {
  const entries = entriesFor(run);
  const task = entries.find((entry) => entry.file === file)?.task ?? selectedTask;
  if (!task || !file) return <section className="workflow-empty-panel"><Code2 size={30} /><h2>No diff selected</h2><p>Choose a saved proposed file from Code Changes.</p></section>;
  const lines = parseUnifiedDiff(file.patch);
  const counts = diffCounts(file.patch);
  return <div className="workflow-review workflow-review--diff">
    <header className="workflow-review__hero"><div className="workflow-panel__icon"><Code2 size={26} /></div><div><span className="workflow-kicker">Reviewing {task.id} · {file.action}</span><h2>Unified diff</h2><p>{task.verification?.patch === "validated" ? "Patch validated against fetched source. Implementation acceptance still requires review." : "Historical saved patch. Trusted baseline validation was not recorded; this view does not establish implementation correctness."}</p></div></header>
    <div className="workflow-diff-layout">
      <nav className="workflow-diff-files" aria-label="Proposed changed files"><div><Files size={18} /><strong>Files ({entries.length})</strong></div>{entries.map((entry) => { const selected = entry.task.id === task.id && entry.file.path === file.path; const counts = diffCounts(entry.file.patch); return <button type="button" aria-current={selected ? "true" : undefined} className={selected ? "is-active" : ""} key={`${entry.task.id}:${entry.file.path}`} onClick={() => onSelect(entry.task, entry.file)}><FileCode2 size={17} /><span>{entry.file.path}<small>{entry.file.action} · +{counts.added} / −{counts.removed}</small></span></button>; })}</nav>
      <section className="workflow-panel workflow-diff-main"><div className="workflow-diff-header"><div><strong>{file.path}</strong><span>{file.explanation || "No explanation recorded"}</span></div><span className={`workflow-review__action is-${file.action}`}>{file.action}</span></div><div className="workflow-diff__toolbar"><span>Unified view</span><strong className="is-added">+{counts.added}</strong><strong className="is-removed">−{counts.removed}</strong></div>
        {lines.length ? <div className="workflow-diff" role="table" aria-label={`Unified diff for ${file.path}`}>{lines.map((line, index) => <div role="row" className={`workflow-diff__row workflow-diff__${line.kind}`} key={`${index}:${line.text}`}><span role="cell" className="workflow-diff__number" aria-label={line.oldNumber === null ? "No old line" : `Old line ${line.oldNumber}`}>{line.oldNumber ?? ""}</span><span role="cell" className="workflow-diff__number" aria-label={line.newNumber === null ? "No new line" : `New line ${line.newNumber}`}>{line.newNumber ?? ""}</span><code role="cell">{line.text || " "}</code></div>)}</div> : <p className="workflow-review__missing">No validated patch was saved for this file. The proposed content is not substituted for a diff.</p>}
      </section>
    </div><p className="workflow-review__note">Green lines add content, red lines remove content, and plain lines show unchanged context. Old and new line numbers are shown separately.</p>
    <section className="workflow-panel"><h3>AI requirement assessment · awaiting human review</h3><p>Patch validation and these AI explanations do not prove requirement completion or test success.</p>{task.code_change?.requirement_evidence?.length ? <ul>{task.code_change.requirement_evidence.filter((item) => item.paths.includes(file.path)).map((item, index) => <li key={index}><strong>{item.requirement}</strong><p>{item.explanation}</p></li>)}</ul> : <p>This historical proposal has no recorded requirement assessment.</p>}</section>
  </div>;
}

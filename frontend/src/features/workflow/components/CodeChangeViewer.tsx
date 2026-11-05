import React from "react";
import { GitBranch, ShieldAlert, FileCode2 } from "lucide-react";
import type { CodeChange, WorkflowBranch } from "../api/workflowApi";
import "../styles/codeChange.css";

interface CodeChangeViewerProps {
  change: CodeChange;
  branch?: WorkflowBranch | null;
  taskId: string;
}

export const CodeChangeViewer: React.FC<CodeChangeViewerProps> = ({ change, branch, taskId }) => {
  const branchIsRemote = branch?.status === "created_remote" || branch?.status === "existing_remote";
  const branchIsProposed = branch?.status === "proposed_local" || branch?.status === "proposed";
  const renderDiffLines = (diffText: string | null | undefined) => {
    if (!diffText || !diffText.trim()) {
      return <div className="diff-line diff-line--ctx">(No diff available)</div>;
    }

    const lines = diffText.split("\n");
    return lines.map((line, idx) => {
      let className = "diff-line diff-line--ctx";
      if (line.startsWith("---") || line.startsWith("+++") || line.startsWith("@@")) {
        className = "diff-line diff-line--header";
      } else if (line.startsWith("+")) {
        className = "diff-line diff-line--add";
      } else if (line.startsWith("-")) {
        className = "diff-line diff-line--del";
      }

      return (
        <span key={idx} className={className}>
          {line || " "}
        </span>
      );
    });
  };

  return (
    <div className={`code-change-viewer${change.files.length > 1 ? " code-change-viewer--with-nav" : ""}`} aria-label="Generated Code Changes">
      <div className="code-change-banner">
        <div className="code-change-branch">
          <GitBranch size={14} aria-hidden="true" />
          <span>
            {branchIsRemote
              ? `Remote branch: ${branch.name}`
              : branchIsProposed
                ? `Proposed publication branch: ${branch.name}`
              : branch
                ? `Saved branch name: ${branch.name}`
                : "Remote branch unavailable"}
          </span>
        </div>
        <div className="code-change-notice">
          <ShieldAlert size={14} aria-hidden="true" />
          <span>
            {branchIsRemote
              ? `${branch.status.replace("_", " ")} · proposal only · not committed`
              : branchIsProposed
                ? "Local proposal metadata · remote branch not created"
              : "Historical branch record · remote status unverified"}
          </span>
        </div>
      </div>

      <div className="code-change-summary">
        <strong>Coding Agent Summary: </strong>
        <span>{change.summary}</span>
        {change.risk_notes && (
          <div className="code-change-risk">
            Risk: {change.risk_notes}
          </div>
        )}
      </div>

      {change.files.length > 1 && (
        <nav className="code-change-file-nav" aria-label="Changed files">
          <strong>Changed files ({change.files.length})</strong>
          {change.files.map((file, index) => <a key={`${file.path}:${index}`} href={`#changed-file-${taskId}-${index}`}>{file.path}</a>)}
        </nav>
      )}

      <div className="code-change-files">
        {change.files.map((file, index) => (
          <div key={file.path} id={`changed-file-${taskId}-${index}`} className="code-change-file-block">
            <div className="code-change-file-header">
              <span className="code-change-file-path">
                <FileCode2 size={13} aria-hidden="true" />
                {file.path}
              </span>
              <span className={`code-change-file-action code-change-file-action--${file.action}`}>
                {file.action}
              </span>
              <span className="code-change-file-counts">
                +{(file.patch ?? "").split("\n").filter((line) => line.startsWith("+") && !line.startsWith("+++")).length}
                {" / "}
                -{(file.patch ?? "").split("\n").filter((line) => line.startsWith("-") && !line.startsWith("---")).length}
              </span>
            </div>

            {file.explanation && (
              <div className="code-change-file-desc">{file.explanation}</div>
            )}

            <pre className="code-change-diff">
              <code>{renderDiffLines(file.patch || file.new_content)}</code>
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
};

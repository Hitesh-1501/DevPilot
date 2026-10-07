import React from "react";
import { GitBranch, ShieldAlert, FileCode2 } from "lucide-react";
import type { CodeChange } from "../api/workflowApi";
import "../styles/codeChange.css";

interface CodeChangeViewerProps {
  change: CodeChange;
  branchName?: string | null;
}

export const CodeChangeViewer: React.FC<CodeChangeViewerProps> = ({ change, branchName }) => {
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
    <div className="code-change-viewer" aria-label="Generated Code Changes">
      <div className="code-change-banner">
        <div className="code-change-branch">
          <GitBranch size={14} aria-hidden="true" />
          <span>Branch: {branchName || "devpilot/isolated-workspace"}</span>
        </div>
        <div className="code-change-notice">
          <ShieldAlert size={14} aria-hidden="true" />
          <span>Isolated branch preview · Not merged</span>
        </div>
      </div>

      <div className="code-change-summary">
        <strong>Coding Agent Summary: </strong>
        <span>{change.summary}</span>
        {change.risk_notes && (
          <div style={{ marginTop: "4px", fontSize: "11.5px", color: "var(--text-muted)" }}>
            *Note: {change.risk_notes}*
          </div>
        )}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
        {change.files.map((file) => (
          <div key={file.path} className="code-change-file-block">
            <div className="code-change-file-header">
              <span className="code-change-file-path">
                <FileCode2 size={13} aria-hidden="true" />
                {file.path}
              </span>
              <span className={`code-change-file-action code-change-file-action--${file.action}`}>
                {file.action}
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

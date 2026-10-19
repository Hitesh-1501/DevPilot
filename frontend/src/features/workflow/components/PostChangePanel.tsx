import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ClipboardCheck, FileText, MinusCircle, ShieldCheck, XCircle } from "lucide-react";

import type { PostChangeResult } from "../api/workflowApi";

export type PostChangeFocus = "all" | "impact" | "testing" | "review" | "documentation";

const PANEL_TITLES: Record<PostChangeFocus, string> = {
  all: "Post-change validation",
  impact: "Impact Analysis",
  testing: "Testing Agent",
  review: "Review Agent",
  documentation: "Documentation Agent",
};

export function PostChangePanel({ result, focus = "all" }: { result: PostChangeResult; focus?: PostChangeFocus }) {
  const { impact, testing, review, documentation } = result;
  const [title, setTitle] = useState(documentation?.pr_title ?? "");
  const [description, setDescription] = useState(documentation?.pr_description ?? "");
  const [changelog, setChangelog] = useState(documentation?.changelog ?? "");

  useEffect(() => {
    setTitle(documentation?.pr_title ?? "");
    setDescription(documentation?.pr_description ?? "");
    setChangelog(documentation?.changelog ?? "");
  }, [documentation]);
  return (
    <section className="workflow-card post-change" aria-labelledby="post-change-heading">
      <div className="workflow-card__heading">
        <h2 id="post-change-heading">{PANEL_TITLES[focus]}</h2>
        <span className={`post-change__status post-change__status--${result.status}`}>
          {result.status}
        </span>
      </div>

      {result.error && <div className="workflow-note"><AlertTriangle size={16} />{result.error}</div>}

      {(focus === "all" || focus === "impact") && impact && (
        <div className="post-change__section">
          <h3><ClipboardCheck size={15} /> Impact analysis</h3>
          <p>Modified modules: {impact.modified_modules.length ? impact.modified_modules.join(", ") : "None"}</p>
          <p><strong>Risk:</strong> {impact.risk_level ?? "unavailable"} — {impact.risk_rationale ?? "Historical result has no structured risk rationale."}</p>
          <p><strong>Compatibility:</strong> {impact.compatibility_assessment ?? "Unavailable for this historical result."}</p>
          {impact.affected_components.length > 0 && (
            <ul>{impact.affected_components.map((item) => (
              <li key={`${item.changed_path}:${item.evidence_path}`}>
                <strong>{item.component}</strong> — {item.changed_path} relates to {item.evidence_path}: {item.relationship}
              </li>
            ))}</ul>
          )}
          {impact.dependency_changes.length > 0 ? (
            <ul>{impact.dependency_changes.map((item) => (
              <li key={`${item.manifest}:${item.dependency}`}>
                <strong>{item.dependency}</strong> {item.action} in {item.manifest}
                {item.before ? ` (${item.before}` : ""}{item.before && item.after ? " → " : ""}{item.after ? `${item.after})` : item.before ? ")" : ""}
              </li>
            ))}</ul>
          ) : <p>No dependency manifest changes were derived from the validated patch.</p>}
          {(impact.unsupported_manifests?.length ?? 0) > 0 && <p className="post-change__caution">Unsupported manifests: {impact.unsupported_manifests?.join(", ")}</p>}
          <h3>Regression recommendations</h3>
          <ul>{(impact.regression_recommendations ?? ["Unavailable for this historical result."]).map((item) => <li key={item}>{item}</li>)}</ul>
          <h3>Evidence provenance</h3>
          <ul>{(impact.evidence ?? []).map((item, index) => <li key={`${item.source}:${index}`}><strong>{item.source.replaceAll("_", " ")}</strong> — {item.fact} ({item.paths.join(", ")})</li>)}</ul>
          {impact.warnings.map((warning) => <p className="post-change__caution" key={warning}>{warning}</p>)}
        </div>
      )}

      {(focus === "all" || focus === "testing") && testing && (
        <div className="post-change__section">
          <h3>{testing.status === "passed" ? <CheckCircle2 size={15} /> : testing.status === "failed" ? <XCircle size={15} /> : <MinusCircle size={15} />} Testing Agent</h3>
          <p><strong>Status:</strong> <span className={`testing-status testing-status--${testing.status}`}>{testing.status.replaceAll("_", " ")}</span></p>
          <p>{testing.summary}</p>
          {testing.status === "not_run" && <p className="workflow-muted">No executable test result is available for this proposal. Review the reason and recommendations below before publication.</p>}
          <p><strong>Coverage:</strong> {testing.coverage_percent === null ? "Unavailable" : `${testing.coverage_percent}% (${testing.coverage_tool})`}</p>
          <p><strong>Regression check:</strong> {testing.regression_status.replace("_", " ")}</p>
          <p className="post-change__caution">{testing.execution_environment}</p>
          {testing.commands.length > 0 && <div><strong>Executed commands</strong><ul>{testing.commands.map((command, index) => <li key={`${command.command}:${index}`}><code>{command.command}</code> — {command.status}, exit {command.exit_code ?? "none"}, {command.duration_ms} ms{command.output ? <pre>{command.output}</pre> : null}</li>)}</ul></div>}
          {testing.recommended_tests.length > 0 && <ul>{testing.recommended_tests.map((test) => <li key={test}>{test}</li>)}</ul>}
        </div>
      )}

      {(focus === "all" || focus === "review") && review && (
        <div className="post-change__section">
          <h3><ShieldCheck size={15} /> Review Agent</h3>
          <p>{review.summary}</p>
          <p><strong>Maintainability assessment:</strong> {review.maintainability_score}/10 — {review.maintainability_rationale}</p>
          <p className="post-change__caution">Mode: {review.analysis_mode}; model: {review.model_used}. {review.limitations.join(" ")}</p>
          {review.findings.length === 0 ? <p>No evidence-linked findings were returned.</p> : (
            <ul>{review.findings.map((finding, index) => (
              <li key={`${finding.path}:${finding.title}:${index}`}>
                <strong>[{finding.severity}] {finding.title}</strong> — {finding.path}: {finding.description} Recommendation: {finding.recommendation}
              </li>
            ))}</ul>
          )}
        </div>
      )}

      {(focus === "all" || focus === "documentation") && documentation && (
        <div className="post-change__section">
          <h3><FileText size={15} /> Documentation preview</h3>
          <p className="post-change__caution">Preview only — nothing has been committed, pushed, or published.</p>
          <label>Suggested PR title<input value={title} onChange={(event) => setTitle(event.target.value)} /></label>
          <label>Suggested PR description<textarea rows={12} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
          <label>Changelog<textarea rows={4} value={changelog} onChange={(event) => setChangelog(event.target.value)} /></label>
        </div>
      )}
    </section>
  );
}

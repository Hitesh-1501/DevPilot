import { useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, Boxes, CheckCircle2, ClipboardCheck, Clock3, FileCheck2, FileCode2, FileText, GitCompareArrows, Layers3, LockKeyhole, MinusCircle, ShieldCheck, Target, Terminal, XCircle } from "lucide-react";

import type { PostChangeResult } from "../api/workflowApi";

export type PostChangeFocus = "all" | "impact" | "testing" | "review" | "documentation";

const PANEL_TITLES: Record<PostChangeFocus, string> = {
  all: "Post-change validation",
  impact: "Impact Analysis",
  testing: "Testing Agent",
  review: "Review Agent",
  documentation: "Documentation Agent",
};

type ImpactResult = NonNullable<PostChangeResult["impact"]>;

function ImpactAnalysisResult({ impact, onNext }: { impact: ImpactResult; onNext?: () => void }) {
  const changedFiles = impact.changed_files ?? Array.from(new Set((impact.evidence ?? []).filter((item) => item.source === "validated_change").flatMap((item) => item.paths)));
  return <div className="impact-workspace">
    <div className="impact-workspace__grid">
      <section className="workflow-panel impact-card impact-card--summary"><header><span><ClipboardCheck size={19} /></span><div><h3>Impact summary</h3><p>Repository-backed scope derived from the validated proposal.</p></div></header><div className="impact-summary-facts"><div><strong>{changedFiles.length}</strong><span>Changed files</span></div><div><strong>{impact.affected_components.length}</strong><span>Cross-file relationships</span></div><div><strong>{impact.modified_modules.length}</strong><span>Modules recorded</span></div></div><p>{impact.compatibility_assessment ?? "No structured compatibility assessment was saved."}</p></section>
      <section className={`workflow-panel impact-card impact-card--risk is-${impact.risk_level ?? "unknown"}`}><header><span><AlertTriangle size={19} /></span><div><h3>Risk assessment</h3><p>Saved post-change evaluation</p></div><b>{impact.risk_level ? `${impact.risk_level} risk` : "Unavailable"}</b></header><div className="impact-risk-scale" aria-hidden="true"><i /><i /><i /></div><p>{impact.risk_rationale ?? "This historical result has no structured risk rationale."}</p></section>
      <section className="workflow-panel impact-card impact-card--files"><header><span><FileCode2 size={19} /></span><div><h3>Changed-file evidence</h3><p>Every path comes from a validated saved proposal.</p></div></header>{changedFiles.length ? <ul>{changedFiles.map((path) => <li key={path}><span className="impact-file-icon"><FileCode2 size={15} /></span><span><code>{path}</code><small>Validated proposal file</small></span></li>)}</ul> : <div className="impact-card__empty">No validated changed paths were recorded.</div>}<h4 className="impact-card__subheading">Verified cross-file relationships</h4>{impact.affected_components.length ? <ul>{impact.affected_components.map((item, index) => <li key={`${item.changed_path}:${item.evidence_path}:${index}`}><span className="impact-file-icon"><GitCompareArrows size={15} /></span><span><code>{item.changed_path}</code><small><strong>{item.component}</strong> · {item.relationship}</small><small>Evidence: <code>{item.evidence_path}</code></small></span></li>)}</ul> : <div className="impact-card__empty">No repository-verified cross-file relationship matched these changed paths. This does not mean the proposal contained no changed files.</div>}</section>
      <section className="workflow-panel impact-card impact-card--regression"><header><span><Target size={19} /></span><div><h3>Regression areas to watch</h3><p>Recommendations saved by Impact Analysis.</p></div></header>{impact.regression_recommendations?.length ? <ul>{impact.regression_recommendations.map((item) => <li key={item}><i /><span>{item}</span></li>)}</ul> : <div className="impact-card__empty">No regression recommendations were recorded.</div>}</section>
      <section className="workflow-panel impact-card impact-card--evidence"><header><span><GitCompareArrows size={19} /></span><div><h3>Dependencies and provenance</h3><p>Manifest changes and facts supporting this analysis.</p></div></header><div className="impact-evidence-columns"><div><strong>Dependency changes</strong>{impact.dependency_changes.length ? <ul>{impact.dependency_changes.map((item) => <li key={`${item.manifest}:${item.dependency}`}><code>{item.manifest}</code><span>{item.dependency} · {item.action}{item.before || item.after ? ` · ${item.before ?? "none"} → ${item.after ?? "none"}` : ""}</span></li>)}</ul> : <p>No dependency manifest changes were derived.</p>}</div><div><strong>Evidence facts</strong>{impact.evidence?.length ? <ul>{impact.evidence.map((item, index) => <li key={`${item.source}:${index}`}><span>{item.fact}</span><small>{item.source.replaceAll("_", " ")} · {item.paths.join(", ")}</small></li>)}</ul> : <p>No structured evidence facts were saved for this historical result.</p>}</div></div>{impact.warnings.map((warning) => <div className="workflow-note" key={warning}><AlertTriangle size={15} />{warning}</div>)}</section>
    </div>
    <section className="workflow-panel impact-handoff"><span><Boxes size={20} /></span><div><h3>Impact analysis complete</h3><p>The saved impact result is available to Testing, Review and Documentation. Opening the next stage does not execute it.</p></div>{onNext && <button type="button" className="workflow-button workflow-button--primary" onClick={onNext}>Open Testing Agent <ArrowRight size={15} /></button>}</section>
  </div>;
}

function TestingAgentResult({ testing }: { testing: NonNullable<PostChangeResult["testing"]> }) {
  const statusIcon = testing.status === "passed" ? <CheckCircle2 size={20} /> : testing.status === "failed" ? <XCircle size={20} /> : <MinusCircle size={20} />;
  const passed = testing.commands.reduce((total, command) => total + (command.passed_count ?? 0), 0);
  const failed = testing.commands.reduce((total, command) => total + (command.failed_count ?? 0), 0);
  const skipped = testing.commands.reduce((total, command) => total + (command.skipped_count ?? 0), 0);
  const passedReported = testing.commands.some((command) => command.passed_count !== null && command.passed_count !== undefined);
  const failedReported = testing.commands.some((command) => command.failed_count !== null && command.failed_count !== undefined);
  const skippedReported = testing.commands.some((command) => command.skipped_count !== null && command.skipped_count !== undefined);
  const duration = testing.commands.reduce((total, command) => total + command.duration_ms, 0);
  const verified = testing.proposal_verification ?? "not_run";
  const available = testing.execution_availability ?? (testing.commands.length ? "available" : "unavailable");
  const compileStatus = testing.compile_phase?.status ?? "not run";
  const testStatus = testing.test_phase?.status ?? "not run";
  return <div className="testing-workspace">
    <section className={`workflow-panel testing-hero is-${testing.status}`}>
      <header><span className={`agent-result__icon is-${testing.status}`}>{statusIcon}</span><div><span className="workflow-kicker">Persisted test evidence</span><h3>{testing.status === "not_run" ? "Execution not completed" : `Proposed-code checks ${testing.status}`}</h3><p>{testing.summary}</p></div><span className={`testing-status testing-status--${testing.status}`}>{testing.status.replaceAll("_", " ")}</span></header>
      <div className="testing-hero__facts"><div><LockKeyhole size={16} /><span><small>Runner availability</small><strong>{available}</strong></span></div><div><FileCheck2 size={16} /><span><small>Proposed-code verification</small><strong>{verified.replaceAll("_", " ")}</strong></span></div><div><Terminal size={16} /><span><small>Executed commands</small><strong>{testing.commands.length}</strong></span></div><div><Clock3 size={16} /><span><small>Total duration</small><strong>{testing.commands.length ? `${duration} ms` : "Not available"}</strong></span></div></div>
    </section>
      {testing.language_results?.length ? <section className="workflow-panel testing-languages" aria-labelledby="testing-language-heading"><header><Layers3 size={19} /><div><h3 id="testing-language-heading">Language verification</h3><p>Independent server-owned profiles; one passing language never hides another language's failure or unavailable checks.</p></div></header><div className="testing-languages__grid">{testing.language_results.map((result) => <article key={`${result.language}:${result.runtime_profile_id ?? "unsupported"}`} className={`testing-language is-${result.status}`}><div className="testing-language__heading"><div><strong>{result.language}</strong><small>{result.runtime_profile_id ? `${result.runtime_profile_id} v${result.runtime_profile_version ?? "?"}${result.toolchain ? ` · ${result.toolchain}` : ""}` : "Unsupported"}</small></div><span className={`testing-status testing-status--${result.status}`}>{result.status.replaceAll("_", " ")}</span></div><p>{result.summary}</p><dl><div><dt>Compile / type check</dt><dd>{result.compile_status.replaceAll("_", " ")}</dd></div><div><dt>Automated tests</dt><dd>{result.test_status.replaceAll("_", " ")}</dd></div><div><dt>Reason</dt><dd>{result.reason_code.replaceAll("_", " ")}</dd></div></dl><small className="testing-language__files">{result.detected_files.length} verified file{result.detected_files.length === 1 ? "" : "s"}{result.config_files.length ? ` · ${result.config_files.join(", ")}` : ""}</small>{result.limitations.map((item) => <div className="workflow-note" key={item}><AlertTriangle size={14} />{item}</div>)}</article>)}</div></section> : null}
    <div className="testing-workspace__grid">
      <section className="workflow-panel testing-card testing-card--binding"><header><FileCheck2 size={19} /><div><h3>Proposed-code workspace</h3><p>Binding and file evidence saved before isolated execution.</p></div></header><dl><div><dt>Source revision</dt><dd><code>{testing.source_revision ?? "Not recorded"}</code></dd></div><div><dt>Workspace digest</dt><dd><code>{testing.workspace_digest ?? "Not recorded"}</code></dd></div><div><dt>Runtime profile</dt><dd>{testing.runtime_profile_id ? `${testing.runtime_profile_id} v${testing.runtime_profile_version ?? "?"}` : "Legacy / not recorded"}</dd></div><div><dt>Image identity</dt><dd><code>{testing.verified_image_digest ?? "Not recorded"}</code></dd></div></dl>{testing.verified_files?.length ? <ul>{testing.verified_files.map((path) => <li key={path}><FileCode2 size={14} /><code>{path}</code></li>)}</ul> : <div className="agent-result__empty">No verified proposed-code file list was saved for this result.</div>}</section>
      <section className="workflow-panel testing-card testing-card--results"><header><ClipboardCheck size={19} /><div><h3>Measured results</h3><p>Validation and automated-test phases are recorded independently.</p></div></header><div className="testing-counts"><div><strong>{passedReported ? passed : "—"}</strong><span>Passed</span></div><div><strong>{failedReported ? failed : "—"}</strong><span>Failed</span></div><div><strong>{skippedReported ? skipped : "—"}</strong><span>Skipped</span></div></div><p><strong>Compile / type check:</strong> {compileStatus.replaceAll("_", " ")}</p><p><strong>Automated tests:</strong> {testStatus.replaceAll("_", " ")}</p><p><strong>Regression:</strong> {testing.regression_status.replaceAll("_", " ")}</p><p><strong>Coverage:</strong> {testing.coverage_percent === null ? "Not measured" : `${testing.coverage_percent}%${testing.coverage_tool ? ` · ${testing.coverage_tool}` : ""}`}</p></section>
      <section className="workflow-panel testing-card testing-card--commands"><header><Terminal size={19} /><div><h3>Executed checks</h3><p>Server-selected allowlisted commands and bounded logs.</p></div></header><div className="agent-result__environment">{testing.execution_environment}</div>{testing.runner_unavailable_reason && <div className="workflow-note"><AlertTriangle size={15} />{testing.runner_unavailable_reason}</div>}{testing.commands.length ? <ul className="agent-result__commands">{testing.commands.map((command, index) => <li key={`${command.command}:${index}`}><div><code>{command.command}</code><span className={`testing-status testing-status--${command.status}`}>{command.status.replaceAll("_", " ")}</span></div><small>{command.phase ? `${command.phase} · ` : ""}Exit {command.exit_code ?? "none"} · {command.duration_ms} ms{command.passed_count !== null && command.passed_count !== undefined ? ` · ${command.passed_count} passed` : ""}{command.failed_count ? ` · ${command.failed_count} failed` : ""}{command.skipped_count ? ` · ${command.skipped_count} skipped` : ""}{command.output_truncated ? ` · output truncated from ${command.output_bytes ?? "unknown"} bytes` : ""}</small>{command.selected_files?.length ? <small>Selected tests: {command.selected_files.join(", ")}</small> : null}{command.cleanup_attempted && <small>Cleanup: {command.cleanup_succeeded ? "confirmed" : "not confirmed"}{command.cleanup_error ? ` · ${command.cleanup_error}` : ""}</small>}{command.output && <pre tabIndex={0}>{command.output}</pre>}</li>)}</ul> : <div className="agent-result__empty">No command was executed. Recommendations below remain suggestions, not test evidence.</div>}</section>
      <section className="workflow-panel testing-card testing-card--recommendations"><header><Target size={19} /><div><h3>Recommended verification</h3><p>Suggested checks are visually separate from executed evidence.</p></div></header>{testing.recommended_tests.length ? <ol className="agent-result__recommendations">{testing.recommended_tests.map((test, index) => <li key={test}><span>{index + 1}</span><p>{test}</p></li>)}</ol> : <div className="agent-result__empty">No test recommendations were saved.</div>}{testing.limitations?.map((limitation) => <div className="workflow-note" key={limitation}><AlertTriangle size={15} />{limitation}</div>)}</section>
    </div>
    <section className={`workflow-panel testing-next is-${testing.status}`}><ShieldCheck size={19} /><div><strong>Next permitted action</strong><p>{testing.status === "failed" ? "Repair the saved proposal or failing test evidence before publication." : testing.status === "not_run" ? "Configure an approved isolated runner or explicitly acknowledge the unavailable execution evidence during publication review." : "Review the measured evidence and continue to the Review Agent."}</p></div></section>
  </div>;
}

function ReviewAgentResult({ review }: { review: NonNullable<PostChangeResult["review"]> }) {
  return <div className="agent-result agent-result--review">
    <section className="workflow-panel agent-result__summary"><header><span className="agent-result__icon is-passed"><ShieldCheck size={20} /></span><div><span className="workflow-kicker">Persisted review evidence</span><h3>Review summary</h3><p>{review.summary}</p></div><span className="agent-result__score"><strong>{review.maintainability_score}</strong>/10<small>Maintainability</small></span></header><p className="agent-result__rationale">{review.maintainability_rationale}</p></section>
    <section className="workflow-panel agent-result__panel agent-result__panel--wide"><header><ClipboardCheck size={19} /><div><h3>Evidence-linked findings</h3><p>{review.findings.length} saved finding{review.findings.length === 1 ? "" : "s"}; every path is validated against the proposal.</p></div></header>{review.findings.length ? <ul className="review-findings">{review.findings.map((finding, index) => <li key={`${finding.path}:${finding.title}:${index}`}><div><span className={`review-severity is-${finding.severity}`}>{finding.severity}</span><span>{finding.category}</span></div><h4>{finding.title}</h4><code>{finding.path}</code><p>{finding.description}</p><strong>Recommendation</strong><p>{finding.recommendation}</p></li>)}</ul> : <div className="agent-result__empty">The saved review returned no evidence-linked findings.</div>}</section>
    <section className="workflow-panel agent-result__provenance"><ShieldCheck size={18} /><div><strong>{review.analysis_mode === "ai" ? "AI review" : "Deterministic mock review"}</strong><p>Model: {review.model_used}. {review.limitations.join(" ")}</p></div></section>
  </div>;
}

function DocumentationAgentResult({ title, description, changelog, setTitle, setDescription, setChangelog }: { title: string; description: string; changelog: string; setTitle: (value: string) => void; setDescription: (value: string) => void; setChangelog: (value: string) => void }) {
  return <div className="agent-result agent-result--documentation">
    <section className="workflow-panel documentation-preview__notice"><FileText size={20} /><div><span className="workflow-kicker">Saved documentation draft</span><h3>Publication preview</h3><p>Review and edit the saved copy. Nothing is committed, pushed or published from this screen.</p></div><span>Preview only</span></section>
    <section className="workflow-panel documentation-preview__editor"><label><span>Suggested PR title</span><input value={title} onChange={(event) => setTitle(event.target.value)} /></label><label><span>Suggested PR description</span><textarea rows={12} value={description} onChange={(event) => setDescription(event.target.value)} /></label></section>
    <section className="workflow-panel documentation-preview__editor"><label><span>Changelog</span><textarea rows={8} value={changelog} onChange={(event) => setChangelog(event.target.value)} /></label><div className="documentation-preview__boundary"><ShieldCheck size={18} /><span><strong>Human approval remains required</strong><small>This preview becomes publication input only after the separate review and approval steps.</small></span></div></section>
  </div>;
}

export function PostChangePanel({ result, focus = "all", onNext }: { result: PostChangeResult; focus?: PostChangeFocus; onNext?: () => void }) {
  const { impact, testing, review, documentation } = result;
  const [title, setTitle] = useState(documentation?.pr_title ?? "");
  const [description, setDescription] = useState(documentation?.pr_description ?? "");
  const [changelog, setChangelog] = useState(documentation?.changelog ?? "");

  useEffect(() => {
    setTitle(documentation?.pr_title ?? "");
    setDescription(documentation?.pr_description ?? "");
    setChangelog(documentation?.changelog ?? "");
  }, [documentation]);
  if (focus === "impact" && impact) return <ImpactAnalysisResult impact={impact} onNext={onNext} />;
  if (focus === "testing" && testing) return <TestingAgentResult testing={testing} />;
  if (focus === "review" && review) return <ReviewAgentResult review={review} />;
  if (focus === "documentation" && documentation) return <DocumentationAgentResult title={title} description={description} changelog={changelog} setTitle={setTitle} setDescription={setDescription} setChangelog={setChangelog} />;
  return (
    <section className={`workflow-card post-change post-change--${focus}`} aria-labelledby="post-change-heading">
      <div className="workflow-card__heading">
        <div><span className="workflow-kicker">Persisted agent result</span><h2 id="post-change-heading">{PANEL_TITLES[focus]}</h2></div>
        <span className={`post-change__status post-change__status--${result.status}`}>
          {result.status}
        </span>
      </div>

      {result.error && <div className="workflow-note"><AlertTriangle size={16} />{result.error}</div>}

      {(focus === "all" || focus === "impact") && impact && (
        <div className="post-change__section post-change__impact-grid">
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
        <div className="post-change__section post-change__testing-grid">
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
        <div className="post-change__section post-change__review-grid">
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
        <div className="post-change__section post-change__documentation-grid">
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

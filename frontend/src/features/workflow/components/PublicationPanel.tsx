import { useEffect, useRef, useState } from "react";
import { AlertTriangle, ArrowRight, CheckCircle2, ExternalLink, FileCheck2, GitPullRequest, RefreshCw, Save, Send, ShieldCheck } from "lucide-react";

import type { PostChangeResult, PublicationLifecycle } from "../api/workflowApi";
import { usePublicationActions } from "../hooks/useWorkflows";
import { getPublicationErrorMessage, getSavedPublicationRecovery } from "../utils/publicationError";
import { ConfirmDialog } from "../../onboarding/components/ConfirmDialog";
import { AIWorkingState } from "../../../components/AIWorkingState";

interface Props {
  runId: string;
  generated: PostChangeResult;
  lifecycle: PublicationLifecycle;
  mode?: "documentation" | "publication";
  onOpenPublication?: () => void;
  onComplete?: () => void;
}

type PublicationProgressState = "completed" | "running" | "ready" | "pending" | "blocked" | "failed";

interface PublicationProgressStep {
  label: string;
  detail: string;
  state: PublicationProgressState;
}

const mutationError = (actions: ReturnType<typeof usePublicationActions>) => {
  const failed = [actions.review, actions.documentation, actions.prepare, actions.approve, actions.publish, actions.reconcile]
    .find((action) => action.isError);
  return failed
    ? getPublicationErrorMessage(failed.error, "The request failed. Refresh the workflow and review the prerequisites before retrying.")
    : null;
};

export function PublicationPanel({ runId, generated, lifecycle, mode = "publication", onOpenPublication, onComplete }: Props) {
  const actions = usePublicationActions(runId);
  const draft = lifecycle.documentation;
  const publication = lifecycle.publication;
  const generatedDocs = generated.documentation;
  const [decision, setDecision] = useState<"approved" | "changes_requested" | "rejected">(
    lifecycle.review?.decision ?? "approved",
  );
  const [rationale, setRationale] = useState(lifecycle.review?.rationale ?? "");
  const [title, setTitle] = useState(draft?.pr_title ?? generatedDocs?.pr_title ?? "");
  const [description, setDescription] = useState(draft?.pr_description ?? generatedDocs?.pr_description ?? "");
  const [changelog, setChangelog] = useState(draft?.changelog ?? generatedDocs?.changelog ?? "");
  const [implementationNotes, setImplementationNotes] = useState(draft?.implementation_notes ?? "");
  const [knownLimitations, setKnownLimitations] = useState(draft?.known_limitations ?? generated.review?.limitations.join("\n") ?? "");
  const [commitMessage, setCommitMessage] = useState(publication?.commit_message ?? generatedDocs?.pr_title ?? "");
  const [acknowledge, setAcknowledge] = useState(false);
  const [confirmation, setConfirmation] = useState("");
  const [publishDialogOpen, setPublishDialogOpen] = useState(false);

  useEffect(() => {
    if (!draft) return;
    setTitle(draft.pr_title);
    setDescription(draft.pr_description);
    setChangelog(draft.changelog);
    setImplementationNotes(draft.implementation_notes);
    setKnownLimitations(draft.known_limitations);
  }, [draft]);

  const busy = actions.review.isPending || actions.documentation.isPending || actions.prepare.isPending ||
    actions.approve.isPending || actions.publish.isPending || actions.reconcile.isPending;
  const error = mutationError(actions);
  const needsRenewedApproval = publication?.error_code === "PUBLICATION_REAPPROVAL_REQUIRED";
  const statusAllowsApproval = publication?.status === "awaiting_approval" || publication?.status === "approval_expired" || needsRenewedApproval;
  const statusAllowsPublish = publication?.status === "approved" || (publication?.status === "changes_committed" && !needsRenewedApproval);
  const statusAllowsReconciliation = publication?.status === "publishing" || publication?.status === "needs_reconciliation";
  const published = publication?.status === "pr_created";
  const previousPublicationStatus = useRef(publication?.status);
  const [newlyPublished, setNewlyPublished] = useState(false);

  useEffect(() => {
    const nextStatus = publication?.status;
    setNewlyPublished(previousPublicationStatus.current !== "pr_created" && nextStatus === "pr_created");
    previousPublicationStatus.current = nextStatus;
  }, [publication?.status]);

  const activeAction = actions.publish.isPending
    ? { heading: "Publishing approved proposal", description: "The backend is revalidating the exact approval and performing the explicit GitHub write.", detail: "Do not close this confirmation flow or submit another publication request." }
    : actions.reconcile.isPending
      ? { heading: "Reconciling remote publication", description: "Checking the saved GitHub outcome after an uncertain publication response.", detail: "This does not repeat the original publication mutation." }
      : actions.documentation.isPending
        ? { heading: "Saving documentation draft", description: "Persisting the edited PR documentation against the exact proposal version.", detail: "Nothing is published from this action." }
        : actions.review.isPending
          ? { heading: "Saving human review", description: "Binding the explicit review decision to the validated proposal.", detail: "This does not approve or publish the proposal." }
          : actions.prepare.isPending || actions.approve.isPending
            ? { heading: actions.prepare.isPending ? "Preparing publication record" : "Saving publication approval", description: "Validating the exact proposal, draft, destination and approval binding.", detail: "A separate typed confirmation remains required before any GitHub write." }
            : null;

  const approvalCompleted = Boolean(publication?.approved_at) || published || publication?.status === "changes_committed";
  const approvalBlocked = publication?.status === "approval_expired" || needsRenewedApproval;
  const publicationFailed = Boolean(publication?.error_message) && !statusAllowsReconciliation && !approvalBlocked;
  const savedRecovery = getSavedPublicationRecovery(publication?.error_code);
  const progressSteps: PublicationProgressStep[] = [
    {
      label: "Review",
      detail: actions.review.isPending ? "Saving decision" : lifecycle.review ? "Decision saved" : "Required",
      state: actions.review.isPending ? "running" : lifecycle.review ? "completed" : "ready",
    },
    {
      label: "Documentation",
      detail: actions.documentation.isPending ? "Saving draft" : draft ? `Version ${draft.version} saved` : "Pending review",
      state: actions.documentation.isPending ? "running" : draft ? "completed" : lifecycle.review ? "ready" : "pending",
    },
    {
      label: "Approval",
      detail: actions.prepare.isPending ? "Preparing record" : actions.approve.isPending ? "Saving approval" : approvalCompleted ? "Exact proposal approved" : approvalBlocked ? "Renewal required" : publication ? "Human approval required" : "Not prepared",
      state: actions.prepare.isPending || actions.approve.isPending ? "running" : approvalCompleted ? "completed" : approvalBlocked ? "blocked" : publication ? "ready" : "pending",
    },
    {
      label: "Pull request",
      detail: actions.publish.isPending ? "Publishing" : actions.reconcile.isPending ? "Reconciling" : published ? `PR #${publication?.pr_number}` : publicationFailed ? "Saved failure" : statusAllowsReconciliation ? "Reconciliation required" : "Not published",
      state: actions.publish.isPending || actions.reconcile.isPending || publication?.status === "publishing" ? "running" : published ? "completed" : publicationFailed ? "failed" : statusAllowsReconciliation ? "blocked" : "pending",
    },
  ];

  return (
    <section className={`workflow-card publication publication--${mode}`} aria-labelledby="publication-heading">
      <div className="publication__hero">
        <span className="publication__hero-icon">{mode === "documentation" ? <FileCheck2 size={25} /> : <GitPullRequest size={25} />}</span>
        <div><span className="workflow-kicker">{mode === "documentation" ? "Saved documentation" : "Human-controlled GitHub handoff"}</span>
        <h2 id="publication-heading">{mode === "documentation" ? "Prepare the review and PR draft" : published ? "Pull request created" : "Publication Agent"}</h2>
        <p>{mode === "documentation" ? "Review the generated notes and save a versioned draft for the exact proposal." : "Validate the saved review, documentation and destination before any GitHub write."}</p></div>
        <span className={`post-change__status post-change__status--${publication?.status ?? "not-ready"}`}>
          {publication?.status?.replaceAll("_", " ") ?? (lifecycle.ready ? "ready to prepare" : "prerequisites required")}
        </span>
      </div>

      {error && <div className="workflow-note"><AlertTriangle size={16} />{error}</div>}
      {activeAction && <AIWorkingState compact {...activeAction} />}

      <ol className="publication-progress" aria-label="Saved publication progress">
        {progressSteps.map((step, index) => (
          <li key={step.label} data-state={step.state} aria-current={step.state === "running" || step.state === "ready" ? "step" : undefined}>
            <span className="publication-progress__mark" aria-hidden="true">
              {step.state === "completed" ? <CheckCircle2 size={16} /> : index + 1}
            </span>
            <span className="publication-progress__copy"><strong>{step.label}</strong><small>{step.detail}</small></span>
          </li>
        ))}
      </ol>

      {mode === "documentation" && <div className="post-change__section publication__review-decision">
        <h3>Human quality decision</h3>
        <p>AI findings are advisory. Your decision is saved against the exact validated proposal.</p>
        <label>Decision
          <select value={decision} onChange={(event) => setDecision(event.target.value as typeof decision)}>
            <option value="approved">Approved</option>
            <option value="changes_requested">Changes requested</option>
            <option value="rejected">Rejected</option>
          </select>
        </label>
        <label>Rationale
          <textarea rows={3} value={rationale} maxLength={2000} onChange={(event) => setRationale(event.target.value)} />
        </label>
        <button type="button" className="issue-detail-action" disabled={busy || rationale.trim().length < 10}
          onClick={() => actions.review.mutate({ decision, rationale })}>
          <Save size={15} /> Save review decision
        </button>
      </div>}

      {mode === "documentation" && <div className="post-change__section publication__draft">
        <h3>Versioned documentation draft</h3>
        <p>{draft ? `Saved version ${draft.version}. Saving requires this exact version.` : "Not saved yet."}</p>
        <label>PR title<input value={title} maxLength={256} onChange={(event) => setTitle(event.target.value)} /></label>
        <label>PR description<textarea rows={10} value={description} maxLength={20000} onChange={(event) => setDescription(event.target.value)} /></label>
        <label>Changelog<textarea rows={4} value={changelog} maxLength={10000} onChange={(event) => setChangelog(event.target.value)} /></label>
        <label>Implementation notes<textarea rows={4} value={implementationNotes} maxLength={10000} onChange={(event) => setImplementationNotes(event.target.value)} /></label>
        <label>Known limitations<textarea rows={4} value={knownLimitations} maxLength={10000} onChange={(event) => setKnownLimitations(event.target.value)} /></label>
        <button type="button" className="issue-detail-action" disabled={busy || !title.trim() || !description.trim() || !changelog.trim()}
          onClick={() => actions.documentation.mutate({
            expected_version: draft?.version ?? null,
            pr_title: title, pr_description: description, changelog,
            implementation_notes: implementationNotes,
            testing_summary: generated.testing?.summary ?? "Testing result unavailable.",
            review_summary: generated.review?.summary ?? "AI review unavailable.",
            known_limitations: knownLimitations,
          })}>
          <Save size={15} /> Save draft
        </button>
      </div>}

      {mode === "documentation" && <div className="publication__handoff">
        <div><ShieldCheck size={19} /><span><strong>{lifecycle.ready ? "Documentation handoff is ready" : "Publication prerequisites remain"}</strong><small>{lifecycle.ready ? "The saved human review and draft match this exact proposal." : `${lifecycle.blockers.length} saved prerequisite${lifecycle.blockers.length === 1 ? "" : "s"} must be resolved.`}</small></span></div>
        <button type="button" className="workflow-button workflow-button--primary" disabled={!onOpenPublication} onClick={onOpenPublication}>Open Publication Agent <ArrowRight size={15} /></button>
      </div>}

      {mode === "publication" && <div className="post-change__section publication__readiness">
        <h3>Readiness</h3>
        {lifecycle.blockers.length ? (
          <ul>{lifecycle.blockers.map((blocker) => <li key={blocker}>{blocker}</li>)}</ul>
        ) : lifecycle.ready ? <p><CheckCircle2 size={15} /> The persisted review and draft match this proposal.</p> : <p>Publication preparation is unavailable. Refresh the workflow and review its saved state.</p>}
        <p><strong>Changed files:</strong> {lifecycle.changed_files.length || "Unavailable"}</p>
        {lifecycle.changed_files.length > 0 && <ul className="publication__files">{lifecycle.changed_files.map((file) => <li key={file}><code>{file}</code></li>)}</ul>}
        <p><strong>Testing:</strong> <span className={`testing-status testing-status--${lifecycle.testing_status ?? "unknown"}`}>{lifecycle.testing_status?.replaceAll("_", " ") ?? "Unavailable"}</span></p>
        <label>Commit summary<input value={commitMessage} maxLength={256} onChange={(event) => setCommitMessage(event.target.value)} /></label>
        <button type="button" className="issue-detail-action" disabled={busy || !lifecycle.ready || !commitMessage.trim()}
          onClick={() => actions.prepare.mutate(commitMessage)}>
          Prepare publication
        </button>
      </div>}

      {mode === "publication" && publication && (
        <div className="post-change__section publication__confirmation" data-newly-published={newlyPublished || undefined}>
          <h3>Final GitHub write approval</h3>
          <p><strong>Repository:</strong> {publication.source_repository}</p>
          <p><strong>Source:</strong> {publication.head_branch}</p>
          <p><strong>Target:</strong> {publication.base_branch}</p>
          <p><strong>Pinned base:</strong> <code>{publication.base_sha}</code></p>
          <p><strong>Files ({lifecycle.changed_files.length}):</strong></p>
          <ul className="publication__files">{lifecycle.changed_files.map((file) => <li key={file}><code>{file}</code></li>)}</ul>
          <p><strong>Proposal digest:</strong> <code className="publication__digest">{lifecycle.proposal_digest ?? "Unavailable"}</code></p>
          <p><strong>Approval digest:</strong> <code className="publication__digest">{publication.approval_digest}</code></p>
          <p><strong>Documentation:</strong> saved version {publication.documentation_version}</p>
          <p><strong>Commit:</strong> {publication.commit_message}</p>
          <p><strong>Testing:</strong> <span className={`testing-status testing-status--${lifecycle.testing_status ?? "unknown"}`}>{lifecycle.testing_status?.replaceAll("_", " ") ?? "Unavailable"}</span></p>
          <p><strong>Review:</strong> {lifecycle.review?.decision.replaceAll("_", " ")}</p>
          <p><strong>Pull request:</strong> {draft?.pr_title}</p>
          <p className="post-change__caution">Approving binds this repository, proposal, documentation version, base SHA and destination. Publishing will write a commit, update the isolated branch and create a pull request.</p>
          {lifecycle.testing_status === "not_run" && (
            <label className="publication__check"><input type="checkbox" checked={acknowledge} onChange={(event) => setAcknowledge(event.target.checked)} /> I acknowledge that recommended tests were not executed.</label>
          )}
          <label>Type <strong>PUBLISH</strong> to confirm
            <input value={confirmation} onChange={(event) => setConfirmation(event.target.value)} autoComplete="off" />
          </label>
          {statusAllowsApproval && (
            <button type="button" className="issue-detail-action" disabled={busy || confirmation !== "PUBLISH" || (lifecycle.testing_status === "not_run" && !acknowledge)}
              onClick={() => actions.approve.mutate({ digest: publication.approval_digest, acknowledge })}>
              Approve exact publication
            </button>
          )}
          {statusAllowsPublish && (
            <button type="button" className="issue-detail-action publication__write" disabled={busy || confirmation !== "PUBLISH"}
              onClick={() => setPublishDialogOpen(true)}>
              <Send size={15} /> {actions.publish.isPending ? "Publishing…" : "Publish commit and create PR"}
            </button>
          )}
          {statusAllowsReconciliation && (
            <button type="button" className="issue-detail-action" disabled={busy}
              onClick={() => actions.reconcile.mutate(publication.approval_digest)}>
              <RefreshCw size={15} /> {actions.reconcile.isPending ? "Checking remote state…" : "Reconcile remote state"}
            </button>
          )}
          {publication.error_message && <div className="workflow-note" role="alert"><AlertTriangle size={16} /><span>{publication.error_message}{savedRecovery && savedRecovery !== publication.error_message ? <small>{savedRecovery}</small> : null}</span></div>}
          {publication.pr_url && <a className="issue-detail-action" href={publication.pr_url} target="_blank" rel="noreferrer">Pull request #{publication.pr_number}<ExternalLink size={14} /></a>}
          {published && onComplete && <button type="button" className="workflow-button workflow-button--primary" onClick={onComplete}>View workflow completion <ArrowRight size={15} /></button>}
        </div>
      )}
      <ConfirmDialog
        open={publishDialogOpen}
        title="Publish this exact proposal?"
        message="This writes the approved commit to the isolated branch and creates the pull request. The saved approval and proposal digest will be revalidated by the backend."
        confirmLabel="Publish commit and create PR"
        cancelLabel="Return to review"
        tone="danger"
        onCancel={() => setPublishDialogOpen(false)}
        onConfirm={() => {
          setPublishDialogOpen(false);
          if (publication && statusAllowsPublish && confirmation === "PUBLISH" && !busy) actions.publish.mutate(publication.approval_digest);
        }}
      />
    </section>
  );
}

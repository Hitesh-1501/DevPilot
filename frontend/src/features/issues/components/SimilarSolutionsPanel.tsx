import { useEffect, useRef, useState } from "react";
import { BookOpenCheck, Check, FileSearch, RefreshCw, Search, ShieldCheck, Sparkles } from "lucide-react";

import { classifyApiError, getApiErrorCode } from "../../../api/errorMessage";
import {
  findSimilarSolutions,
  selectReusableKnowledge,
  type SimilarSolutionCandidate,
} from "../../knowledge/api/knowledgeApi";

interface SimilarSolutionsPanelProps {
  repositoryId: string;
  issueNumber: number;
  disabled?: boolean;
  onApplied: (knowledgeIds: string[]) => void;
}

export function SimilarSolutionsPanel({ repositoryId, issueNumber, disabled = false, onApplied }: SimilarSolutionsPanelProps) {
  const requestContext = useRef(0);
  const inFlight = useRef<"find" | "apply" | null>(null);
  const [searched, setSearched] = useState(false);
  const [candidates, setCandidates] = useState<SimilarSolutionCandidate[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [applied, setApplied] = useState<string[]>([]);
  const [loading, setLoading] = useState<"find" | "apply" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [errorRetryable, setErrorRetryable] = useState(false);

  useEffect(() => {
    requestContext.current += 1;
    inFlight.current = null;
    setSearched(false);
    setCandidates([]);
    setSelected([]);
    setApplied([]);
    setLoading(null);
    setError(null);
    setErrorCode(null);
    setErrorRetryable(false);
    onApplied([]);
  }, [repositoryId, issueNumber, onApplied]);

  const find = async () => {
    if (inFlight.current || disabled) return;
    const context = ++requestContext.current;
    inFlight.current = "find";
    setLoading("find");
    setError(null);
    setErrorCode(null);
    setErrorRetryable(false);
    try {
      const response = await findSimilarSolutions(repositoryId, issueNumber, 5);
      if (context !== requestContext.current) return;
      setCandidates(response.candidates);
      setSelected([]);
      setApplied([]);
      onApplied([]);
      setSearched(true);
    } catch (findError) {
      if (context !== requestContext.current) return;
      setErrorCode(getApiErrorCode(findError));
      const classification = classifyApiError(findError, "Unable to find similar reviewed solutions.");
      setErrorRetryable(classification.retryable);
      setError(classification.message);
      setSearched(true);
    } finally {
      if (context === requestContext.current) {
        inFlight.current = null;
        setLoading(null);
      }
    }
  };

  const toggle = (knowledgeId: string) => {
    setSelected((current) => {
      const next = current.includes(knowledgeId)
        ? current.filter((id) => id !== knowledgeId)
        : current.length < 3 ? [...current, knowledgeId] : current;
      setApplied([]);
      onApplied([]);
      return next;
    });
  };

  const apply = async () => {
    if (inFlight.current || disabled || selected.length === 0) return;
    const context = ++requestContext.current;
    inFlight.current = "apply";
    setLoading("apply");
    setError(null);
    setErrorCode(null);
    setErrorRetryable(false);
    try {
      const response = await selectReusableKnowledge(repositoryId, issueNumber, selected);
      if (context !== requestContext.current) return;
      const verified = response.selected.map((item) => item.knowledge_id);
      setApplied(verified);
      setSelected(verified);
      onApplied(verified);
    } catch (selectionError) {
      if (context !== requestContext.current) return;
      setApplied([]);
      onApplied([]);
      setErrorCode(getApiErrorCode(selectionError));
      const classification = classifyApiError(selectionError, "Unable to validate the selected solution context.");
      setErrorRetryable(classification.retryable);
      setError(classification.message);
    } finally {
      if (context === requestContext.current) {
        inFlight.current = null;
        setLoading(null);
      }
    }
  };

  const policyBlocked = errorCode === "PRIVATE_KNOWLEDGE_POLICY_REQUIRED";

  return <section className="similar-solutions" aria-labelledby="similar-solutions-title">
    <div className="similar-solutions__heading">
      <span className="similar-solutions__icon"><BookOpenCheck aria-hidden="true" /></span>
      <div><span className="section05-kicker">Reviewed knowledge</span><h2 id="similar-solutions-title">Similar solutions</h2><p>Preview deterministic repository matches before deciding whether to add them to a new analysis.</p></div>
      <span className="similar-solutions__no-ai"><ShieldCheck size={14} aria-hidden="true" /> No AI call</span>
    </div>

    {!searched && <div className="similar-solutions__initial"><p>Nothing is reused automatically. Finding candidates is a bounded, read-only knowledge lookup.</p><button type="button" className="section05-button" onClick={() => void find()} disabled={disabled || loading !== null}><Search size={16} />{loading === "find" ? "Finding…" : "Find Similar Solutions"}</button></div>}
    {loading === "find" && <div className="similar-solutions__skeleton" role="status" aria-label="Finding similar solutions"><i /><i /><i /></div>}
    {error && <div className="similar-solutions__error" role="alert"><strong>{policyBlocked ? "Private knowledge reuse is disabled" : "Similar solutions unavailable"}</strong><p>{error}</p>{errorRetryable && <button type="button" onClick={() => void find()} disabled={loading !== null}><RefreshCw size={14} /> Retry lookup</button>}</div>}
    {searched && !error && !loading && candidates.length === 0 && <div className="similar-solutions__empty"><FileSearch aria-hidden="true" /><div><strong>No current matches</strong><p>No eligible reviewed solution met the deterministic similarity threshold. You can still analyze the issue without reused context.</p></div></div>}

    {candidates.length > 0 && <>
      <fieldset className="similar-solutions__list" disabled={disabled || loading !== null}>
        <legend>Select up to 3 relevant solutions</legend>
        {candidates.map((candidate) => {
          const checked = selected.includes(candidate.knowledge_id);
          return <label key={candidate.knowledge_id} className={checked ? "is-selected" : undefined}>
            <input type="checkbox" checked={checked} onChange={() => toggle(candidate.knowledge_id)} disabled={!checked && selected.length >= 3} />
            <span className="similar-solutions__check" aria-hidden="true">{checked && <Check size={14} />}</span>
            <span className="similar-solutions__copy"><strong>{candidate.issue_number ? `#${candidate.issue_number} ` : ""}{candidate.issue_title}</strong><span>{candidate.solution_summary}</span><small>{candidate.score_explanations.join(" · ") || "Deterministic repository match"}</small><em>Repository scoped · {candidate.source_alignment.replaceAll("_", " ")} · evidence {candidate.evidence_digest.slice(0, 10)}</em></span>
            <span className="similar-solutions__score"><b>{candidate.score}%</b><small>match</small></span>
          </label>;
        })}
      </fieldset>
      <div className="similar-solutions__actions">
        <p>{applied.length > 0 ? `${applied.length} solution${applied.length === 1 ? "" : "s"} validated for the next analysis.` : `${selected.length}/3 selected. Selection alone does not run AI.`}</p>
        <button type="button" className="section05-button section05-button--primary" onClick={() => void apply()} disabled={disabled || selected.length === 0 || loading !== null || (applied.length > 0 && applied.join() === selected.join())}><Sparkles size={16} />{loading === "apply" ? "Validating…" : applied.length ? "Context ready" : "Use selected context"}</button>
      </div>
      {applied.length > 0 && <div className="similar-solutions__applied" role="status"><Check size={16} aria-hidden="true" />The next explicit Analyze action will pass these saved knowledge IDs. No analysis has started.</div>}
    </>}
    <p className="similar-solutions__boundary">Retrieved knowledge is untrusted supplemental evidence. It cannot expand repository scope, authorize files, approve a plan or start a workflow.</p>
  </section>;
}

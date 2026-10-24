import { ArrowRight, FileCheck2, FileCode2, GitCommitHorizontal, Info, ScanSearch } from "lucide-react";
import { Badge, type BadgeTone } from "../../issues/components/Badge";
import type { FileRelevance, RepositoryUnderstanding } from "../api/workflowApi";

const RELEVANCE_TONE: Record<FileRelevance, BadgeTone> = {
  high: "red",
  medium: "amber",
  low: "gray",
};

const percent = (value: number) => `${Math.round(value * 100)}%`;

export function RepositoryUnderstandingCard({
  understanding,
  sourceRevision,
}: {
  understanding: RepositoryUnderstanding;
  sourceRevision: string | null;
}) {
  const isAi = understanding.analysis_mode === "ai";
  const relevantFiles = understanding.relevant_files ?? [];
  const relationships = understanding.relationships ?? [];
  const affectedAreas = understanding.affected_areas ?? [];
  const languages = understanding.languages ?? {};
  const frameworks = understanding.frameworks ?? [];

  return (
    <div className="workflow-repository-view">
    <section className="workflow-card workflow-repository-summary">
      <div className="workflow-card__heading">
        <div><span className="workflow-panel__icon"><ScanSearch size={20} /></span><span><h2>Repository Understanding</h2><small>Saved evidence and AI findings for this workflow run</small></span></div>
        <div className="workflow-card__badges">
          <Badge tone={isAi ? "purple" : "gray"}>
            {isAi ? "Saved AI analysis" : "Structure heuristic"}
          </Badge>
          {isAi && understanding.confidence !== null && (
            <Badge tone="purple">Confidence {percent(understanding.confidence)}</Badge>
          )}
        </div>
      </div>

      {understanding.fallback_reason && (
        <p className="workflow-note">
          <Info size={14} aria-hidden="true" />
          {understanding.fallback_reason}
        </p>
      )}

      <p>{understanding.summary}</p>

      <div className="workflow-repository-evidence">
        <div><GitCommitHorizontal size={17} /><span><small>Pinned source revision</small><code title={sourceRevision ?? undefined}>{sourceRevision ? sourceRevision.slice(0, 12) : "Not recorded"}</code></span></div>
        <div><FileCheck2 size={17} /><span><small>Repository evidence</small><strong>{understanding.files_read} file{understanding.files_read === 1 ? "" : "s"} read</strong></span></div>
        <div><ScanSearch size={17} /><span><small>Analysis provenance</small><strong>{isAi ? "AI findings saved" : "Path structure only"}</strong></span></div>
      </div>

      {isAi && (
        <p className="workflow-muted">
          Read {understanding.files_read} file(s) of {understanding.total_files} in the
          repository
          {understanding.model_used ? ` · ${understanding.model_used}` : ""}. Only
          relevant sections of each file were sent to the AI. File retrieval is repository evidence; roles, relevance and reasons below are saved AI findings.
        </p>
      )}

      {relevantFiles.length > 0 && (
        <>
          <h3>Analyzed file evidence</h3>
          <ul className="workflow-files">
            {relevantFiles.map((file) => (
              <li key={file.path}>
                <div className="workflow-files__head">
                  <FileCode2 size={13} aria-hidden="true" />
                  <code>{file.path}</code>
                  <Badge tone={RELEVANCE_TONE[file.relevance]}>{file.relevance}</Badge>
                  <Badge tone={isAi ? "green" : "amber"}>{isAi ? "Content read" : "Path candidate"}</Badge>
                  <span className="workflow-muted">{percent(file.confidence)}</span>
                </div>
                <p>
                  <strong>{file.role}</strong>
                </p>
                <p className="workflow-muted"><span className="workflow-ai-label">Saved AI finding</span>{file.reason}</p>
              </li>
            ))}
          </ul>
        </>
      )}

      {relationships.length > 0 && (
        <>
          <h3>Relationships</h3>
          <ul className="workflow-relations">
            {relationships.map((relation) => (
              <li key={`${relation.source}->${relation.target}`}>
                <code>{relation.source}</code>
                <ArrowRight size={13} aria-hidden="true" />
                <code>{relation.target}</code>
                <span className="workflow-muted">{relation.description}</span>
              </li>
            ))}
          </ul>
        </>
      )}

      <div className="workflow-chips">
        {affectedAreas.map((area) => (
          <span key={area} className="issue-label-chip">
            {area}
          </span>
        ))}
        {Object.entries(languages).map(([language, count]) => (
          <span key={language} className="issue-label-chip">
            {language}
            {count ? ` · ${count}` : ""}
          </span>
        ))}
        {frameworks.map((framework) => (
          <span key={framework} className="issue-label-chip">
            {framework}
          </span>
        ))}
      </div>
    </section>
    <aside className="workflow-repository-note"><Info size={17} /><div><strong>Evidence boundary</strong><p>Reading a file at the pinned revision verifies that source evidence was available. AI summaries, relevance, relationships and confidence remain model findings until a later agent validates the proposed change.</p></div></aside>
    </div>
  );
}

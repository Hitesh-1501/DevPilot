import { ArrowRight, FileCode2, Info } from "lucide-react";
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
}: {
  understanding: RepositoryUnderstanding;
}) {
  const isAi = understanding.analysis_mode === "ai";
  const relevantFiles = understanding.relevant_files ?? [];
  const relationships = understanding.relationships ?? [];
  const affectedAreas = understanding.affected_areas ?? [];
  const languages = understanding.languages ?? {};
  const frameworks = understanding.frameworks ?? [];

  return (
    <section className="workflow-card">
      <div className="workflow-card__heading">
        <h2>Repository Understanding</h2>
        <div className="workflow-card__badges">
          <Badge tone={isAi ? "green" : "gray"}>
            {isAi ? "AI-verified" : "Heuristic"}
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

      {isAi && (
        <p className="workflow-muted">
          Read {understanding.files_read} file(s) of {understanding.total_files} in the
          repository
          {understanding.model_used ? ` · ${understanding.model_used}` : ""}. Only
          relevant sections of each file were sent to the AI.
        </p>
      )}

      {relevantFiles.length > 0 && (
        <>
          <h3>Relevant files</h3>
          <ul className="workflow-files">
            {relevantFiles.map((file) => (
              <li key={file.path}>
                <div className="workflow-files__head">
                  <FileCode2 size={13} aria-hidden="true" />
                  <code>{file.path}</code>
                  <Badge tone={RELEVANCE_TONE[file.relevance]}>{file.relevance}</Badge>
                  <span className="workflow-muted">{percent(file.confidence)}</span>
                </div>
                <p>
                  <strong>{file.role}</strong>
                </p>
                <p className="workflow-muted">{file.reason}</p>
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
  );
}

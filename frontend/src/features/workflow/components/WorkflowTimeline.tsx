import { Check, Circle, Loader2, Minus, XCircle } from "lucide-react";
import type { WorkflowStage } from "../api/workflowApi";

const formatTime = (value: string | null) =>
  value ? new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "";

function StageIcon({ status }: { status: WorkflowStage["status"] }) {
  if (status === "completed") return <Check size={14} aria-hidden="true" />;
  if (status === "running") return <Loader2 size={14} className="workflow-spin" aria-hidden="true" />;
  if (status === "failed") return <XCircle size={14} aria-hidden="true" />;
  if (status === "skipped") return <Minus size={14} aria-hidden="true" />;
  return <Circle size={10} aria-hidden="true" />;
}

export function WorkflowTimeline({
  stages,
  currentStage,
}: {
  stages: WorkflowStage[];
  currentStage: string | null;
}) {
  return (
    <ol className="workflow-timeline" aria-label="AI workflow timeline">
      {stages.map((stage) => (
        <li
          key={stage.key}
          className={`workflow-timeline__item workflow-timeline__item--${stage.status}${
            stage.key === currentStage ? " is-current" : ""
          }`}
        >
          <span className="workflow-timeline__dot">
            <StageIcon status={stage.status} />
          </span>
          <div>
            <strong>{stage.label}</strong>
            <span>{stage.agent}</span>
          </div>
          <time>{formatTime(stage.finished_at)}</time>
        </li>
      ))}
    </ol>
  );
}

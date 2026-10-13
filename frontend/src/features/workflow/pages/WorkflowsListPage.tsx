import { Link } from "react-router-dom";
import { Bot } from "lucide-react";

import { Badge } from "../../issues/components/Badge";
import { EmptyState, ErrorState, LoadingState } from "../../issues/components/AsyncState";
import { useMyWorkflows } from "../hooks/useWorkflows";
import { RUN_LABEL, RUN_TONE } from "../utils/runStatus";
import "../../issues/styles/issues-shared.css";
import "../../issues/styles/ai-analysis.css";
import "../styles/workflow.css";

export default function WorkflowsListPage() {
  const query = useMyWorkflows();

  if (query.isError) {
    return (
      <ErrorState
        message="Couldn't load your AI workflows."
        onRetry={() => void query.refetch()}
      />
    );
  }

  if (query.isPending) return <LoadingState label="Loading AI workflows…" />;

  const runs = query.data;

  return (
    <div className="ai-analysis-page">
      <div className="ai-analysis-header">
        <div>
          <h1>
            <Bot size={22} aria-hidden="true" />
            AI Workflow
          </h1>
          <p>Every orchestrated run, newest first.</p>
        </div>
      </div>

      {runs.length === 0 ? (
        <EmptyState
          icon={<Bot size={32} aria-hidden="true" />}
          title="No AI workflows yet"
          description="Approve an engineering plan on an issue, then start its AI workflow."
          action={
            <Link to="/issues" className="ai-analysis-cta">
              Browse issues
            </Link>
          }
        />
      ) : (
        <ul className="workflow-runs">
          {runs.map((run) => (
            <li key={run.id}>
              <Link to={`/issues/${run.repository_id}/${run.issue_number}/workflow?runId=${run.id}`}>
                <div>
                  <strong>
                    #{run.issue_number} {run.issue_title}
                  </strong>
                  <span>{run.repository_full_name}</span>
                </div>
                <span>{run.tasks.length} tasks</span>
                <span>{new Date(run.created_at).toLocaleString()}</span>
                <Badge tone={RUN_TONE[run.status]}>{RUN_LABEL[run.status]}</Badge>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

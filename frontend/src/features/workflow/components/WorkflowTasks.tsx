import { useState } from "react";
import { FileCode2, Play, Code2, ChevronDown, ChevronUp } from "lucide-react";
import { Badge, PriorityBadge, TaskTypeBadge, type BadgeTone } from "../../issues/components/Badge";
import type { WorkflowTask } from "../api/workflowApi";
import { CodeChangeViewer } from "./CodeChangeViewer";

const STATUS_TONE: Record<WorkflowTask["status"], BadgeTone> = {
  pending: "gray",
  ready: "cyan",
  in_progress: "blue",
  completed: "green",
  failed: "red",
};

const STATUS_LABEL: Record<WorkflowTask["status"], string> = {
  pending: "Waiting",
  ready: "Ready",
  in_progress: "In progress",
  completed: "Completed",
  failed: "Failed",
};

interface WorkflowTasksProps {
  tasks: WorkflowTask[];
  currentTaskId: string | null;
  onExecuteTask?: (taskId: string) => void;
  isExecuting?: boolean;
  executingTaskId?: string | null;
}

export function WorkflowTasks({
  tasks,
  currentTaskId,
  onExecuteTask,
  isExecuting = false,
  executingTaskId = null,
}: WorkflowTasksProps) {
  const [expandedTasks, setExpandedTasks] = useState<Record<string, boolean>>({});

  const toggleExpand = (taskId: string) => {
    setExpandedTasks((prev) => ({ ...prev, [taskId]: !prev[taskId] }));
  };

  if (tasks.length === 0) {
    return <p className="workflow-muted">No tasks were prepared for this run.</p>;
  }

  return (
    <ul className="workflow-tasks">
      {tasks.map((task) => {
        const hasChanges = Boolean(task.code_change);
        const isExpanded = Boolean(expandedTasks[task.id]);
        const canExecute =
          (task.status === "ready" || task.status === "failed") &&
          task.agent === "coding_agent" &&
          task.related_files_verified &&
          task.related_files.length > 0;
        const isCurrentExecuting = isExecuting && executingTaskId === task.id;

        return (
          <li key={task.id} className={task.id === currentTaskId ? "is-next" : ""}>
            <div className="workflow-tasks__head">
              <span className="workflow-tasks__order">{task.order}</span>
              <strong>
                {task.id} · {task.title}
              </strong>
              {task.id === currentTaskId && <Badge tone="purple">Next up</Badge>}
              <Badge tone={STATUS_TONE[task.status]}>{STATUS_LABEL[task.status]}</Badge>
            </div>

            <p>{task.description}</p>

            <div className="workflow-tasks__meta">
              <TaskTypeBadge type={task.type} />
              <PriorityBadge priority={task.priority} />
              <span>Agent: {task.agent.replace(/_/g, " ")}</span>
              {task.dependencies.length > 0 && (
                <span>Depends on: {task.dependencies.join(", ")}</span>
              )}
            </div>

            <p className="workflow-tasks__outcome">Expected: {task.expected_outcome}</p>

            {task.related_files.length > 0 && (
              <p className="workflow-tasks__files-label">
                {task.related_files_verified
                  ? "Related files (read and verified by the AI)"
                  : "Related files (matched by path only)"}
              </p>
            )}

            {task.related_files.length > 0 && (
              <ul className="workflow-tasks__files">
                {task.related_files.map((file) => (
                  <li key={file}>
                    <FileCode2 size={12} aria-hidden="true" />
                    {file}
                  </li>
                ))}
              </ul>
            )}

            {/* Task Action Bar */}
            <div className="workflow-tasks__actions">
              {canExecute && onExecuteTask && (
                <button
                  type="button"
                  className="btn-task-action btn-task-action--primary"
                  onClick={() => onExecuteTask(task.id)}
                  disabled={isExecuting}
                  title={task.status === "failed" ? "Retry this failed coding proposal" : "Generate a reviewable proposal"}
                >
                  <Play size={13} aria-hidden="true" />
                  {isCurrentExecuting ? "Generating Code…" : "Run Coding Agent"}
                </button>
              )}

              {hasChanges && (
                <button
                  type="button"
                  className="btn-task-action"
                  onClick={() => toggleExpand(task.id)}
                >
                  <Code2 size={13} aria-hidden="true" />
                  <span>{isExpanded ? "Hide Code Changes" : "View Code Changes"}</span>
                  {isExpanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                </button>
              )}
            </div>

            {/* Expandable Code Change Viewer */}
            {hasChanges && isExpanded && task.code_change && (
              <CodeChangeViewer
                change={task.code_change}
                branch={task.branch}
                taskId={task.id}
              />
            )}
          </li>
        );
      })}
    </ul>
  );
}

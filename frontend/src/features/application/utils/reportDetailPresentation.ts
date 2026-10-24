import type { FileChange, WorkflowEvent, WorkflowRun, WorkflowTask } from "../../workflow/api/workflowApi";

export type ReportProposal = FileChange & { taskId: string; taskTitle: string; verified: boolean };
export type ReportEventGroup = { key: string; events: WorkflowEvent[] };
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export function isReportRunId(value: string): boolean {
  return UUID_PATTERN.test(value);
}

export function safeReportsReturnTarget(value: string | null): string {
  return value?.startsWith("/reports") && !value.startsWith("//") ? value : "/reports";
}

export function reportWorkflowUrl(run: Pick<WorkflowRun, "id" | "repository_id" | "issue_number">, view?: string, task?: string, file?: string): string {
  const query = new URLSearchParams({ runId: run.id });
  if (view) query.set("view", view);
  if (task) query.set("task", task);
  if (file) query.set("file", file);
  return `/issues/${run.repository_id}/${run.issue_number}/workflow?${query}`;
}

export function measuredDurationSeconds(start: string | null | undefined, end: string | null | undefined): number | null {
  if (!start || !end) return null;
  const startMs = Date.parse(start);
  const endMs = Date.parse(end);
  if (!Number.isFinite(startMs) || !Number.isFinite(endMs) || endMs < startMs) return null;
  return (endMs - startMs) / 1000;
}

export function runDurationSeconds(run: WorkflowRun): number | null {
  return measuredDurationSeconds(run.created_at, run.completed_at);
}

export function proposalFiles(run: WorkflowRun): ReportProposal[] {
  return run.tasks.flatMap((task) => (task.code_change?.files ?? []).map((file) => ({
    ...file,
    taskId: task.id,
    taskTitle: task.title,
    verified: task.related_files_verified || (task.authorized_create_files ?? []).includes(file.path),
  })));
}

export function proposalCount(run: WorkflowRun): number {
  return run.tasks.filter((task) => Boolean(task.code_change?.files.length)).length;
}

export function orderedEvents(events: WorkflowEvent[], newestFirst = false): WorkflowEvent[] {
  return [...events].sort((left, right) => {
    const bySequence = left.sequence - right.sequence;
    if (bySequence) return newestFirst ? -bySequence : bySequence;
    const byTime = Date.parse(left.created_at) - Date.parse(right.created_at);
    return newestFirst ? -byTime : byTime;
  });
}

export function groupedTimelineEvents(events: WorkflowEvent[]): ReportEventGroup[] {
  const groups: ReportEventGroup[] = [];
  for (const event of orderedEvents(events)) {
    const signature = `${event.agent}|${event.stage}|${event.status}|${event.message}`;
    const previous = groups.at(-1);
    if (previous?.key === signature) previous.events.push(event);
    else groups.push({ key: signature, events: [event] });
  }
  return groups;
}

export function taskDurationSeconds(task: WorkflowTask, events: WorkflowEvent[]): number | null {
  if (!["completed", "failed"].includes(task.status)) return null;
  const taskEvents = orderedEvents(events.filter((event) => event.task_id === task.id));
  if (taskEvents.length < 2) return null;
  return measuredDurationSeconds(taskEvents[0].created_at, taskEvents.at(-1)?.created_at);
}

export function testingTotals(run: WorkflowRun): { passed: number; failed: number; skipped: number } | null {
  const testing = run.post_change?.testing;
  if (!testing || testing.status === "not_run" || testing.commands.length === 0) return null;
  const values = testing.commands.map((command) => ({
    passed: command.passed_count,
    failed: command.failed_count,
    skipped: command.skipped_count,
  }));
  if (values.every((value) => value.passed == null && value.failed == null && value.skipped == null)) return null;
  return values.reduce((total, value) => ({
    passed: total.passed + (value.passed ?? 0),
    failed: total.failed + (value.failed ?? 0),
    skipped: total.skipped + (value.skipped ?? 0),
  }), { passed: 0, failed: 0, skipped: 0 });
}

export function taskTypeCounts(run: WorkflowRun): Array<{ label: string; count: number }> {
  const counts = new Map<string, number>();
  for (const task of run.tasks) {
    const label = task.type?.trim() || "Uncategorized";
    counts.set(label, (counts.get(label) ?? 0) + 1);
  }
  return [...counts].map(([label, count]) => ({ label, count })).sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
}

export function validationLabel(run: WorkflowRun): string {
  const postChange = run.post_change;
  if (!postChange) return "Not started";
  if (postChange.status === "failed") return "Failed";
  const testing = postChange.testing;
  if (!testing) return postChange.review ? "Review saved" : "Completed";
  if (testing.status === "not_run") return postChange.review ? "Review saved · tests not run" : "Tests not run";
  return testing.status === "passed" ? "Tests passed" : "Tests failed";
}

export function formatDuration(seconds: number | null): string {
  if (seconds === null || !Number.isFinite(seconds) || seconds < 0) return "Unavailable";
  if (seconds < 60) return `${Math.round(seconds)}s`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ${minutes % 60}m`;
}

export function formatStatus(status: string | null): string {
  if (!status) return "Unavailable";
  if (status === "not_run" || status === "skipped") return "Not run";
  return status.replaceAll("_", " ").replace(/\b\w/g, (value) => value.toUpperCase());
}

export function formatStage(stage: string | null): string {
  return stage ? formatStatus(stage === "coding" ? "coding agent" : stage) : "Not started";
}

export function reportStatusTone(status: string | null): string {
  if (status === "completed" || status === "passed" || status === "success") return "completed";
  if (status === "failed" || status === "validation_failed" || status === "error") return "failed";
  if (status === "running" || status === "in_progress") return "running";
  if (["ready_for_execution", "pending", "coding_complete", "awaiting_publication"].includes(status ?? "")) return "ready_for_execution";
  if (status === "cancelled") return "cancelled";
  return "neutral";
}

export function trendPath(data: Array<{ date: string; successful: number }>) {
  if (data.length < 2) return null;
  const max = Math.max(1, ...data.map((item) => item.successful));
  const points = data.map((item, index) => ({
    date: item.date,
    x: 35 + index * (565 / (data.length - 1)),
    y: 155 - item.successful / max * 125,
  }));
  return {
    points,
    line: points.map((point, index) => `${index ? "L" : "M"} ${point.x} ${point.y}`).join(" "),
    area: points.map((point, index) => `${index ? "L" : "M"} ${point.x} ${point.y}`).join(" "),
    lastX: points.at(-1)?.x ?? 600,
  };
}

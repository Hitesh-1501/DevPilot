export type DerivedPriority = "critical" | "high" | "medium" | "low" | null;

/**
 * DevPilot's Issue model doesn't store a "priority" field — GitHub
 * issues don't have one natively. This derives a best-effort priority
 * from the issue's labels (e.g. "priority:high", "P1", "critical"),
 * which is a common enough repo convention to be worth surfacing, but
 * isn't guaranteed to be present. Returns null when nothing matches,
 * rather than guessing.
 */
export function derivePriorityFromLabels(labels: string[]): DerivedPriority {
  const normalized = labels.map((label) => label.toLowerCase());

  const has = (...needles: string[]) =>
    normalized.some((label) => needles.some((needle) => label.includes(needle)));

  if (has("critical", "p0", "priority:critical", "blocker")) return "critical";
  if (has("high", "p1", "priority:high")) return "high";
  if (has("medium", "p2", "priority:medium")) return "medium";
  if (has("low", "p3", "priority:low")) return "low";

  return null;
}

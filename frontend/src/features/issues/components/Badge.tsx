import type { ReactNode } from "react";

export type BadgeTone = "purple" | "blue" | "cyan" | "green" | "amber" | "red" | "gray";

interface BadgeProps {
  tone: BadgeTone;
  icon?: ReactNode;
  children: ReactNode;
}

export function Badge({ tone, icon, children }: BadgeProps) {
  return (
    <span className={`issue-badge issue-badge--${tone}`}>
      {icon}
      {children}
    </span>
  );
}

export function StatusBadge({ state }: { state: string }) {
  const isOpen = state === "open";
  return (
    <Badge tone={isOpen ? "blue" : "gray"}>{isOpen ? "Open" : "Closed"}</Badge>
  );
}

const PRIORITY_TONE: Record<string, BadgeTone> = {
  critical: "red",
  high: "red",
  medium: "amber",
  low: "green",
};

const PRIORITY_LABEL: Record<string, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
};

export function PriorityBadge({ priority }: { priority: string | null }) {
  if (!priority) return <span className="issue-badge issue-badge--muted">—</span>;

  return (
    <Badge tone={PRIORITY_TONE[priority] ?? "gray"}>
      {PRIORITY_LABEL[priority] ?? priority}
    </Badge>
  );
}

export function SeverityBadge({ severity }: { severity: string | null }) {
  return <PriorityBadge priority={severity} />;
}

const TASK_TYPE_TONE: Record<string, BadgeTone> = {
  backend: "blue",
  frontend: "purple",
  database: "green",
  testing: "amber",
  documentation: "cyan",
  devops: "gray",
  other: "gray",
};

const TASK_TYPE_LABEL: Record<string, string> = {
  backend: "Backend",
  frontend: "Frontend",
  database: "Database",
  testing: "Testing",
  documentation: "Documentation",
  devops: "DevOps",
  other: "Other",
};

export function TaskTypeBadge({ type }: { type: string }) {
  return (
    <Badge tone={TASK_TYPE_TONE[type] ?? "gray"}>
      {TASK_TYPE_LABEL[type] ?? type}
    </Badge>
  );
}

export function LabelChip({ label }: { label: string }) {
  return <span className="issue-label-chip">{label}</span>;
}

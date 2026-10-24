import type { Notification } from "../api/applicationApi";

export type NotificationCategory = "all" | "unread" | "workflow" | "plan" | "publication";
export type NotificationTone = "success" | "failure" | "warning" | "info";

const FAILURE_KINDS = new Set(["workflow_failed", "workflow_post_change_failed", "coding_task_failed", "plan_rejected"]);
const APPROVAL_KINDS = new Set(["plan_approved"]);

export function isFailureNotification(kind: string): boolean {
  return FAILURE_KINDS.has(kind);
}

export function isApprovalNotification(kind: string): boolean {
  return APPROVAL_KINDS.has(kind);
}

export function notificationCategory(kind: string): Exclude<NotificationCategory, "all" | "unread"> | "other" {
  if (kind === "workflow_published") return "publication";
  if (kind.startsWith("plan_")) return "plan";
  if (kind.startsWith("workflow_") || kind.startsWith("coding_task_")) return "workflow";
  return "other";
}

export function notificationTone(kind: string): NotificationTone {
  if (isFailureNotification(kind)) return "failure";
  if (isApprovalNotification(kind) || kind.endsWith("_completed") || kind === "workflow_published") return "success";
  if (kind.endsWith("_rejected")) return "warning";
  return "info";
}

export function notificationOutcome(kind: string): string {
  if (kind === "plan_rejected") return "Rejected";
  if (isFailureNotification(kind)) return "Failed";
  if (kind === "plan_approved") return "Approved";
  if (kind === "workflow_published") return "Published";
  if (kind.endsWith("_completed")) return "Completed";
  return "Update";
}

export function safeNotificationDestination(value: string | null): string | null {
  return value?.startsWith("/") && !value.startsWith("//") ? value : null;
}

export function relativeNotificationTime(value: string, now = Date.now()): string {
  const timestamp = Date.parse(value);
  if (!Number.isFinite(timestamp)) return "Time unavailable";
  const elapsed = Math.max(0, now - timestamp);
  const minutes = Math.floor(elapsed / 60_000);
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

export function notificationDateFrom(range: "all" | "7" | "30", now = new Date()): string | undefined {
  if (range === "all") return undefined;
  const start = new Date(now);
  start.setHours(0, 0, 0, 0);
  start.setDate(start.getDate() - Number(range) + 1);
  const year = start.getFullYear();
  const month = String(start.getMonth() + 1).padStart(2, "0");
  const day = String(start.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function updateNotificationRead(items: Notification[], id: string): Notification[] {
  return items.map((item) => item.id === id ? { ...item, is_read: true, read_at: item.read_at ?? new Date().toISOString() } : item);
}

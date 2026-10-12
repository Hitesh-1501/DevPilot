import type { BadgeTone } from "../../issues/components/Badge";
import type { WorkflowStatus } from "../api/workflowApi";

export const RUN_TONE: Record<WorkflowStatus, BadgeTone> = {
  pending: "gray",
  running: "blue",
  ready_for_execution: "green",
  failed: "red",
  cancelled: "gray",
  completed: "green",
};

export const RUN_LABEL: Record<WorkflowStatus, string> = {
  pending: "Pending",
  running: "Running",
  ready_for_execution: "Ready for coding agent",
  failed: "Failed",
  cancelled: "Cancelled",
  completed: "Coding proposals complete",
};

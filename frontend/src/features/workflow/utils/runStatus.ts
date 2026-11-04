import type { BadgeTone } from "../../issues/components/Badge";
import type { WorkflowStatus } from "../api/workflowApi";

export const RUN_TONE: Record<WorkflowStatus, BadgeTone> = {
  pending: "gray",
  running: "blue",
  ready_for_execution: "green",
  coding_complete: "blue",
  validation_failed: "red",
  awaiting_publication: "purple",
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
  coding_complete: "Coding complete · validation pending",
  validation_failed: "Validation failed · retry available",
  awaiting_publication: "Awaiting publication approval",
  completed: "Pull request published",
};

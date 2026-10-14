import assert from "node:assert/strict";
import test from "node:test";
import { currentWorkspaceView } from "./workflowWorkspaceState.ts";

const run = (status, taskStatus = "ready", stageStatus = "completed") => ({
  status,
  current_stage: "coordinator",
  tasks: [{ status: taskStatus }],
  stages: [{ status: stageStatus }],
});

test("cancelled workflow remains an overview even with historical task failure", () => {
  assert.equal(currentWorkspaceView(run("cancelled", "failed", "failed")), "overview");
});

test("a retryable saved task failure is a failure view", () => {
  assert.equal(currentWorkspaceView(run("ready_for_execution", "failed", "failed")), "failed");
});

test("completed coding run opens completion", () => {
  assert.equal(currentWorkspaceView(run("completed", "completed")), "completed");
});

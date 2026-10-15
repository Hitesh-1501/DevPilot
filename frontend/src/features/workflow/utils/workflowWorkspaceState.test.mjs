import assert from "node:assert/strict";
import test from "node:test";
import { codingProgress, currentWorkspaceView, isTaskEligible, isWorkflowExecuting, proposalProgress, shouldShowCodingRequestError } from "./workflowWorkspaceState.ts";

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

const codingRun = (statuses, saved = "pending", status = "ready_for_execution") => ({
  status, current_stage: "coding",
  tasks: statuses.map((taskStatus, i) => ({ id: `T${i + 1}`, status: taskStatus, dependencies: i ? ["T1"] : [], agent: "coding_agent", type: "frontend", related_files: ["MainActivity.kt"], related_files_verified: true, authorized_create_files: [] })),
  stages: [{ key: "coding", status: saved }],
});

test("first proposal with next task ready is aggregate progress after reload", () => {
  const saved = codingRun(["completed", "ready"]);
  const restored = JSON.parse(JSON.stringify(saved));
  assert.equal(codingProgress(restored).label, "In Progress (1/2)");
  assert.equal(codingProgress(restored).status, "running");
  assert.equal(isWorkflowExecuting(restored), false);
});

test("ready, completed, failed and cancelled use distinct aggregate labels", () => {
  assert.equal(codingProgress(codingRun(["ready", "pending"])).label, "Ready");
  assert.equal(codingProgress(codingRun(["completed", "completed"])).label, "Completed");
  assert.equal(codingProgress(codingRun(["failed", "pending"])).label, "Failed");
  const cancelled = codingRun(["failed", "pending"], "failed", "cancelled");
  assert.equal(codingProgress(cancelled).label, "Cancelled");
  assert.equal(isWorkflowExecuting(cancelled), false);
});

test("saved success wins over historical failures and stale request errors", () => {
  const saved = codingRun(["completed"], "failed", "completed");
  assert.equal(currentWorkspaceView(saved), "completed");
  assert.equal(shouldShowCodingRequestError(saved, "T1"), false);
});

test("clarification blocks execution and replaces transient request errors", () => {
  const saved = codingRun(["pending"]);
  saved.tasks[0].diagnostic = { blocked: true, retryable: false };
  assert.equal(codingProgress(saved).label, "Clarification required");
  assert.equal(shouldShowCodingRequestError(saved, "T1"), false);
});

test("legacy in-progress task with persisted failed stage is not actively executing", () => {
  const saved = codingRun(["in_progress", "ready"], "failed");
  assert.equal(codingProgress(saved).label, "Failed");
  assert.equal(codingProgress(saved).active, false);
  assert.equal(isWorkflowExecuting(saved), false);
});

test("available proposals do not imply all coding tasks completed", () => {
  const saved = codingRun(["completed", "ready"]);
  saved.tasks[0].code_change = { files: [{ path: "MainActivity.kt" }] };
  assert.deepEqual(proposalProgress(saved), { status: "running", label: "Proposals available (1/2)" });
  saved.tasks[1].status = "completed";
  saved.tasks[1].code_change = { files: [{ path: "MainActivity.kt" }] };
  assert.equal(proposalProgress(saved).label, "Completed");
});

test("Run eligibility requires dependencies and complete verified or approved scope", () => {
  const saved = codingRun(["ready", "ready"]);
  assert.equal(isTaskEligible(saved, saved.tasks[1]), false);
  saved.tasks[0].related_files_verified = false;
  saved.tasks[0].authorized_create_files = ["other.kt"];
  assert.equal(isTaskEligible(saved, saved.tasks[0]), false);
  assert.equal(codingProgress(saved).label, "Pending");
  saved.tasks[0].authorized_create_files = ["MainActivity.kt"];
  assert.equal(isTaskEligible(saved, saved.tasks[0]), true);
  saved.tasks[0].status = "completed";
  assert.equal(isTaskEligible(saved, saved.tasks[0]), false);
  assert.equal(isTaskEligible(saved, saved.tasks[1]), true);
});


test("inspection repair is executable but saved findings wait for explicit review", () => {
  const saved = codingRun(["pending", "pending"]);
  const task = saved.tasks[0];
  task.agent = "repository_inspection";
  task.diagnostic = {code: "NON_CODE_TASK_UNSUPPORTED", blocked: true, retryable: false};
  assert.equal(isTaskEligible(saved, task), true);
  task.diagnostic.code = "INSPECTION_REVIEW_REQUIRED";
  assert.equal(isTaskEligible(saved, task), false);
  saved.status = "cancelled";
  assert.equal(isTaskEligible(saved, task), false);
});

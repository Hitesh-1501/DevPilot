import assert from "node:assert/strict";
import test from "node:test";
import { URLSearchParams } from "node:url";
import { activeStageView, codingProgress, currentWorkspaceView, eventIndicator, executionCounts, isTaskEligible, isWorkflowExecuting, nextWorkflowTask, proposalProgress, shouldShowCodingRequestError, taskLabel, taskProgress, timelineStage, workspaceSearch } from "./workflowWorkspaceState.ts";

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

test("retry in progress takes precedence over an earlier failure", () => {
  const saved = codingRun(["in_progress", "pending"], "failed", "running");
  assert.equal(currentWorkspaceView(saved), "coding");
  assert.equal(activeStageView(saved), "coding");
  assert.equal(codingProgress(saved).status, "running");
});

test("preparation retry follows the active persisted stage rather than old errors", () => {
  const saved = codingRun(["failed"], "failed", "running");
  saved.stages.push({key: "repository_analysis", status: "running"});
  assert.equal(currentWorkspaceView(saved), "repository");
  assert.equal(activeStageView(saved), "repository");
  assert.equal(nextWorkflowTask(saved), undefined);
});

test("terminal runs have no active stage or next executable action", () => {
  for (const status of ["cancelled", "completed", "failed"]) {
    const saved = codingRun(["ready", "pending"], "pending", status);
    assert.equal(activeStageView(saved), null);
    assert.equal(nextWorkflowTask(saved), undefined);
  }
});

test("next action excludes unverified scope and unsatisfied dependencies", () => {
  const saved = codingRun(["ready", "ready"]);
  saved.tasks[0].related_files_verified = false;
  assert.equal(nextWorkflowTask(saved), undefined);
  saved.tasks[0].related_files_verified = true;
  assert.equal(nextWorkflowTask(saved).id, "T1");
  saved.tasks[0].status = "completed";
  assert.equal(nextWorkflowTask(saved).id, "T2");
});

test("history navigation retains run identity, clears stale task/file and start flag", () => {
  const original = new URLSearchParams("start=1&runId=old&view=diff&task=T1&file=old.kt");
  const historical = workspaceSearch(original, "saved-run", "repository");
  assert.equal(historical.toString(), "runId=saved-run&view=repository");
  assert.equal(original.get("start"), "1");
  const task = workspaceSearch(historical, "saved-run", "coding", { task: "T2" });
  assert.equal(task.get("task"), "T2");
  assert.equal(workspaceSearch(task, "saved-run").toString(), "runId=saved-run");
  assert.equal(currentWorkspaceView(codingRun(["ready"])), "coding");
});

test("activity indicators do not invent successful completion", () => {
  assert.equal(eventIndicator("completed"), "completed");
  assert.equal(eventIndicator("running"), "running");
  assert.equal(eventIndicator("failed"), "failed");
  assert.equal(eventIndicator("cancelled"), "cancelled");
  assert.equal(eventIndicator("unknown"), "pending");
});

test("reviewed inspections are not counted as implementation proposals and failures remain visible", () => {
  const saved = codingRun(["completed", "completed", "ready"]);
  saved.tasks[0].findings_artifact = {status: "reviewed"};
  saved.tasks[1].code_change = {files: [{path: "MainActivity.kt"}]};
  assert.deepEqual(taskProgress(saved), {total: 3, prepared: 2, proposals: 1, inspections: 1});
  assert.equal(taskLabel(saved.tasks[0]), "Findings reviewed");
  assert.equal(taskLabel(saved.tasks[1]), "Proposal saved");
  saved.tasks[0].status = "failed";
  assert.equal(taskLabel(saved.tasks[0]), "Failed");
  assert.equal(taskProgress(saved).inspections, 0);
});


test("saved proposals cannot be regenerated even with an inconsistent historical ready status", () => {
  const saved = codingRun(["ready"]);
  saved.tasks[0].code_change = {files: [{path: "MainActivity.kt"}]};
  assert.equal(taskLabel(saved.tasks[0]), "Proposal saved");
  assert.equal(isTaskEligible(saved, saved.tasks[0]), false);
  assert.equal(nextWorkflowTask(saved), undefined);
});

test("blocked history events are distinct from pending and failed events", () => {
  assert.equal(eventIndicator("blocked"), "blocked");
  assert.equal(eventIndicator("review_required"), "blocked");
});


test("dependency waits, blocked requirements, failures and running tasks count separately", () => {
  const saved = codingRun(["completed", "pending", "pending", "failed", "in_progress"], "running", "running");
  saved.tasks[1].diagnostic = {blocked: true};
  saved.tasks[2].dependencies = ["T2"];
  assert.deepEqual(executionCounts(saved), {ready: 0, waiting: 1, blocked: 1, running: 1, failed: 1});
  saved.status = "cancelled";
  assert.equal(executionCounts(saved).running, 0);
  assert.equal(executionCounts(saved).ready, 0);
});


test("a failed task still counts as failed if an older proposal is present", () => {
  const saved = codingRun(["failed"]);
  saved.tasks[0].code_change = {files: [{path: "MainActivity.kt"}]};
  assert.equal(executionCounts(saved).failed, 1);
  assert.equal(taskLabel(saved.tasks[0]), "Failed");
});


test("timeline keeps current execution separate from proposal availability", () => {
  const saved = codingRun(["completed", "ready"]);
  saved.tasks[0].code_change = {files: [{path: "MainActivity.kt"}]};
  assert.deepEqual(timelineStage(saved, "coding"), {state: "running", label: "In Progress (1/2)", current: true});
  assert.deepEqual(timelineStage(saved, "changes"), {state: "available", label: "1 proposal saved", current: false});
});

test("cancelled timeline marks only the recorded stopping stage and preserves completed history", () => {
  const saved = codingRun(["ready", "pending"], "pending", "cancelled");
  saved.current_stage = "coordinator";
  saved.stages.push({key: "repository_analysis", status: "completed"}, {key: "coordinator", status: "running"});
  assert.deepEqual(timelineStage(saved, "repository"), {state: "completed", label: "Completed", current: false});
  assert.equal(timelineStage(saved, "coordinator").state, "cancelled");
  assert.equal(timelineStage(saved, "coding").state, "pending");
  assert.equal(timelineStage(saved, "overview").state, "neutral");
  assert.equal(timelineStage(saved, "coding").current, false);
  saved.stages[0].status = "completed";
  assert.equal(timelineStage(saved, "coding").state, "completed");
});

test("timeline distinguishes failed coding, blocked clarification and preparation in progress", () => {
  const saved = codingRun(["pending"]);
  saved.tasks[0].diagnostic = {blocked: true, retryable: false};
  assert.equal(timelineStage(saved, "coding").state, "blocked");
  assert.equal(timelineStage(saved, "coding").current, true);
  saved.tasks[0].status = "failed";
  assert.equal(timelineStage(saved, "coding").state, "failed");
  assert.equal(timelineStage(saved, "coding").current, false);
  saved.status = "running";
  saved.stages.push({key: "repository_analysis", status: "running"});
  assert.equal(timelineStage(saved, "repository").current, true);
  assert.equal(timelineStage(saved, "repository").state, "running");
  assert.equal(timelineStage(saved, "coding").current, false);
});

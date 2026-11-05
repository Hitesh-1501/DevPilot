import assert from "node:assert/strict";
import test from "node:test";
import { URLSearchParams } from "node:url";
import { activeStageView, canRunPostChange, codingProgress, currentWorkspaceView, eventIndicator, executionCounts, isTaskEligible, isWorkflowExecuting, newlyCompletedTimelineViews, nextWorkflowTask, proposalProgress, selectDiffProposal, shouldShowCodingRequestError, taskExecutionState, taskLabel, taskProgress, taskSelectionAfterMutation, timelineStage, workspaceSearch } from "./workflowWorkspaceState.ts";

const run = (status, taskStatus = "ready", stageStatus = "completed") => ({
  status,
  current_stage: "coordinator",
  tasks: [{ status: taskStatus }],
  stages: [{ status: stageStatus }],
});

test("cancelled workflow remains an overview even with historical task failure", () => {
  assert.equal(currentWorkspaceView(run("cancelled", "failed", "failed")), "overview");
});

test("completion motion is eligible only for a genuine persisted state transition", () => {
  assert.deepEqual(newlyCompletedTimelineViews({coding: "running", repository: "completed"}, {coding: "completed", repository: "completed"}), ["coding"]);
  assert.deepEqual(newlyCompletedTimelineViews({coding: "completed"}, {coding: "completed"}), []);
  assert.deepEqual(newlyCompletedTimelineViews({coding: "failed"}, {coding: "failed"}), []);
});

test("a retryable saved task failure is a failure view", () => {
  const saved = run("ready_for_execution", "failed", "failed");
  saved.tasks[0].diagnostic = { retryable: true, blocked: false };
  assert.equal(currentWorkspaceView(saved), "failed");
  assert.equal(taskExecutionState(saved, saved.tasks[0]), "failed");
  assert.equal(taskLabel(saved.tasks[0]), "Retryable failure");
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

test("successful prerequisite mutation immediately selects the backend-ready next task", () => {
  const saved = codingRun(["completed", "ready"]);
  saved.current_task_id = "T2";
  saved.tasks[0].agent = "repository_inspection";
  saved.tasks[0].findings_artifact = {status: "reviewed"};
  assert.equal(taskSelectionAfterMutation(saved, "T1"), "T2");
  assert.equal(isTaskEligible(saved, saved.tasks[1]), true);
  saved.status = "completed";
  saved.current_task_id = null;
  assert.equal(taskSelectionAfterMutation(saved, "T2"), null);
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
  assert.equal(codingProgress(saved).label, "Clarification required");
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

test("diff selection never combines a selected task with another task's proposal", () => {
  const saved = codingRun(["completed", "completed"]);
  saved.tasks[1].code_change = {
    files: [
      { path: "src/Second.kt", action: "modify" },
      { path: "src/New.kt", action: "create" },
    ],
  };
  assert.deepEqual(selectDiffProposal(saved, "T1", null), { task: saved.tasks[0], file: null });
  assert.equal(selectDiffProposal(saved, "T2", "src/New.kt").file.path, "src/New.kt");
  assert.deepEqual(selectDiffProposal(saved, "T2", "src/Missing.kt"), { task: saved.tasks[1], file: null });
});

test("diff selection can recover the owning task from a file-only historical URL", () => {
  const saved = codingRun(["completed", "completed"]);
  saved.tasks[1].code_change = { files: [{ path: "src/Second.kt", action: "modify" }] };
  const selection = selectDiffProposal(saved, null, "src/Second.kt");
  assert.equal(selection.task.id, "T2");
  assert.equal(selection.file.path, "src/Second.kt");
  assert.deepEqual(selectDiffProposal(saved, null, "src/Missing.kt"), { task: null, file: null });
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

test("task execution state and coordinator counts use one mutually exclusive classification", () => {
  const saved = codingRun(["completed", "ready", "pending", "pending", "failed"], "running", "ready_for_execution");
  saved.tasks[1].dependencies = ["T1"];
  saved.tasks[2].dependencies = ["missing"];
  saved.tasks[3].dependencies = [];
  saved.tasks[3].diagnostic = {blocked: true, retryable: false};
  assert.deepEqual(saved.tasks.map((task) => taskExecutionState(saved, task)), ["completed", "ready", "waiting", "blocked", "failed"]);
  assert.deepEqual(executionCounts(saved), {ready: 1, waiting: 1, blocked: 1, running: 0, failed: 1});
  saved.status = "cancelled";
  assert.equal(taskExecutionState(saved, saved.tasks[1]), "cancelled");
  assert.equal(taskExecutionState(saved, saved.tasks[0]), "completed");
  assert.equal(taskExecutionState(saved, saved.tasks[4]), "failed");
  assert.deepEqual(executionCounts(saved), {ready: 0, waiting: 0, blocked: 0, running: 0, failed: 1});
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
  assert.deepEqual(timelineStage(saved, "changes"), {state: "completed", label: "1 proposal saved", current: false});
});

test("cancelled timeline marks only the recorded stopping stage and preserves completed history", () => {
  const saved = codingRun(["ready", "pending"], "pending", "cancelled");
  saved.current_stage = "coordinator";
  saved.stages.push({key: "repository_analysis", status: "completed"}, {key: "coordinator", status: "running"});
  assert.deepEqual(timelineStage(saved, "repository"), {state: "completed", label: "Completed", current: false});
  assert.equal(timelineStage(saved, "coordinator").state, "cancelled");
  assert.equal(timelineStage(saved, "coding").state, "pending");
  assert.deepEqual(timelineStage(saved, "overview"), {state: "completed", label: "Run saved", current: false});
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

const downstreamRun = (overrides = {}) => ({
  status: "completed",
  current_stage: "documentation",
  tasks: [{ id: "T1", status: "completed", dependencies: [], agent: "coding_agent", type: "frontend", related_files: ["Main.tsx"], related_files_verified: true, authorized_create_files: [], code_change: { files: [{ path: "Main.tsx" }] } }],
  stages: [
    { key: "coding", status: "completed" },
    { key: "impact_analysis", status: "completed" },
    { key: "testing", status: "skipped" },
    { key: "review", status: "completed" },
    { key: "documentation", status: "completed" },
  ],
  post_change: { status: "completed", impact: {}, testing: { status: "not_run" }, review: {}, documentation: {} },
  ...overrides,
});

test("complete post-change history exposes every persisted downstream stage", () => {
  const saved = downstreamRun();
  assert.deepEqual(timelineStage(saved, "impact"), {state: "completed", label: "Completed", current: false});
  assert.deepEqual(timelineStage(saved, "testing"), {state: "pending", label: "Not run", current: false});
  assert.deepEqual(timelineStage(saved, "review"), {state: "completed", label: "Completed", current: false});
  assert.deepEqual(timelineStage(saved, "documentation"), {state: "completed", label: "Completed", current: false});
  assert.equal(currentWorkspaceView(saved), "documentation");
});

test("post-change handoff accepts reviewed inspection findings alongside validated proposals", () => {
  const saved = downstreamRun({
    status: "coding_complete", current_stage: "coding", post_change: undefined,
    stages: [{ key: "coding", status: "completed" }],
  });
  saved.tasks.unshift({
    id: "T0", status: "completed", dependencies: [], agent: "repository_inspection", type: "other",
    related_files: ["Main.tsx"], related_files_verified: true, authorized_create_files: [],
    findings_artifact: { status: "reviewed" },
  });
  assert.equal(canRunPostChange(saved), true);
  saved.tasks[0].findings_artifact.status = "review_required";
  assert.equal(canRunPostChange(saved), false);
  saved.tasks.shift();
  saved.tasks[0].code_change = null;
  assert.equal(canRunPostChange(saved), false);
});

test("coding completion leaves downstream work not started until explicit handoff", () => {
  const saved = downstreamRun({ status: "coding_complete", current_stage: "coding", post_change: undefined, stages: [{ key: "coding", status: "completed" }] });
  assert.equal(currentWorkspaceView(saved), "changes");
  assert.deepEqual(timelineStage(saved, "impact"), {state: "pending", label: "Not started · manual action", current: false});
  assert.equal(timelineStage(saved, "testing").label, "Not started");
});

test("a persisted downstream failure blocks later stages without fabricating completion", () => {
  const saved = downstreamRun({
    current_stage: "review",
    post_change: { status: "failed", impact: {}, testing: { status: "not_run" }, error: "Review failed" },
    stages: [
      { key: "coding", status: "completed" },
      { key: "impact_analysis", status: "completed" },
      { key: "testing", status: "skipped" },
      { key: "review", status: "failed" },
      { key: "documentation", status: "pending" },
    ],
  });
  assert.equal(currentWorkspaceView(saved), "review");
  assert.equal(timelineStage(saved, "review").state, "failed");
  assert.deepEqual(timelineStage(saved, "documentation"), {state: "blocked", label: "Blocked by Review Agent", current: false});
});

test("historical and cancelled runs show missing downstream records as not started", () => {
  const historical = downstreamRun({ current_stage: "coding", post_change: undefined, stages: [{ key: "coding", status: "completed" }] });
  assert.equal(timelineStage(historical, "documentation").label, "Not started");
  const cancelled = downstreamRun({ status: "cancelled", current_stage: "coordinator", post_change: undefined, stages: [{ key: "coordinator", status: "running" }] });
  assert.equal(timelineStage(cancelled, "impact").label, "Not started");
  assert.equal(timelineStage(cancelled, "impact").state, "pending");
});

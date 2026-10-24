import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";
import { fileURLToPath, pathToFileURL, URL as NodeURL } from "node:url";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

const output = await mkdtemp(path.join(tmpdir(), "devpilot-report-detail-"));
await build({ entryPoints: [fileURLToPath(import.meta.resolve("./reportDetailPresentation.ts"))], outfile: path.join(output, "module.mjs"), bundle: true, platform: "node", format: "esm" });
const helpers = await import(pathToFileURL(path.join(output, "module.mjs")));
test.after(() => rm(output, { recursive: true, force: true }));

const run = {
  created_at: "2026-10-20T10:00:00Z", completed_at: null,
  tasks: [
    { id: "T1", title: "Change UI", type: "frontend", status: "completed", related_files_verified: true, authorized_create_files: [], code_change: { files: [{ path: "src/App.tsx", action: "modify", explanation: "Update UI", original_content: "a", new_content: "b", patch: "@@" }] } },
    { id: "T2", title: "Verify", type: "testing", status: "failed", related_files_verified: false, authorized_create_files: ["src/App.test.tsx"], code_change: { files: [{ path: "src/App.test.tsx", action: "create", explanation: "Add test", original_content: null, new_content: "test", patch: "@@" }] } },
  ],
  events: [
    { sequence: 3, task_id: "T1", created_at: "2026-10-20T10:03:00Z" },
    { sequence: 1, task_id: null, created_at: "2026-10-20T10:00:00Z" },
    { sequence: 2, task_id: "T1", created_at: "2026-10-20T10:01:00Z" },
  ],
  post_change: { status: "completed", testing: { status: "not_run", commands: [] } },
};

test("counts exact saved proposals and preserves repository verification evidence", () => {
  assert.equal(helpers.proposalCount(run), 2);
  assert.deepEqual(helpers.proposalFiles(run).map((file) => [file.path, file.verified]), [["src/App.tsx", true], ["src/App.test.tsx", true]]);
});

test("missing run and task end evidence never fabricates duration", () => {
  assert.equal(helpers.runDurationSeconds(run), null);
  assert.equal(helpers.taskDurationSeconds(run.tasks[0], run.events), 120);
  assert.equal(helpers.taskDurationSeconds({ ...run.tasks[0], id: "missing" }, run.events), null);
});

test("timeline follows persisted sequence and not-run tests have no fake totals", () => {
  assert.deepEqual(helpers.orderedEvents(run.events).map((event) => event.sequence), [1, 2, 3]);
  assert.equal(helpers.testingTotals(run), null);
  assert.equal(helpers.validationLabel(run), "Tests not run");
  assert.deepEqual(helpers.taskTypeCounts(run), [{ label: "frontend", count: 1 }, { label: "testing", count: 1 }]);
});

test("report links preserve exact run, task, and file identity and reject unsafe return targets", () => {
  const runId = "123e4567-e89b-42d3-a456-426614174000";
  assert.equal(helpers.isReportRunId(runId), true);
  assert.equal(helpers.isReportRunId("latest"), false);
  const target = helpers.reportWorkflowUrl({ id: runId, repository_id: "repo id", issue_number: 6 }, "diff", "T2", "app/Main Activity.kt");
  const url = new NodeURL(target, "https://devpilot.local");
  assert.equal(url.searchParams.get("runId"), runId);
  assert.equal(url.searchParams.get("task"), "T2");
  assert.equal(url.searchParams.get("file"), "app/Main Activity.kt");
  assert.equal(helpers.safeReportsReturnTarget("/reports?status=failed&page=2"), "/reports?status=failed&page=2");
  assert.equal(helpers.safeReportsReturnTarget("//attacker.example"), "/reports");
  assert.equal(helpers.safeReportsReturnTarget("/issues"), "/reports");
});

test("consecutive retry events are grouped without deleting their timestamps", () => {
  const events = [
    { sequence: 1, agent: "Review", stage: "review", status: "failed", message: "Provider unavailable", created_at: "2026-10-20T10:00:00Z" },
    { sequence: 2, agent: "Review", stage: "review", status: "failed", message: "Provider unavailable", created_at: "2026-10-20T10:01:00Z" },
    { sequence: 3, agent: "Review", stage: "review", status: "completed", message: "Review saved", created_at: "2026-10-20T10:02:00Z" },
  ];
  const groups = helpers.groupedTimelineEvents(events);
  assert.equal(groups.length, 2);
  assert.deepEqual(groups[0].events.map((event) => event.sequence), [1, 2]);
  assert.equal(groups[1].events[0].message, "Review saved");
});

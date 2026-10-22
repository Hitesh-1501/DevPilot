import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";
import { fileURLToPath, pathToFileURL } from "node:url";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

const output = await mkdtemp(path.join(tmpdir(), "devpilot-notifications-"));
await build({ entryPoints: [fileURLToPath(import.meta.resolve("./notificationPresentation.ts"))], outfile: path.join(output, "module.mjs"), bundle: true, platform: "node", format: "esm" });
const helpers = await import(pathToFileURL(path.join(output, "module.mjs")));
test.after(() => rm(output, { recursive: true, force: true }));

test("failure and approval counts use explicit persisted kinds", () => {
  assert.equal(helpers.isFailureNotification("workflow_failed"), true);
  assert.equal(helpers.isFailureNotification("workflow_completed"), false);
  assert.equal(helpers.isApprovalNotification("plan_approved"), true);
  assert.equal(helpers.isApprovalNotification("workflow_published"), false);
});

test("supported notification categories do not invent a review category", () => {
  assert.equal(helpers.notificationCategory("coding_task_completed"), "workflow");
  assert.equal(helpers.notificationCategory("plan_rejected"), "plan");
  assert.equal(helpers.notificationCategory("workflow_published"), "publication");
  assert.equal(helpers.notificationCategory("unknown"), "other");
});

test("destination validation and relative time are deterministic", () => {
  assert.equal(helpers.safeNotificationDestination("/issues/repo/3"), "/issues/repo/3");
  assert.equal(helpers.safeNotificationDestination("//example.test"), null);
  assert.equal(helpers.safeNotificationDestination("https://example.test"), null);
  assert.equal(helpers.relativeNotificationTime("2026-10-22T10:00:00Z", Date.parse("2026-10-22T11:30:00Z")), "1h ago");
});

test("read state update preserves other notifications", () => {
  const items = [{ id: "1", is_read: false, read_at: null }, { id: "2", is_read: false, read_at: null }];
  const updated = helpers.updateNotificationRead(items, "1");
  assert.equal(updated[0].is_read, true);
  assert.equal(updated[1].is_read, false);
});

test("date presets create bounded server filter dates", () => {
  const now = new Date("2026-10-22T12:00:00Z");
  assert.equal(helpers.notificationDateFrom("all", now), undefined);
  assert.equal(helpers.notificationDateFrom("7", now), "2026-10-16");
  assert.equal(helpers.notificationDateFrom("30", now), "2026-09-23");
});

import assert from "node:assert/strict";
import test from "node:test";
import { formatDuration, formatStage, formatStatus, reportStatusTone, trendPath } from "./reportPresentation.ts";

test("duration only formats measured non-negative values", () => {
  assert.equal(formatDuration(null), "Unavailable");
  assert.equal(formatDuration(-1), "Unavailable");
  assert.equal(formatDuration(42), "42s");
  assert.equal(formatDuration(125), "2m");
  assert.equal(formatDuration(3720), "1h 2m");
});

test("saved workflow states keep distinct labels and tones", () => {
  assert.equal(formatStatus("ready_for_execution"), "Ready For Execution");
  assert.equal(formatStatus("not_run"), "Not run");
  assert.equal(formatStage(null), "Not started");
  assert.equal(formatStage("coding"), "Coding Agent");
  assert.equal(reportStatusTone("failed"), "failed");
  assert.equal(reportStatusTone("cancelled"), "cancelled");
  assert.equal(reportStatusTone("unknown"), "neutral");
});

test("trend needs two real dated points and preserves endpoints", () => {
  assert.equal(trendPath([{ date: "2026-10-01", successful: 1 }]), null);
  const path = trendPath([
    { date: "2026-10-01", successful: 0 },
    { date: "2026-10-02", successful: 2 },
  ]);
  assert.equal(path.points[0].x, 35);
  assert.equal(path.lastX, 600);
  assert.match(path.line, /^M 35 155 L 600 30$/);
});

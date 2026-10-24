import assert from "node:assert/strict";
import test from "node:test";
import { copyTextWithFeedback } from "./actionFeedback.ts";

test("clipboard success is announced only after the write resolves", async () => {
  let resolveWrite;
  const result = copyTextWithFeedback("patch", "Copied.", "Failed.", { writeText: () => new Promise((resolve) => { resolveWrite = resolve; }) });
  let settled = false;
  void result.then(() => { settled = true; });
  await Promise.resolve();
  assert.equal(settled, false);
  resolveWrite();
  assert.deepEqual(await result, { tone: "success", message: "Copied." });
});

test("clipboard rejection produces failure feedback", async () => {
  const result = await copyTextWithFeedback("patch", "Copied.", "Failed.", { writeText: async () => { throw new Error("denied"); } });
  assert.deepEqual(result, { tone: "error", message: "Failed." });
});

import assert from "node:assert/strict";
import test from "node:test";
import { diffCounts, inspectFilePatch, parseUnifiedDiff } from "./unifiedDiff.ts";

const patch = (body, oldRange = "1,2", newRange = "1,2") =>
  `--- a/src/file.ts\n+++ b/src/file.ts\n@@ -${oldRange} +${newRange} @@\n${body}`;

test("created file has additions with new line numbers only", () => {
  const lines = parseUnifiedDiff(patch("+first\n+second\n", "0,0", "1,2"));
  assert.deepEqual(lines.filter((line) => line.kind === "add").map((line) => [line.oldNumber, line.newNumber]), [[null, 1], [null, 2]]);
  assert.deepEqual(diffCounts(patch("+first\n+second\n", "0,0", "1,2")), { added: 2, removed: 0 });
});

test("modified file shows removal, addition and unchanged context", () => {
  const lines = parseUnifiedDiff(patch(" same\n-old\n+new\n"));
  assert.deepEqual(lines.slice(3).map((line) => [line.kind, line.oldNumber, line.newNumber]), [
    ["context", 1, 1], ["delete", 2, null], ["add", null, 2],
  ]);
});

test("deleted file has removals only", () => {
  assert.deepEqual(diffCounts(patch("-old\n", "1", "0,0")), { added: 0, removed: 1 });
});

test("multiple hunks reset old and new numbers", () => {
  const lines = parseUnifiedDiff(`${patch("-a\n+b\n", "4", "4")}@@ -20,2 +21,2 @@\n context\n-old\n+new\n`);
  assert.deepEqual(lines.filter((line) => line.kind === "add").map((line) => line.newNumber), [4, 22]);
  assert.deepEqual(lines.filter((line) => line.kind === "delete").map((line) => line.oldNumber), [4, 21]);
});

test("long lines stay intact and multiple files count independently", () => {
  const long = "x".repeat(500);
  assert.equal(parseUnifiedDiff(patch(`+${long}\n`, "0,0", "1"))[3].text, `+${long}`);
  const counts = [patch("-a\n+b\n"), patch("+c\n", "0,0", "1")].map(diffCounts);
  assert.deepEqual(counts, [{ added: 1, removed: 1 }, { added: 1, removed: 0 }]);
});

test("missing patch is empty and newline notices have no line number", () => {
  assert.deepEqual(parseUnifiedDiff(null), []);
  const lines = parseUnifiedDiff(patch("-old\n\\ No newline at end of file\n+new\n"));
  assert.equal(lines.find((line) => line.kind === "notice")?.newNumber, null);
});


test("Kotlin behavioral replacement and removed variable preserve both line numbers", () => {
  const fixturePatch = "--- a/MainActivity.kt\n+++ b/MainActivity.kt\n@@ -1,4 +1,4 @@\n fun minutes(days: Long): Long {\n-    val unused = 0\n-    return days * 24\n+    require(days >= 0)\n+    return days * 24 * 60\n }\n";
  const lines = parseUnifiedDiff(fixturePatch);
  assert.deepEqual(lines.filter(line => line.kind === "delete").map(line => [line.oldNumber, line.newNumber]), [[2, null], [3, null]]);
  assert.deepEqual(lines.filter(line => line.kind === "add").map(line => [line.oldNumber, line.newNumber]), [[null, 2], [null, 3]]);
  assert.deepEqual(diffCounts(fixturePatch), {added: 2, removed: 2});
});


test("source lines resembling file headers inside a hunk remain additions/removals", () => {
  const saved = patch("--- old\n+++ new\n", "1", "1");
  assert.deepEqual(diffCounts(saved), {added: 1, removed: 1});
  assert.equal(inspectFilePatch(saved, "src/file.ts", "modify").valid, true);
});

test("display validation checks hunk counts, paths and actions", () => {
  assert.equal(inspectFilePatch(patch("-old\n+new\n", "1", "1"), "src/file.ts", "modify").valid, true);
  assert.equal(inspectFilePatch(patch("+new\n", "0,0", "1"), "src/file.ts", "create").valid, true);
  assert.equal(inspectFilePatch("--- /dev/null\n+++ b/new.kt\n@@ -0,0 +1 @@\n+val answer = 42\n", "new.kt", "create").valid, true);
  assert.equal(inspectFilePatch("--- a/old.kt\n+++ /dev/null\n@@ -1 +0,0 @@\n-val old = 0\n", "old.kt", "delete").valid, true);
  assert.equal(inspectFilePatch(null, "src/file.ts", "modify").valid, false);
  assert.equal(inspectFilePatch(patch("-old\n+new\n"), "src/file.ts", "modify").valid, false);
  assert.equal(inspectFilePatch(patch("-old\n+new\n", "1", "1"), "different.ts", "modify").valid, false);
});

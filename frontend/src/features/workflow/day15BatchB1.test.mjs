import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = (relativePath) => readFile(new URL(relativePath, import.meta.url), "utf8");

test("coding proposals are labelled as local intent rather than remote branches", async () => {
  const api = await source("./api/workflowApi.ts");
  const viewer = await source("./components/CodeChangeViewer.tsx");

  assert.match(api, /"proposed_local"/);
  assert.match(viewer, /Proposed publication branch:/);
  assert.match(viewer, /Local proposal metadata · remote branch not created/);
  assert.match(viewer, /branch\?\.status === "created_remote"/);
  assert.match(viewer, /branch\?\.status === "existing_remote"/);
});


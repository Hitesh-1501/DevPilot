import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { URL } from "node:url";
import ts from "typescript";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

async function importTypeScript(relativePath) {
  const source = await read(relativePath);
  const output = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(output).toString("base64")}`);
}

test("repository picker uses one native radio group without incomplete listbox roles", async () => {
  const page = await read("../onboarding/pages/RepositoryAccessPage.tsx");
  const styles = await read("../onboarding/styles/repository-access.css");

  assert.match(page, /<fieldset[\s\S]*aria-describedby="repository-picker-instructions"[\s\S]*disabled=\{loading\}/);
  assert.match(page, /type="radio"[\s\S]*name="selected-repository"[\s\S]*checked=\{selected\}[\s\S]*onChange=/);
  assert.match(page, /Use Tab to enter the repository choices and the arrow keys/);
  assert.doesNotMatch(page, /role="listbox"|role="option"/);
  assert.match(styles, /\.repository-option:focus-within/);
  assert.match(styles, /\.repository-option__input\{/);
});

test("reports expose active header sort state and deterministic next actions for every supported key", async () => {
  const { nextReportsSort, reportsAriaSort, reportsSortActionLabel } = await importTypeScript("./utils/reportsUrlState.ts");
  const page = await read("./pages/ReportsPage.tsx");
  const keys = ["issue", "status", "started", "updated"];

  for (const key of keys) {
    const inactive = { sortBy: key === "issue" ? "status" : "issue", sortDirection: "desc" };
    assert.equal(reportsAriaSort(key, inactive), undefined);
    assert.deepEqual(nextReportsSort(inactive, key), { sortBy: key, sortDirection: "asc" });
    assert.equal(reportsAriaSort(key, { sortBy: key, sortDirection: "asc" }), "ascending");
    assert.deepEqual(nextReportsSort({ sortBy: key, sortDirection: "asc" }, key), { sortBy: key, sortDirection: "desc" });
    assert.equal(reportsAriaSort(key, { sortBy: key, sortDirection: "desc" }), "descending");
    assert.match(reportsSortActionLabel(key, key, { sortBy: key, sortDirection: "desc" }), /ascending$/);
    assert.match(page, new RegExp(`aria-sort=\\{reportsAriaSort\\("${key}"`));
  }
  assert.match(page, /if \(loading\) return;[\s\S]*nextReportsSort/);
  assert.match(page, /type="button" disabled=\{loading\} aria-label=\{reportsSortActionLabel/);
});

test("notification tabs have one dynamically labelled tabpanel and complete roving keys", async () => {
  const page = await read("./pages/NotificationsPage.tsx");
  const { rovingIndexForKey } = await importTypeScript("../../utils/keyboard.ts");

  assert.match(page, /role="tablist" aria-label="Notification category"/);
  assert.match(page, /role="tab" aria-selected=\{activeTab === tab\.value\}/);
  assert.match(page, /aria-controls="notification-feed-panel"/);
  assert.match(page, /id="notification-feed-panel"[\s\S]*role="tabpanel"[\s\S]*tabIndex=\{0\}[\s\S]*aria-labelledby=\{`notification-tab-\$\{activeTab\}`\}/);
  assert.equal(rovingIndexForKey(1, "ArrowRight", 5), 2);
  assert.equal(rovingIndexForKey(1, "ArrowLeft", 5), 0);
  assert.equal(rovingIndexForKey(3, "Home", 5), 0);
  assert.equal(rovingIndexForKey(1, "End", 5), 4);
  assert.equal(rovingIndexForKey(1, "Enter", 5), null);
});

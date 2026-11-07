import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { URL } from "node:url";
import ts from "typescript";

async function loadRepositorySearchUtilities() {
  const url = new URL("./utils/repositorySearch.ts", import.meta.url);
  const source = await readFile(url, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);
}

test("repository suggestions start at two trimmed characters", async () => {
  const { shouldLoadRepositorySuggestions } = await loadRepositorySearchUtilities();
  assert.equal(shouldLoadRepositorySuggestions(""), false);
  assert.equal(shouldLoadRepositorySuggestions(" a "), false);
  assert.equal(shouldLoadRepositorySuggestions(" AB "), true);
  assert.equal(shouldLoadRepositorySuggestions("owner/repo"), true);
});

test("repository suggestion arrows wrap predictably", async () => {
  const { nextRepositorySuggestionIndex } = await loadRepositorySearchUtilities();
  assert.equal(nextRepositorySuggestionIndex(-1, "ArrowDown", 3), 0);
  assert.equal(nextRepositorySuggestionIndex(2, "ArrowDown", 3), 0);
  assert.equal(nextRepositorySuggestionIndex(0, "ArrowUp", 3), 2);
  assert.equal(nextRepositorySuggestionIndex(1, "ArrowUp", 3), 0);
  assert.equal(nextRepositorySuggestionIndex(0, "ArrowDown", 0), -1);
});

test("shared suggestions are bounded, abortable and account scoped", async () => {
  const source = await readFile(new URL("./components/RepositorySearchBox.tsx", import.meta.url), "utf8");
  assert.match(source, /const SUGGESTION_LIMIT = 8/);
  assert.match(source, /getRepositories\(1, SUGGESTION_LIMIT, normalized/);
  assert.match(source, /controller\.current\?\.abort\(\)/);
  assert.match(source, /context !== requestId\.current/);
  assert.match(source, /\[accountId\]/);
  assert.match(source, /ArrowDown/);
  assert.match(source, /ArrowUp/);
  assert.match(source, /Escape/);
  assert.match(source, /role="combobox"/);
  assert.match(source, /role="listbox"/);
});

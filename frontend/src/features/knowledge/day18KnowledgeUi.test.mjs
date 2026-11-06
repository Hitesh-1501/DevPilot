import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

test("knowledge API remains repository scoped and exposes no execution endpoint", async () => {
  const api = await read("./api/knowledgeApi.ts");
  assert.match(api, /authenticatedClient\.get<KnowledgeSearchResponse>\("\/knowledge"/);
  assert.match(api, /repository_id: repositoryId/);
  assert.match(api, /similar-solutions/);
  assert.match(api, /reusable-context/);
  assert.doesNotMatch(api, /\/analyze|engineering-plan|workflow\/start|publish/);
});

test("knowledge page defines loading, empty, error, policy and unavailable states", async () => {
  const page = await read("./pages/KnowledgeBasePage.tsx");
  for (const evidence of [
    "KnowledgeSkeleton",
    "No matching knowledge",
    "Knowledge search failed",
    "Private knowledge is disabled",
    "Repository access is unavailable",
    "Retry",
  ]) assert.match(page, new RegExp(evidence));
  assert.match(page, /getAllStoredRepositories\(\)/);
  assert.match(page, /searchKnowledge\(repositoryId, query, 10\)/);
  assert.match(page, /requestId\.current/);
  assert.match(page, /requestId\.current \+= 1;[\s\S]*setLoading\(false\);[\s\S]*\}, \[repositoryId\]\)/);
});

test("knowledge detail renders exact report, issue and evidence provenance", async () => {
  const page = await read("./pages/KnowledgeBasePage.tsx");
  assert.match(page, /to={`\/reports\/\$\{selectedItem\.workflow_id\}`}/);
  assert.match(page, /Source issue #/);
  assert.match(page, /selectedItem\.provenance\.map/);
  assert.match(page, /selectedItem\.evidence_digest/);
  assert.match(page, /Untrusted supplemental context/);
});

test("responsive knowledge CSS covers tablet, mobile and reduced motion", async () => {
  const styles = await read("./styles/knowledge.css");
  assert.match(styles, /@media\(max-width:1050px\)/);
  assert.match(styles, /@media\(max-width:760px\)/);
  assert.match(styles, /@media\(max-width:430px\)/);
  assert.match(styles, /prefers-reduced-motion:reduce/);
  assert.match(styles, /overflow-wrap:anywhere/);
});

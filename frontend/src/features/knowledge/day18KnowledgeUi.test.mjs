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

test("knowledge page uses separate abortable repository and knowledge lifecycles", async () => {
  const page = await read("./pages/KnowledgeBasePage.tsx");
  const api = await read("./api/knowledgeApi.ts");
  for (const evidence of [
    "KnowledgeSkeleton",
    "No knowledge records found",
    "Unable to load knowledge base",
    "Request timed out",
    "Private knowledge is disabled",
    "Repository access is unavailable",
    "Retry",
  ]) assert.match(page, new RegExp(evidence));
  assert.match(page, /type KnowledgeLoadState = "loading" \| "success" \| "empty" \| "error" \| "timeout"/);
  assert.match(page, /const repositoryRequestId = useRef\(0\)/);
  assert.match(page, /const knowledgeRequestId = useRef\(0\)/);
  assert.match(page, /repositoryController\.current\?\.abort\(\)/);
  assert.match(page, /knowledgeController\.current\?\.abort\(\)/);
  assert.doesNotMatch(page, /const requestId = useRef/);
  assert.match(page, /getAllStoredRepositories\(undefined, \{ signal: controller\.signal, timeout: 12000 \}\)/);
  assert.match(page, /searchKnowledge\(repositoryId, query, 10, controller\.signal\)/);
  assert.match(api, /signal\?: AbortSignal/);
  assert.match(api, /timeout: 12000/);
});

test("every knowledge request settles to success empty error or timeout", async () => {
  const page = await read("./pages/KnowledgeBasePage.tsx");
  assert.match(page, /setKnowledgeState\(usableItems\.length \? "success" : "empty"\)/);
  assert.match(page, /setKnowledgeState\(classification\.kind === "timeout" \? "timeout" : "error"\)/);
  assert.match(page, /knowledgeState === "loading"/);
  assert.match(page, /knowledgeState === "success"/);
  assert.match(page, /knowledgeState === "empty"/);
  assert.match(page, /knowledgeState === "error"/);
  assert.match(page, /knowledgeState === "timeout"/);
  assert.match(page, /void runSearch\(urlQuery, false\)/);
});

test("empty error and timeout states expose safe recovery actions", async () => {
  const page = await read("./pages/KnowledgeBasePage.tsx");
  assert.match(page, /Approved reusable solutions will appear here after successful workflow completion/);
  assert.match(page, /to="\/reports">Go to Reports/);
  assert.match(page, /to="\/issues">Analyze Issue/);
  assert.match(page, /title="Unable to load knowledge base"/);
  assert.match(page, /title="Request timed out"/);
  assert.match(page, /onClick=\{\(\) => void runSearch\(queryInput\)\}/);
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
  assert.match(styles, /knowledge-state__visual/);
  assert.match(styles, /knowledge-state--timeout/);
});

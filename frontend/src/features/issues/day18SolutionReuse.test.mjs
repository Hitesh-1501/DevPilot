import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

test("similar solutions require explicit lookup and explicit context application", async () => {
  const panel = await read("./components/SimilarSolutionsPanel.tsx");
  assert.match(panel, /Find Similar Solutions/);
  assert.match(panel, /findSimilarSolutions\(repositoryId, issueNumber, 5\)/);
  assert.match(panel, /selectReusableKnowledge\(repositoryId, issueNumber, selected\)/);
  assert.match(panel, /Use selected context/);
  assert.match(panel, /No AI call/);
  assert.doesNotMatch(panel, /analyzeIssue|generateEngineeringPlan|startWorkflow/);
});

test("selection is bounded to three and duplicate requests are suppressed", async () => {
  const panel = await read("./components/SimilarSolutionsPanel.tsx");
  assert.match(panel, /current\.length < 3/);
  assert.match(panel, /selected\.length >= 3/);
  assert.match(panel, /if \(inFlight\.current \|\| disabled\) return/);
  assert.match(panel, /if \(inFlight\.current \|\| disabled \|\| selected\.length === 0\) return/);
});

test("late issue responses are ignored and route changes clear applied context", async () => {
  const panel = await read("./components/SimilarSolutionsPanel.tsx");
  assert.match(panel, /requestContext\.current \+= 1/);
  assert.match(panel, /if \(context !== requestContext\.current\) return/);
  assert.match(panel, /\[repositoryId, issueNumber, onApplied\]/);
  assert.match(panel, /onApplied\(\[\]\)/);
});

test("analysis receives only explicitly applied knowledge IDs and shows saved evidence", async () => {
  const page = await read("./pages/AIAnalysisPage.tsx");
  const api = await read("./api/analysisApi.ts");
  assert.match(page, /const \[reusableKnowledgeIds, setReusableKnowledgeIds\]/);
  assert.match(page, /analyzeIssue\(repositoryId, Number\(issueNumber\), privateAuthorization\?\.authorization_id \?\? null, reusableKnowledgeIds\)/);
  assert.match(page, /analysis\.reusable_knowledge\?\.length > 0/);
  assert.match(api, /reusable_knowledge_ids: reusableKnowledgeIds/);
});

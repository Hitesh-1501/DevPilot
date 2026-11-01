import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = () => readFile(new URL("./pages/AIAnalysisPage.tsx", import.meta.url), "utf8");

test("private disclosure prevents duplicate authorization submissions", async () => {
  const page = await source();
  assert.match(page, /const authorizationInFlight = useRef<number \| null>\(null\)/);
  assert.match(page, /if \(authorizationInFlight\.current === context \|\| analyzing \|\| planning\) return/);
  assert.match(page, /authorizationInFlight\.current = context/);
  assert.match(page, /authorizationInFlight\.current === context\) authorizationInFlight\.current = null/);
});

test("late private authorization responses cannot overwrite repository navigation", async () => {
  const page = await source();
  assert.match(page, /const context = requestContext\.current;[\s\S]*acceptPrivateAIDataAuthorization\(repositoryId\)/);
  assert.match(page, /if \(context !== requestContext\.current\) return;[\s\S]*setPrivateAuthorization\(authorization\)/);
  assert.match(page, /setPrivateAuthorization\(null\)/);
  assert.match(page, /if \(context === requestContext\.current\) setAuthorizingPrivateData\(false\)/);
});

test("repository navigation loads disclosure state without executing AI", async () => {
  const page = await source();
  const loadingEffect = page.match(/useEffect\(\(\) => \{[\s\S]*?\}, \[repositoryId, issueNumber, reload\]\);/)?.[0] ?? "";
  assert.match(loadingEffect, /getPrivateAIDataAuthorization\(repositoryId\)/);
  assert.doesNotMatch(loadingEffect, /analyzeIssue\(/);
  assert.doesNotMatch(loadingEffect, /acceptPrivateAIDataAuthorization\(/);
});

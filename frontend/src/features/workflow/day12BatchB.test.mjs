import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = (relativePath) => readFile(new URL(relativePath, import.meta.url), "utf8");

test("publication panels are remounted for the exact selected run", async () => {
  const page = await source("./pages/WorkflowPage.tsx");
  const panel = await source("./components/PublicationPanel.tsx");
  const hooks = await source("./hooks/useWorkflows.ts");
  assert.match(page, /key=\{`\$\{run\.id\}:publication`\}/);
  assert.match(page, /key=\{`\$\{run\.id\}:documentation`\}/);
  assert.match(page, /runId=\{run\.id\}/);
  assert.match(panel, /useState\(false\)/);
  assert.match(panel, /useState\(""\)/);
  assert.match(panel, /usePublicationActions\(runId\)/);
  assert.match(hooks, /setQueryData\(workflowKeys\.publication\(runId\), data\)/);
});

test("repository access is read-only on mount and sync is explicit and duplicate guarded", async () => {
  const page = await source("../onboarding/pages/RepositoryAccessPage.tsx");
  const api = await source("../onboarding/api/githubApi.ts");
  assert.match(page, /const syncInFlight = useRef\(false\)/);
  assert.match(page, /if \(syncInFlight\.current\) return/);
  assert.match(page, /await syncRepositories\(continuationPage \?\? 1\)/);
  assert.match(page, /await Promise\.all\(\[\s*getAllStoredRepositories\(\),\s*getGitHubConnectionStatus\(\)/);
  assert.match(page, /onClick=\{\(\) => void syncAndReload\(\)\}/);
  assert.match(page, /if \(selectedRepository && !selectedStillExists\) setSelectedRepository\(null\)/);
  assert.match(page, /setSyncError\(classifyApiError/);
  assert.match(page, /Saved repositories remain available/);
  assert.match(page, /syncInFlight\.current = false/);
  assert.match(page, /useEffect\(\(\) => \{\s*void loadRepositories\(\)/);
  assert.doesNotMatch(page, /useEffect\([\s\S]{0,180}syncAndReload/);
  assert.doesNotMatch(api.match(/export const getAllRepositories[\s\S]*?\n\};/)?.[0] ?? "", /syncRepositories\(/);
});

test("analysis, plan and workflow expose pinned branch identity", async () => {
  const analysisApi = await source("../issues/api/analysisApi.ts");
  const planApi = await source("../issues/api/engineeringPlanApi.ts");
  const workflowApi = await source("./api/workflowApi.ts");
  const planPage = await source("../issues/pages/EngineeringPlanPage.tsx");
  const start = await source("./components/WorkflowStart.tsx");
  for (const contract of [analysisApi, planApi, workflowApi]) {
    assert.match(contract, /source_branch: string \| null/);
    assert.match(contract, /source_revision: string \| null/);
  }
  assert.match(planPage, /plan\.source_branch/);
  assert.match(start, /plan\?\.source_branch/);
});

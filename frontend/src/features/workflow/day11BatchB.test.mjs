import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = (relativePath) => readFile(new URL(relativePath, import.meta.url), "utf8");

test("analysis and plan working visuals are tied to real pending flags", async () => {
  const analysis = await source("../issues/pages/AIAnalysisPage.tsx");
  const plan = await source("../issues/pages/EngineeringPlanPage.tsx");
  assert.match(analysis, /!planning && running && <AIWorkingState/);
  assert.match(analysis, /disabled=\{running \|\| planning\}/);
  assert.match(plan, /operationBusy && <PlanGenerationState/);
  assert.match(plan, /mutationInFlight\.current/);
});

test("approval states remain distinct and never auto-approve", async () => {
  const plan = await source("../issues/pages/EngineeringPlanPage.tsx");
  assert.match(plan, /approval_status === "awaiting_approval"/);
  assert.match(plan, /approval_status === "approved"/);
  assert.match(plan, /approveEngineeringPlan/);
  assert.doesNotMatch(plan, /useEffect\([\s\S]{0,220}approveEngineeringPlan/);
});

test("workflow navigation remains selection-only and running animation uses persisted current state", async () => {
  const workspace = await source("./components/WorkflowWorkspace.tsx");
  const styles = await source("./styles/workflow-workspace.css");
  assert.match(workspace, /onClick=\{\(\) => \{ setMobileOpen\(false\); onSelect\(item\.view\); \}\}/);
  assert.match(workspace, /data-current=\{stage\.current\}/);
  assert.match(styles, /data-state="running"\]\[data-current="true"/);
  assert.match(styles, /data-newly-completed="true"/);
});

test("blocked failed and cancelled states do not use running motion", async () => {
  const styles = await source("./styles/workflow-workspace.css");
  assert.doesNotMatch(styles, /data-state="(?:blocked|failed|cancelled)"[^\n{]*animation/);
});

test("Batch B motion has reduced-motion alternatives", async () => {
  for (const stylesheet of ["../../styles/ai-working-state.css", "../issues/styles/analysis-plan-workspace.css", "./styles/workflow-workspace.css", "./styles/workflow-coding.css"]) {
    assert.match(await source(stylesheet), /prefers-reduced-motion\s*:\s*reduce/);
  }
});

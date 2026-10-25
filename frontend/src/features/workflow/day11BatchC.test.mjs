import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = (relativePath) => readFile(new URL(relativePath, import.meta.url), "utf8");

test("post-change working feedback is tied to the explicit mutation and permanent failures cannot retry", async () => {
  const page = await source("./pages/WorkflowPage.tsx");
  assert.match(page, /running \? <AIWorkingState heading="Processing post-change validation"/);
  assert.match(page, /disabled=\{result\?\.error_retryable === false\}/);
  assert.match(page, /AI_PROVIDER_BILLING_REQUIRED|error_code/);
  assert.match(page, /getApiErrorMessage\(postChange\.error/);
  assert.doesNotMatch(page, /useEffect\([\s\S]{0,300}onRun/);
});

test("publication success requires the persisted pr_created status", async () => {
  const publication = await source("./components/PublicationPanel.tsx");
  assert.match(publication, /publication\?\.status === "pr_created"/);
  assert.match(publication, /previousPublicationStatus\.current !== "pr_created" && nextStatus === "pr_created"/);
  assert.doesNotMatch(publication, /setNewlyPublished\(true\)/);
});

test("publication remains explicit and navigation never invokes the write mutation", async () => {
  const publication = await source("./components/PublicationPanel.tsx");
  assert.match(publication, /confirmation !== "PUBLISH"/);
  assert.match(publication, /onClick=\{\(\) => setPublishDialogOpen\(true\)\}/);
  assert.match(publication, /onConfirm=\{\(\) => \{/);
  assert.match(publication, /actions\.publish\.mutate\(publication\.approval_digest\)/);
  assert.doesNotMatch(publication, /useEffect\([\s\S]{0,300}actions\.publish\.mutate/);
});

test("uncertain publication uses reconciliation without replaying publication", async () => {
  const publication = await source("./components/PublicationPanel.tsx");
  assert.match(publication, /status === "needs_reconciliation"/);
  assert.match(publication, /actions\.reconcile\.mutate\(publication\.approval_digest\)/);
  assert.match(publication, /This does not repeat the original publication mutation/);
});

test("diff selection preserves exact patch content and does not animate individual lines", async () => {
  const viewer = await source("./components/WorkflowCodeReview.tsx");
  const styles = await source("./styles/workflow-coding.css");
  assert.match(viewer, /parseUnifiedDiff\(file\.patch\)/);
  assert.match(viewer, /key=\{`\$\{task\.id\}:\$\{file\.path\}`\}/);
  assert.match(styles, /workflow-diff-main--revealed/);
  assert.doesNotMatch(styles, /workflow-diff__row[^\n{]*animation/);
});

test("Batch C post-change and diff motion supports reduced motion", async () => {
  for (const stylesheet of ["./styles/workflow-workspace.css", "./styles/workflow-coding.css", "../onboarding/styles/dialog.css"]) {
    const css = await source(stylesheet);
    assert.match(css, /prefers-reduced-motion\s*:\s*reduce/);
  }
});

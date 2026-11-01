import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = (relativePath) => readFile(new URL(relativePath, import.meta.url), "utf8");

test("private publication failures preserve actionable, allowlisted recovery messages", async () => {
  const utility = await source("./utils/publicationError.ts");
  const panel = await source("./components/PublicationPanel.tsx");
  for (const code of [
    "PRIVATE_REPOSITORY_SCOPE_REQUIRED",
    "GITHUB_REAUTHORIZATION_REQUIRED",
    "GITHUB_REPOSITORY_WRITE_DENIED",
    "GITHUB_PROTECTED_BRANCH",
    "PUBLICATION_SOURCE_CHANGED",
    "PUBLICATION_BRANCH_MISMATCH",
  ]) assert.match(utility, new RegExp(code));
  assert.match(panel, /getPublicationErrorMessage/);
  assert.match(panel, /getSavedPublicationRecovery\(publication\?\.error_code\)/);
  assert.match(panel, /role="alert"/);
});

test("publication remains explicitly approved and confirmed before any write", async () => {
  const panel = await source("./components/PublicationPanel.tsx");
  assert.match(panel, /confirmation !== "PUBLISH"/);
  assert.match(panel, /Approve exact publication/);
  assert.match(panel, /setPublishDialogOpen\(true\)/);
  assert.match(panel, /actions\.publish\.mutate\(publication\.approval_digest\)/);
  assert.doesNotMatch(panel, /useEffect\([\s\S]{0,300}actions\.publish\.mutate/);
});

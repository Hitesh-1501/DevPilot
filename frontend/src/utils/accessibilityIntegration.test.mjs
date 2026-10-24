import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = async (path) => readFile(new URL(path, import.meta.url), "utf8");

test("shared styles provide focus visibility and reduced-motion coverage", async () => {
  const css = await source("../styles/globals.css");
  assert.match(css, /:focus-visible/);
  assert.match(css, /prefers-reduced-motion:\s*reduce/);
  assert.match(css, /animation-duration:\s*\.01ms\s*!important/);
  assert.match(css, /transition-duration:\s*\.01ms\s*!important/);
});

test("final publication uses the keyboard-safe confirmation dialog", async () => {
  const publication = await source("../features/workflow/components/PublicationPanel.tsx");
  const dialog = await source("../features/onboarding/components/ConfirmDialog.tsx");
  assert.match(publication, /setPublishDialogOpen\(true\)/);
  assert.match(publication, /<ConfirmDialog/);
  assert.match(dialog, /role="alertdialog"/);
  assert.match(dialog, /trapTabKey\(event\.nativeEvent/);
  assert.match(dialog, /event\.key === "Escape"/);
});

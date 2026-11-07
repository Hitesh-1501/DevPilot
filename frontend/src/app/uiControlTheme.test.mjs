import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { URL } from "node:url";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

test("search inputs suppress their inner focus ring while the containing control owns focus", async () => {
  const css = await read("../styles/product-ui.css");
  assert.match(css, /input:focus-visible\s*\{[\s\S]*?outline:\s*0\s*!important/);
  assert.match(css, /:focus-within\s*\{[\s\S]*?box-shadow:/);
  for (const selector of ["repositories-search", "repository-search", "issues-search", "workflow-index__search", "knowledge-search", "workflow-diff-search"]) {
    assert.ok(css.includes(`.${selector}`), `${selector} should use the shared focus contract`);
  }
});

test("workflow sorting uses the dark themed popup instead of a native select", async () => {
  const [page, control, css] = await Promise.all([
    read("../features/workflow/pages/WorkflowsListPage.tsx"),
    read("../components/ThemedSelect.tsx"),
    read("../styles/product-ui.css"),
  ]);
  assert.match(page, /<ThemedSelect ariaLabel="Sort workflows"/);
  assert.doesNotMatch(page, /workflow-index__sort"><span>Sort<\/span><select/);
  assert.match(control, /role="listbox"/);
  assert.match(control, /event\.key === "Escape"/);
  assert.match(css, /\.themed-select__menu[\s\S]*?background:#0b1625/);
});

test("reports date filters use the DevPilot calendar and preserve date validation", async () => {
  const [page, picker, css] = await Promise.all([
    read("../features/application/pages/ReportsPage.tsx"),
    read("../components/ThemedDatePicker.tsx"),
    read("../styles/product-ui.css"),
  ]);
  assert.match(page, /<ThemedDatePicker ariaLabel="From date"/);
  assert.match(page, /<ThemedDatePicker ariaLabel="To date"/);
  assert.doesNotMatch(page, /type="date"/);
  assert.match(page, /From date must be on or before To date/);
  assert.match(picker, /role="dialog"/);
  assert.match(picker, /Previous month/);
  assert.match(picker, /Today/);
  assert.match(css, /\.themed-date__popover[\s\S]*?linear-gradient/);
});

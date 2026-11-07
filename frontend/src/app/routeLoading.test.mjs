import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { URL } from "node:url";

const source = readFileSync(new URL("./App.tsx", import.meta.url), "utf8");

test("application pages are loaded as route chunks behind an accessible fallback", () => {
  assert.match(source, /lazy\(\(\) => import\("\.\.\/features\/workflow\/pages\/WorkflowPage"\)\)/);
  assert.match(source, /lazy\(\(\) => import\("\.\.\/features\/knowledge\/pages\/KnowledgeBasePage"\)\)/);
  assert.match(source, /<Suspense fallback=\{<RouteLoadingFallback \/>\}>/);
  assert.match(source, /className=\{`route-loading\$\{withinShell \? " route-loading--page" : ""\}`\} role="status" aria-live="polite"/);
  assert.match(source, /<Suspense fallback=\{<RouteLoadingFallback withinShell \/>\}>/);
});

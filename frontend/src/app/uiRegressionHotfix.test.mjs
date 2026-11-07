import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { URL } from "node:url";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const app = read("./App.tsx");
const sharedStyles = read("../styles/product-ui.css");
const applicationStyles = read("../features/application/styles/application.css");
const dashboard = read("../features/dashboard/pages/DashboardPage.tsx");
const knowledge = read("../features/knowledge/pages/KnowledgeBasePage.tsx");
const knowledgeStyles = read("../features/knowledge/styles/knowledge.css");

test("protected application routes share one persistent shell and connectivity gate", () => {
  assert.match(app, /function ProtectedAppShell\(\)/);
  assert.match(app, /<Route element=\{<ProtectedAppShell \/>\}>/);
  assert.match(app, /<Outlet \/>/);
  assert.match(app, /<Suspense fallback=\{<RouteLoadingFallback withinShell \/>\}>/);
  assert.doesNotMatch(app, /<ProtectedShell/);
  assert.match(sharedStyles, /\.route-loading--page\{min-height:calc\(100vh - var\(--app-header-height,66px\)\)/);
});

test("dashboard metric styling is available before lazy application routes load", () => {
  assert.match(dashboard, /PremiumMetricCard/);
  assert.match(sharedStyles, /\.premium-metric-card[^\n]*position:relative/);
  assert.match(sharedStyles, /\.premium-metric-card__wave[^\n]*position:absolute/);
  assert.match(sharedStyles, /\.premium-metric-card__wave path\{fill:none;stroke:currentColor/);
  assert.doesNotMatch(applicationStyles, /\/\* Shared premium summary cards \*\//);
});

test("knowledge empty and recovery actions own their route-local visual contract", () => {
  assert.match(knowledge, /className="knowledge-action knowledge-action--primary"/);
  assert.match(knowledge, /className="knowledge-action" to="\/reports">Go to Reports/);
  assert.match(knowledge, /className="knowledge-action knowledge-action--primary" to="\/issues">Analyze Issue/);
  assert.doesNotMatch(knowledge, /className="section05-button/);
  assert.match(knowledgeStyles, /\.knowledge-action\{display:inline-flex;align-items:center;justify-content:center/);
  assert.match(knowledgeStyles, /\.knowledge-action:focus-visible/);
  assert.match(knowledgeStyles, /\.knowledge-state__actions \.knowledge-action\{width:100%\}/);
});

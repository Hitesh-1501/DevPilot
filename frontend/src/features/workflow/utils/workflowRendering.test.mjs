import assert from "node:assert/strict";
import test from "node:test";
import { fileURLToPath, URL } from "node:url";
import { Buffer } from "node:buffer";
import { buildSync } from "esbuild";

// Render the actual React components with deterministic saved data; no API or AI calls.
const compiled = buildSync({
  stdin: {
    contents: `import React from "react";
      import { renderToStaticMarkup } from "react-dom/server";
      import { WorkflowStageRail, WorkflowActivityPanel, WorkflowOverview, CoordinatorView } from "../components/WorkflowWorkspace";
      export function render(view, run, selected = "overview") {
        const Component = { rail: WorkflowStageRail, activity: WorkflowActivityPanel, overview: WorkflowOverview, coordinator: CoordinatorView }[view];
        return renderToStaticMarkup(React.createElement(Component, { run, view: selected, onSelect() {}, onOpen() {} }));
      }`,
    resolveDir: fileURLToPath(new URL(".", import.meta.url)), loader: "tsx",
  },
  bundle: true, write: false, format: "esm", platform: "node", jsx: "automatic",
  banner: { js: `import { createRequire } from "node:module"; const require = createRequire(${JSON.stringify(fileURLToPath(new URL("../../../../package.json", import.meta.url)))});` },
});
const { render } = await import(`data:text/javascript;base64,${Buffer.from(compiled.outputFiles[0].text).toString("base64")}`);

function fixture(status = "ready_for_execution") {
  return {
    id: "deterministic-run", status, current_stage: "coordinator", current_task_id: "T2",
    stages: [{ key: "repository_analysis", status: "completed" }, { key: "coordinator", label: "Coordinator", status: "completed" }, { key: "task_breakdown", status: "completed" }],
    tasks: ["completed", "ready", "pending"].map((state, i) => ({
      id: `T${i + 1}`, title: `Saved task ${i + 1}`, description: "Deterministic test fixture",
      order: i + 1, status: state, type: "frontend", priority: "medium", dependencies: i ? [`T${i}`] : [],
      agent: "coding_agent", related_files: ["src/view.ts"], related_files_verified: true, authorized_create_files: [],
    })),
    events: [{ sequence: 1, stage: "coordinator", agent: "Coordinator", status: "running", message: "Saved running event", created_at: "2026-10-16T10:00:00Z" }],
  };
}

test("historical rail selection is distinct from current coding stage without changing the run", () => {
  const saved = fixture();
  const before = JSON.stringify(saved);
  const markup = render("rail", saved, "repository");
  assert.match(markup, /aria-current="page" class="is-selected "/);
  assert.match(markup, /class=" is-current"/);
  assert.match(markup, /In Progress \(1\/3\) · Current/);
  assert.equal(JSON.stringify(saved), before);
});

test("overview shows aggregate task progress and an eligible saved task", () => {
  const markup = render("overview", fixture());
  assert.match(markup, /1<span> \/ 3/);
  assert.match(markup, /Next eligible action/);
  assert.match(markup, /Saved task 2/);
  assert.match(markup, /Open current stage/);
});

test("cancelled overview offers inspection and never suggests an executable next action", () => {
  const saved = fixture("cancelled");
  assert.doesNotMatch(render("rail", saved), /is-current/);
  const markup = render("overview", saved);
  assert.match(markup, /Workflow cancelled/);
  assert.doesNotMatch(markup, /Next eligible action|Open current stage/);
});

test("coordinator queue is ordered and every task has an inspection action", () => {
  const saved = fixture();
  saved.tasks.reverse();
  const markup = render("coordinator", saved);
  assert.ok(markup.indexOf("Saved task 1") < markup.indexOf("Saved task 2"));
  assert.equal((markup.match(/Inspect task/g) ?? []).length, 3);
  assert.match(markup, /Depends on T1/);
});

test("activity rendering reflects persisted event status and missing history", () => {
  const saved = fixture();
  assert.match(render("activity", saved), /class="is-running"/);
  saved.events = [];
  assert.match(render("activity", saved), /No events have been persisted/);
});

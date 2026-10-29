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
      import { WorkflowStageRail, WorkflowActivityPanel, WorkflowOverview, CoordinatorView, RepositoryView, TasksView } from "../components/WorkflowWorkspace";
      import { CodingView } from "../components/WorkflowCoding";
      import { ChangesView, DiffView } from "../components/WorkflowCodeReview";
      import { PlanGenerationState } from "../../issues/components/PlanGenerationState";
      import { PostChangePanel } from "../components/PostChangePanel";
      import { workflowFixture } from "../../../../qa/workflowFixtures";
      export { workflowFixture };
      export function renderCoding(run, taskId = "T3") {
        return renderToStaticMarkup(React.createElement(CodingView, {run, task: run.tasks.find(task => task.id === taskId), onExecute() {}, onSelect() {}, onPlan() {}, onRefresh() {}, isExecuting: false, requestError: null}));
      }
      export function renderChanges(run, taskId) {
        return renderToStaticMarkup(React.createElement(ChangesView, {run, taskId, onDiff() {}, onAll() {}}));
      }
      export function renderDiff(run, index = 0) {
        const task = run.tasks[1];
        return renderToStaticMarkup(React.createElement(DiffView, {run, task, file: task.code_change.files[index], onSelect() {}, onBack() {}}));
      }
      export function render(view, run, selected = "overview") {
        const Component = { rail: WorkflowStageRail, activity: WorkflowActivityPanel, overview: WorkflowOverview, coordinator: CoordinatorView, repository: RepositoryView, tasks: TasksView }[view];
        return renderToStaticMarkup(React.createElement(Component, { run, view: selected, onSelect() {}, onOpen() {} }));
      }
      export function renderPlanGeneration(source = "analysis") {
        return renderToStaticMarkup(React.createElement(PlanGenerationState, {source}));
      }
      export function renderPostChange(result, focus) {
        return renderToStaticMarkup(React.createElement(PostChangePanel, {result, focus}));
      }`,
    resolveDir: fileURLToPath(new URL(".", import.meta.url)), loader: "tsx",
  },
  bundle: true, write: false, format: "esm", platform: "node", jsx: "automatic",
  loader: { ".css": "text" },
  banner: { js: `import { createRequire } from "node:module"; const require = createRequire(${JSON.stringify(fileURLToPath(new URL("../../../../package.json", import.meta.url)))});` },
});
const { render, renderCoding, renderChanges, renderDiff, renderPlanGeneration, renderPostChange, workflowFixture } = await import(`data:text/javascript;base64,${Buffer.from(compiled.outputFiles[0].text).toString("base64")}`);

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
  assert.match(markup, /In Progress \(1\/3\)/);
  assert.match(markup, /workflow-stage-current/);
  assert.match(markup, /workflow-stage-selected/);
  assert.equal(JSON.stringify(saved), before);
});

test("plan generation uses the same duplicate-safe skeleton from analysis and plan screens", () => {
  const initial = renderPlanGeneration("analysis");
  const regeneration = renderPlanGeneration("plan");
  assert.match(initial, /Engineering plan generation in progress/);
  assert.match(initial, /request is locked to prevent duplicate generation/i);
  assert.equal((initial.match(/section05-generation-skeleton/g) ?? []).length, 1);
  assert.equal((regeneration.match(/section05-generation-skeleton/g) ?? []).length, 1);
  assert.match(initial, /Turning the selected saved analysis into a reviewable task plan/);
  assert.match(regeneration, /Generating and saving a new immutable plan version/);
});

test("AI working visual appears only for a persisted or request-backed coding execution", () => {
  const running = workflowFixture();
  running.status = "running";
  running.current_stage = "coding";
  running.current_task_id = "T3";
  running.tasks[2].status = "in_progress";
  assert.match(renderCoding(running, "T3"), /Generating code proposal/);
  assert.match(renderCoding(running, "T3"), /aria-busy="true"/);
  assert.doesNotMatch(renderCoding(workflowFixture(), "T3"), /Generating code proposal/);
});

test("not-run testing remains distinct from passed and uses persisted evidence", () => {
  const saved = workflowFixture("downstream");
  const markup = renderPostChange(saved.post_change, "testing");
  assert.match(markup, /Execution not completed/);
  assert.match(markup, /testing-status--not_run/);
  assert.match(markup, /No command was executed/);
  assert.doesNotMatch(markup, /Proposed-code checks passed/);

  saved.post_change.testing.status = "passed";
  saved.post_change.testing.regression_status = "passed";
  saved.post_change.testing.runtime_profile_id = "python-pytest";
  saved.post_change.testing.runtime_profile_version = "1";
  saved.post_change.testing.verified_image_digest = `sha256:${"a".repeat(64)}`;
  saved.post_change.testing.commands = [{command: "python -m pytest -q test_app.py", phase: "pytest", selected_files: ["test_app.py"], status: "passed", exit_code: 0, duration_ms: 42, output: "2 passed", output_truncated: false, output_bytes: 8, cleanup_attempted: true, cleanup_succeeded: true, passed_count: 2, failed_count: 0, skipped_count: 0}];
  saved.post_change.testing.compile_phase = {command: "python -m compileall -q .", phase: "compilation", status: "passed", exit_code: 0, duration_ms: 4, output: ""};
  saved.post_change.testing.test_phase = saved.post_change.testing.commands[0];
  saved.post_change.testing.language_results = [{language: "python", status: "passed", reason_code: "completed", summary: "All selected Python tests passed.", detected_files: ["test_app.py"], config_files: [], runtime_profile_id: "python-pytest", runtime_profile_version: "1", verified_image_digest: `sha256:${"a".repeat(64)}`, toolchain: "CPython 3.13 / pytest 8.3.4", runner_available: true, compile_status: "passed", test_status: "passed", phases: saved.post_change.testing.commands, limitations: []}, {language: "typescript", status: "not_run", reason_code: "runner_unavailable", summary: "The TypeScript image is unavailable.", detected_files: ["types.ts"], config_files: ["tsconfig.json"], runtime_profile_id: null, runtime_profile_version: null, verified_image_digest: null, runner_available: false, compile_status: "not_run", test_status: "not_run", phases: [], limitations: []}, {language: "java", status: "not_run", reason_code: "no_tests", summary: "Java compilation passed, but tests were not run.", detected_files: ["A.java"], config_files: [], runtime_profile_id: "java-javac", runtime_profile_version: "1", verified_image_digest: `sha256:${"d".repeat(64)}`, toolchain: "OpenJDK javac 21.0.6", runner_available: true, compile_status: "passed", test_status: "not_run", phases: [], limitations: ["Compilation is not automated test execution."]}];
  saved.post_change.testing.language_results.push({language: "rust", status: "passed", reason_code: "completed", summary: "The selected Rust test harness passed.", detected_files: ["value.rs"], config_files: [], runtime_profile_id: "rust-rustc", runtime_profile_version: "1", verified_image_digest: `sha256:${"4".repeat(64)}`, toolchain: "rustc 1.85.0", runner_available: true, compile_status: "passed", test_status: "passed", phases: [{command: "/scratch/devpilot-rust-test --test-threads=1", phase: "rust_test", selected_files: ["value.rs"], status: "passed", exit_code: 0, duration_ms: 12, output: "test result: ok. 1 passed; 0 failed; 0 ignored", passed_count: 1, failed_count: 0, skipped_count: 0}], limitations: []});
  const executed = renderPostChange(saved.post_change, "testing");
  assert.match(executed, /python-pytest v1/);
  assert.match(executed, /python -m pytest -q test_app.py/);
  assert.match(executed, /Selected tests: test_app.py/);
  assert.match(executed, /Cleanup: confirmed/);
  assert.match(executed, />2<\/strong><span>Passed/);
  assert.match(executed, /42 ms/);
  assert.match(executed, /Language verification/);
  assert.match(executed, /typescript/);
  assert.match(executed, /runner unavailable/);
  assert.match(executed, /java-javac v1 · OpenJDK javac 21.0.6/);
  assert.match(executed, /Compilation is not automated test execution/);
  assert.match(executed, /rust-rustc v1 · rustc 1.85.0/);
  assert.match(executed, /The selected Rust test harness passed/);
});

test("execution rail renders every supported downstream and publication stage without inventing reporting", () => {
  const saved = fixture("completed");
  saved.current_stage = "documentation";
  saved.post_change = { status: "completed", impact: {}, testing: { status: "not_run" }, review: {}, documentation: {} };
  saved.stages.push(
    { key: "coding", status: "completed" },
    { key: "impact_analysis", status: "completed" },
    { key: "testing", status: "skipped" },
    { key: "review", status: "completed" },
    { key: "documentation", status: "completed" },
  );
  const markup = render("rail", saved, "testing");
  for (const label of ["Impact Analysis", "Testing Agent", "Review Agent", "Documentation Agent", "Publication Agent"]) assert.match(markup, new RegExp(label));
  assert.match(markup, /Not run/);
  assert.doesNotMatch(markup, /Reporting Agent/);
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

test("coordinator queue is ordered and every task has a clear details action", () => {
  const saved = fixture();
  saved.tasks.reverse();
  const markup = render("coordinator", saved);
  assert.ok(markup.indexOf("Saved task 1") < markup.indexOf("Saved task 2"));
  assert.equal((markup.match(/>Open task details /g) ?? []).length, 3);
  assert.match(markup, /Depends on T1/);
  assert.match(markup, /Checks task readiness, dependency order and the next action permitted/);
  assert.match(markup, /Opening a task never runs an agent/);
});

test("repository view separates pinned evidence from saved AI findings", () => {
  const markup = render("repository", workflowFixture());
  assert.match(markup, /Pinned source revision/);
  assert.match(markup, /aaaaaaaaaaaa/);
  assert.match(markup, /Content read/);
  assert.match(markup, /Saved AI finding/);
  assert.match(markup, /Evidence boundary/);
  assert.doesNotMatch(markup, /AI-verified/);
});

test("task breakdown shows persisted dependency readiness and stable task inspection identity", () => {
  const saved = workflowFixture();
  const markup = render("tasks", saved);
  assert.match(markup, /Ready now/);
  assert.match(markup, /Depends on T2/);
  assert.match(markup, /aria-label="Open task details for T3:/);
  saved.tasks[2].related_files_verified = false;
  assert.match(render("tasks", saved), /Blocked/);
});

test("activity rendering reflects persisted event status and missing history", () => {
  const saved = fixture();
  let markup = render("activity", saved);
  assert.match(markup, /class="is-running"/);
  assert.match(markup, /Tasks completed/);
  assert.match(markup, /Current task/);
  assert.match(markup, /workflow-activity__summary is-odd/);
  assert.doesNotMatch(markup, /workflow-activity__summary"><div[^]*<\/div><div><\/div>/);
  saved.events = [];
  markup = render("activity", saved);
  assert.match(markup, /No events have been persisted/);
  saved.tasks = [];
  saved.current_task_id = null;
  assert.match(render("activity", saved), /workflow-activity__summary is-single/);
});

test("activity supports many persisted events and wraps long messages without changing order", () => {
  const saved = fixture();
  saved.events = Array.from({length: 25}, (_, index) => ({
    sequence: index + 1, stage: "coordinator", agent: `Agent ${index + 1}`,
    status: index === 24 ? "blocked" : "completed",
    message: index === 24 ? "A".repeat(240) : `Saved event ${index + 1}`,
    created_at: `2026-10-16T10:${String(index).padStart(2, "0")}:00Z`,
  }));
  const markup = render("activity", saved);
  assert.ok(markup.indexOf("Agent 25") < markup.indexOf("Agent 1"));
  assert.match(markup, /Show full message/);
  assert.match(markup, /25 saved events/);
});

test("diff inspection selects Code Changes without moving the actual current stage", () => {
  const markup = render("rail", fixture(), "diff");
  assert.match(markup, /aria-current="page" class="is-selected "/);
  assert.match(markup, /class=" is-current"/);
  assert.match(markup, /Code Changes/);
});


test("coding separates task preparation from proposals and reviewed inspections", () => {
  const markup = renderCoding(workflowFixture());
  assert.match(markup, /2\/3 tasks prepared/);
  assert.match(markup, /code proposals/);
  assert.match(markup, /Run Coding Agent/);
  assert.doesNotMatch(markup, /Tests passed|60%/);
});

test("unverified blocked failed cancelled tasks show correct recovery", () => {
  assert.match(renderCoding(workflowFixture("unverified")), /Unverified candidate/);
  assert.doesNotMatch(renderCoding(workflowFixture("unverified")), /Run Coding Agent/);
  assert.match(renderCoding(workflowFixture("blocked")), /Clarification task/);
  assert.match(renderCoding(workflowFixture("blocked")), /Code generation is unavailable for this task/);
  assert.match(renderCoding(workflowFixture("blocked")), /Revise engineering plan/);
  assert.doesNotMatch(renderCoding(workflowFixture("blocked")), /Run Coding Agent|Retry Coding Agent/);
  assert.match(renderCoding(workflowFixture("failed")), /Retry Coding Agent/);
  assert.match(renderCoding(workflowFixture("failed")), /Retryable failure/);
  assert.doesNotMatch(renderCoding(workflowFixture("cancelled")), /Run Coding Agent|Retry Coding Agent/);
});

test("scope resolution evidence explains unique, ambiguous and missing paths", () => {
  for (const [status, expected] of [["unique_basename", "Repository match"], ["ambiguous", "Matching files"], ["missing", "was not found"]]) {
    const saved = workflowFixture("unverified");
    const task = saved.tasks[2];
    task.diagnostic = {
      code: status === "unique_basename" ? "TASK_SCOPE_REQUIRES_APPROVAL" : status === "ambiguous" ? "TASK_SCOPE_AMBIGUOUS" : "TASK_SCOPE_MISSING",
      message: "Saved path evidence requires repair.", phase: "repository_verification", blocked: true, retryable: false,
      next_action: "Generate a new plan version and approve it.",
      path_resolution: {requested_path: "MainActivity.kt", status, resolved_path: status === "unique_basename" ? "app/src/MainActivity.kt" : null, matches: status === "ambiguous" ? ["app/MainActivity.kt", "sample/MainActivity.kt"] : []},
    };
    const markup = renderCoding(saved, task.id);
    assert.match(markup, new RegExp(expected));
    assert.match(markup, /Next permitted action/);
    assert.doesNotMatch(markup, /Run Coding Agent/);
  }
});

test("inspection findings require review without a code proposal", () => {
  const markup = renderCoding(workflowFixture("inspection"), "T1");
  assert.match(markup, /Confirm findings reviewed/);
  assert.doesNotMatch(markup, /Run Coding Agent|Code proposal saved/);
});

test("proposal scope survives persisted read-back and excludes inspection output", () => {
  const saved = JSON.parse(JSON.stringify(workflowFixture()));
  assert.match(renderChanges(saved, "T2"), /4 unique files/);
  assert.match(renderChanges(saved, "T1"), /No code proposal yet/);
  assert.match(renderCoding(saved, "T2"), /View this task&#x27;s code changes/);
});

test("created modified deleted diffs retain markers and provenance", () => {
  const saved = workflowFixture();
  assert.match(renderDiff(saved), /workflow-diff__delete/);
  assert.match(renderDiff(saved), /workflow-diff__add/);
  assert.match(renderDiff(saved), /@@ -1,4 \+1,4 @@/);
  assert.match(renderDiff(saved, 2), /\/dev\/null/);
  assert.match(renderDiff(saved, 3), /workflow-diff__delete/);
  assert.doesNotMatch(renderDiff(saved, 2), /workflow-diff__delete/);
  assert.match(renderDiff(workflowFixture("historical")), /trusted baseline validation was not recorded/);
  saved.tasks[1].code_change.files[0].patch = null;
  assert.match(renderDiff(saved), /No unified patch was saved/);
  assert.doesNotMatch(renderDiff(saved), /workflow-diff__add/);
});


test("saved proposal with stale ready status displays saved results without execution", () => {
  const saved = workflowFixture();
  saved.tasks[1].status = "ready";
  const markup = renderCoding(saved, "T2");
  assert.match(markup, /Proposal saved|Code proposal saved/);
  assert.doesNotMatch(markup, /Run Coding Agent/);
  assert.match(markup, /View unified diff/);
});

test("changes distinguish unique paths from multiple task versions and historical provenance", () => {
  const saved = workflowFixture("historical");
  saved.tasks[2].code_change = JSON.parse(JSON.stringify(saved.tasks[1].code_change));
  saved.tasks[2].code_change.files = [saved.tasks[2].code_change.files[0]];
  const markup = renderChanges(saved);
  assert.match(markup, /4 unique files · 5 saved file versions/);
  assert.match(markup, /Repository baseline validation was not recorded/);
  assert.match(markup, /Search changed files/);
});

test("activity keeps newest sequence first, displays task reference and does not mutate records", () => {
  const saved = fixture();
  saved.events.push({...saved.events[0], sequence: 2, task_id: "T2", status: "blocked", message: "Latest clarification"});
  const before = JSON.stringify(saved);
  const markup = render("activity", saved);
  assert.match(markup, /Coordinator · T2/);
  assert.match(markup, /is-blocked/);
  assert.ok(markup.indexOf("Latest clarification") < markup.indexOf("Saved running event"));
  assert.equal(JSON.stringify(saved), before);
});


test("coding labels dependency waits and missing completed artifacts honestly", () => {
  const saved = workflowFixture();
  saved.tasks[1].status = "pending";
  assert.match(renderCoding(saved), /Waiting on dependencies/);
  assert.doesNotMatch(renderCoding(saved), /Run Coding Agent/);
  saved.tasks[2].status = "completed";
  assert.match(renderCoding(saved), /No result artifact recorded/);
});

test("task detail includes saved acceptance, dependency state and next permitted action", () => {
  const saved = workflowFixture();
  const markup = renderCoding(saved, "T3");
  assert.match(markup, /Task objective &amp; acceptance/);
  assert.match(markup, /Dependency status &amp; next action/);
  assert.match(markup, /T2/);
  assert.match(markup, /Run the Coding Agent for this task/);
});

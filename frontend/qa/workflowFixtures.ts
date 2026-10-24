import type { WorkflowRun, WorkflowTask } from "../src/features/workflow/api/workflowApi";

const task = (id: string, title: string, status: WorkflowTask["status"], dependencies: string[]): WorkflowTask => ({
  id, title, status, dependencies, description: "Reject negative day values and convert valid days to minutes using the existing Kotlin function. Preserve the public function signature.",
  type: "frontend", priority: "medium", order: Number(id.slice(1)), estimated_complexity: "small", agent: "coding_agent",
  related_files: ["app/src/main/java/example/Age.kt"], related_files_verified: true, authorized_create_files: [],
  expected_outcome: "Negative inputs are rejected and valid inputs produce days × 24 × 60. Verify with isolated tests before acceptance.", branch: null, code_change: null,
});

/** Synthetic, deterministic data only. Never loaded by production routes. */
export function workflowFixture(scenario = "ready"): WorkflowRun {
  const first = task("T1", "Inspect the existing date calculation", "completed", []);
  first.agent = "repository_inspection";
  first.findings_artifact = {task_id: "T1", plan_id: "fixture-plan", source_revision: "a".repeat(40), status: "reviewed", reviewed_at: "2026-10-16T10:01:00Z", limitations: "Deterministic fixture. Saved AI observations do not establish behavioral correctness.", findings: [{path: first.related_files[0], observation: "The supplied example converts days to hours and needs minute conversion.", provenance: "saved_ai_inference"}]};
  const second = task("T2", "Correct conversion and remove the obsolete helper", "completed", ["T1"]);
  second.verification = {proposal: "generated", patch: "validated", implementation_acceptance: "review_required", tests: "not_run", human_review: "pending"};
  const path = second.related_files[0];
  second.code_change = {task_id: "T2", summary: "Add input validation and correct minute conversion; retire an obsolete helper. Deterministic fixture, not live AI output.", risk_notes: null, dependencies_added: [], files: [
    {path, action: "modify", explanation: "Reject negative inputs and convert days to minutes.", original_content: "fun minutes(days: Long): Long {\n    val unused = 0\n    return days * 24\n}\n", new_content: "fun minutes(days: Long): Long {\n    require(days >= 0)\n    return days * 24 * 60\n}\n", patch: `--- a/${path}\n+++ b/${path}\n@@ -1,4 +1,4 @@\n fun minutes(days: Long): Long {\n-    val unused = 0\n-    return days * 24\n+    require(days >= 0)\n+    return days * 24 * 60\n }\n`},
    {path: "app/src/main/res/layout/activity_main.xml", action: "modify", explanation: "Update the displayed unit label.", original_content: '<TextView android:text="Hours" />\n', new_content: '<TextView android:text="Minutes" />\n', patch: '--- a/app/src/main/res/layout/activity_main.xml\n+++ b/app/src/main/res/layout/activity_main.xml\n@@ -1 +1 @@\n-<TextView android:text="Hours" />\n+<TextView android:text="Minutes" />\n'},
    {path: "app/src/test/java/example/AgeTest.kt", action: "create", explanation: "Propose a deterministic conversion assertion; not executed.", original_content: null, new_content: "fun conversionCheck() = check(minutes(1) == 1440L)\n", patch: "--- /dev/null\n+++ b/app/src/test/java/example/AgeTest.kt\n@@ -0,0 +1 @@\n+fun conversionCheck() = check(minutes(1) == 1440L)\n"},
    {path: "app/src/main/java/example/Legacy.kt", action: "delete", explanation: "Remove the obsolete conversion helper.", original_content: "fun legacy(days: Long) = days * 24\n", new_content: null, patch: "--- a/app/src/main/java/example/Legacy.kt\n+++ /dev/null\n@@ -1 +0,0 @@\n-fun legacy(days: Long) = days * 24\n"},
  ], requirement_evidence: [{requirement: second.title, paths: [path], explanation: "Saved AI assessment: replace the conversion and add a guard. Human review is pending."}]};
  const third = task("T3", "Validate the date entry interaction", "ready", ["T2"]);
  const run: WorkflowRun = {id: "fixture-run", plan_id: "fixture-plan", source_revision: "a".repeat(40), repository_id: "fixture-repo", repository_full_name: "fixtures/CalculateAgeInMinutes", issue_id: "fixture-issue", issue_number: 3, issue_title: "Correct date conversion", status: "ready_for_execution", current_stage: "coding", current_task_id: "T3", repository_understanding: {summary: "The saved analysis found a small Kotlin application with a focused conversion function and Android layout resources.", languages: {Kotlin: 4, XML: 3}, frameworks: ["Android"], modules: {app: 7}, key_files: ["app/src/main/java/example/Age.kt"], total_files: 21, truncated: false, degraded: false, analysis_mode: "ai", fallback_reason: null, model_used: "deterministic-fixture", relevant_files: [{path: "app/src/main/java/example/Age.kt", relevance: "high", role: "Conversion source", reason: "The saved AI analysis associates this function with the requested behavior.", confidence: 0.91}, {path: "app/src/main/res/layout/activity_main.xml", relevance: "medium", role: "Android layout", reason: "The saved AI analysis associates this layout with the displayed unit.", confidence: 0.76}], relationships: [{source: "activity_main.xml", target: "Age.kt", kind: "ui_binding", description: "Saved AI inference: the activity displays the conversion result."}], affected_areas: ["Date conversion", "Android UI"], confidence: 0.84, files_read: 2, content_chars_sent: 1620}, post_change: null, errors: [], created_at: "2026-10-16T10:00:00Z", updated_at: "2026-10-16T10:04:00Z", completed_at: null, tasks: [first, second, third],
    stages: ["repository_analysis", "task_breakdown", "coordinator", "coding", "impact_analysis", "testing", "review", "documentation"].map((key) => ({key, label: key.replaceAll("_", " "), agent: "Fixture agent", status: key === "coding" ? "running" : ["impact_analysis", "testing", "review", "documentation"].includes(key) ? "pending" : "completed", started_at: ["impact_analysis", "testing", "review", "documentation"].includes(key) ? null : "2026-10-16T10:00:00Z", finished_at: ["coding", "impact_analysis", "testing", "review", "documentation"].includes(key) ? null : "2026-10-16T10:01:00Z"})),
    events: Array.from({length: 10}, (_, i) => ({sequence: i + 1, stage: i > 5 ? "coding" : "coordinator", agent: i > 5 ? "Coding Agent" : "Coordinator", status: "completed", message: i === 9 ? "Task T2 proposal saved for human review. Tests not run. (Fixture)" : `Saved fixture preparation event ${i + 1}.`, created_at: `2026-10-16T10:0${Math.floor(i / 2)}:00Z`})),
  };
  if (scenario === "cancelled") run.status = "cancelled";
  if (scenario === "running") { run.status = "running"; third.status = "in_progress"; run.events.push({sequence: 11, stage: "coding", agent: "Coding Agent", status: "running", message: "Task T3 execution requested. (Fixture)", created_at: run.updated_at}); }
  if (scenario === "failed" || scenario === "blocked") { third.status = scenario === "blocked" ? "pending" : "failed"; third.diagnostic = {code: scenario === "blocked" ? "TASK_CLARIFICATION_REQUIRED" : "AI_PROVIDER_UNAVAILABLE", phase: "generation", message: scenario === "blocked" ? "Target interaction requirements are missing. Revise and approve the engineering plan." : "The AI provider could not complete this request. No proposal was saved for T3.", retryable: scenario !== "blocked", blocked: scenario === "blocked"}; }
  if (scenario === "unverified") third.related_files_verified = false;
  if (scenario === "inspection") { first.status = "pending"; first.findings_artifact.status = "review_required"; second.status = "pending"; second.code_change = null; second.verification = null; third.status = "pending"; run.current_task_id = "T1"; }
  if (scenario === "historical") second.verification = null;
  if (scenario === "versions") {
    third.status = "completed";
    third.code_change = {...second.code_change!, task_id: "T3", files: [{...second.code_change!.files[0], explanation: "Second saved version of the same file. Fixture only."}]};
  }
  if (scenario === "downstream" || scenario === "downstream-failed") {
    third.status = "completed";
    third.code_change = {...second.code_change!, task_id: "T3", files: [{...second.code_change!.files[0], path: "app/src/main/java/example/DateInput.kt", explanation: "Fixture follow-up proposal."}]};
    run.status = "completed";
    run.current_task_id = null;
    run.current_stage = scenario === "downstream" ? "documentation" : "review";
    run.completed_at = "2026-10-16T10:10:00Z";
    const savedStatus: Record<string, "completed" | "failed" | "pending" | "skipped"> = scenario === "downstream"
      ? {coding: "completed", impact_analysis: "completed", testing: "skipped", review: "completed", documentation: "completed"}
      : {coding: "completed", impact_analysis: "completed", testing: "skipped", review: "failed", documentation: "pending"};
    run.stages = run.stages.map((stage) => ({...stage, status: savedStatus[stage.key] ?? stage.status}));
    run.post_change = {
      status: scenario === "downstream" ? "completed" : "failed",
      error: scenario === "downstream" ? null : "Review Agent could not complete. Saved impact and test analysis remain available.",
      impact: {modified_modules: ["app"], affected_components: [], dependency_changes: [], risk_level: "medium", risk_rationale: "Two validated Kotlin proposals affect date conversion behavior.", compatibility_assessment: "Review the public conversion output before publication.", regression_recommendations: ["Verify one-day and negative-input behavior."], evidence: [{fact: "Validated Kotlin source changes are present.", source: "validated_change", paths: [path]}], unsupported_manifests: [], warnings: []},
      testing: {status: "not_run", summary: "No commands were executed for this fixture.", recommended_tests: ["Run the Android unit suite in an approved environment."], commands: [], coverage_percent: null, coverage_tool: null, regression_status: "not_run", execution_environment: "No code executed; deterministic fixture only."},
      review: scenario === "downstream" ? {summary: "The saved proposal is focused and requires human review.", findings: [], maintainability_score: 8, maintainability_rationale: "Changes are bounded to the approved files.", analysis_mode: "mock", model_used: "deterministic-fixture", limitations: ["Fixture output is not a live model result."]} : null,
      documentation: scenario === "downstream" ? {pr_title: "Correct date conversion", pr_description: "## Summary\nCorrect date conversion using validated proposals.\n\n## Testing\nNot run.", changelog: "Correct date conversion behavior.", model_used: "deterministic-fixture", publication_status: "preview_only"} : null,
    };
    const downstreamEvents = [
      ["impact_analysis", "Impact Analysis Agent", "completed", "Impact derived from validated fixture proposals."],
      ["testing", "Testing Agent", "skipped", "No test commands were executed."],
      ["review", "Review Agent", scenario === "downstream" ? "completed" : "failed", scenario === "downstream" ? "Structured fixture review completed." : "Fixture review failure persisted."],
      ...(scenario === "downstream" ? [["documentation", "Documentation Agent", "completed", "Documentation preview saved; nothing published."]] : []),
    ];
    downstreamEvents.forEach(([stage, agent, status, message], index) => run.events.push({sequence: 11 + index, stage, agent, status, message, created_at: `2026-10-16T10:${11 + index}:00Z`}));
  }
  if (scenario === "invalid") second.code_change!.files[0].patch = "--- a/wrong.kt\n+++ b/wrong.kt\n@@ -1 +1 @@\n-old\n+new\n";
  if (scenario === "long") second.code_change!.files[0].patch = `--- a/${path}\n+++ b/${path}\n@@ -1 +1 @@\n-${"oldValue ".repeat(60)}\n+${"newValue ".repeat(60)}\n@@ -20 +20 @@\n-old\n+new\n\\ No newline at end of file\n`;
  return run;
}

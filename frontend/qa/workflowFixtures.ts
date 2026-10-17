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
  const run: WorkflowRun = {id: "fixture-run", plan_id: "fixture-plan", repository_id: "fixture-repo", repository_full_name: "fixtures/CalculateAgeInMinutes", issue_id: "fixture-issue", issue_number: 3, issue_title: "Correct date conversion", status: "ready_for_execution", current_stage: "coding", current_task_id: "T3", repository_understanding: null, post_change: null, errors: [], created_at: "2026-10-16T10:00:00Z", updated_at: "2026-10-16T10:04:00Z", completed_at: null, tasks: [first, second, third],
    stages: ["repository_analysis", "task_breakdown", "coordinator", "coding"].map((key) => ({key, label: key.replaceAll("_", " "), agent: "Fixture agent", status: key === "coding" ? "running" : "completed", started_at: "2026-10-16T10:00:00Z", finished_at: key === "coding" ? null : "2026-10-16T10:01:00Z"})),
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
  if (scenario === "invalid") second.code_change!.files[0].patch = "--- a/wrong.kt\n+++ b/wrong.kt\n@@ -1 +1 @@\n-old\n+new\n";
  if (scenario === "long") second.code_change!.files[0].patch = `--- a/${path}\n+++ b/${path}\n@@ -1 +1 @@\n-${"oldValue ".repeat(60)}\n+${"newValue ".repeat(60)}\n@@ -20 +20 @@\n-old\n+new\n\\ No newline at end of file\n`;
  return run;
}

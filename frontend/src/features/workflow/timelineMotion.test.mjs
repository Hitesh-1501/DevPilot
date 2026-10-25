import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { URL } from "node:url";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const onboardingStepper = read("../onboarding/components/OnboardingStepper.tsx");
const onboardingCss = read("../onboarding/styles/onboarding.css");
const configurationCss = read("../onboarding/styles/project-configuration.css");
const saveProgressCss = read("../onboarding/styles/save-progress.css");
const workflowCss = read("./styles/workflow-workspace.css");
const publication = read("./components/PublicationPanel.tsx");
const reportDetails = read("../application/pages/ReportDetailsPage.tsx");
const applicationCss = read("../application/styles/application.css");

test("onboarding and repository configuration motion follows real state", () => {
  assert.match(onboardingStepper, /data-state=\{status\}/);
  assert.match(onboardingCss, /onboarding-stepper__circle\.is-active::after/);
  assert.match(onboardingCss, /onboarding-stepper__line\[data-state="running"\]/);
  assert.doesNotMatch(onboardingCss, /is-(?:failed|blocked)[^{]*\{[^}]*animation:/);
  assert.match(configurationCss, /configuration-row\.is-loading \.configuration-icon/);
  assert.match(saveProgressCss, /devpilot-save-indeterminate/);
});

test("workflow timeline animates only the persisted current running stage", () => {
  assert.match(workflowCss, /data-state="running"\]\[data-current="true"\]::after/);
  assert.match(workflowCss, /data-state="running"\]\[data-current="true"\] \.workflow-stage-mark::after/);
  assert.match(workflowCss, /workflow-task-rows>li\.is-executing/);
  assert.match(workflowCss, /workflow-downstream__icon\.is-running/);
  assert.doesNotMatch(workflowCss, /data-state="(?:failed|blocked|cancelled)"[^\n{]*animation/);
});

test("publication progress is derived from persisted lifecycle and pending mutations", () => {
  assert.match(publication, /className="publication-progress"/);
  assert.match(publication, /lifecycle\.review \? "completed"/);
  assert.match(publication, /draft \? "completed"/);
  assert.match(publication, /actions\.publish\.isPending/);
  assert.match(publication, /published \? "completed"/);
  assert.match(workflowCss, /publication-progress li\[data-state="running"\]/);
});

test("historical timelines animate only when persisted status is running", () => {
  assert.match(reportDetails, /data-status=\{stage\.status\}/);
  assert.match(applicationCss, /report-progression li\[data-status=running\]/);
  assert.doesNotMatch(applicationCss, /report-progression li\[data-status=(?:failed|completed|skipped)\][^\n{]*animation/);
});

test("all new timeline motion has reduced-motion coverage", () => {
  for (const css of [onboardingCss, configurationCss, saveProgressCss, workflowCss, applicationCss]) {
    assert.match(css, /prefers-reduced-motion\s*:\s*reduce/);
  }
  assert.match(workflowCss, /workflow-stage-orbit[\s\S]*animation:none/);
  assert.match(applicationCss, /report-progression li[\s\S]*animation:none/);
});

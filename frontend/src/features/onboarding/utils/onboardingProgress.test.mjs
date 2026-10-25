import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";
import { fileURLToPath, pathToFileURL } from "node:url";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

const output = await mkdtemp(path.join(tmpdir(), "devpilot-onboarding-progress-"));
await build({ entryPoints: [fileURLToPath(import.meta.resolve("./onboardingProgress.ts"))], outfile: path.join(output, "module.mjs"), bundle: true, platform: "node", format: "esm" });
const { deriveOnboardingStepStatuses } = await import(pathToFileURL(path.join(output, "module.mjs")));
test.after(() => rm(output, { recursive: true, force: true }));

const emptyEvidence = { selectedRepository: false, permissionsChecked: false, requiredPermissionsGranted: false, configurationSaved: false, onboardingCompleted: false };

test("uses persisted evidence instead of route position for completed steps", () => {
  assert.deepEqual(deriveOnboardingStepStatuses(3, { ...emptyEvidence, selectedRepository: true }), ["completed", "completed", "active", "pending"]);
  assert.deepEqual(deriveOnboardingStepStatuses(3, emptyEvidence), ["completed", "pending", "active", "pending"]);
});

test("represents failed and blocked current steps without completing them", () => {
  assert.deepEqual(deriveOnboardingStepStatuses(2, emptyEvidence, "failed"), ["completed", "failed", "pending", "pending"]);
  assert.deepEqual(deriveOnboardingStepStatuses(3, { ...emptyEvidence, selectedRepository: true }, "blocked"), ["completed", "completed", "blocked", "pending"]);
});

test("configuration is complete only when both saved and onboarding completion are persisted", () => {
  const evidence = { selectedRepository: true, permissionsChecked: true, requiredPermissionsGranted: true, configurationSaved: true, onboardingCompleted: false };
  assert.deepEqual(deriveOnboardingStepStatuses(4, evidence), ["completed", "completed", "completed", "active"]);
  assert.deepEqual(deriveOnboardingStepStatuses(4, { ...evidence, onboardingCompleted: true }), ["completed", "completed", "completed", "completed"]);
});

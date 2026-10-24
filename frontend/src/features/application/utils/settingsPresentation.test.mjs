import assert from "node:assert/strict";
import test from "node:test";
import {
  OPENAI_COMING_SOON_MESSAGE,
  activateSettingsProvider,
  dismissProviderFeedback,
  filterSettingsRepositories,
  getSettingsInitials,
  getRepositorySettingsPath,
  groupSettingsRepositories,
  initialProviderSelectionState,
} from "./settingsPresentation.ts";

test("Gemini remains the current provider without a side effect", () => {
  assert.equal(initialProviderSelectionState.selected, "gemini");
  assert.equal(initialProviderSelectionState.feedback, null);
  assert.equal(activateSettingsProvider(initialProviderSelectionState, "gemini"), initialProviderSelectionState);
});

test("OpenAI reports coming soon without changing providers", () => {
  const openAiAttempt = activateSettingsProvider(initialProviderSelectionState, "openai");
  assert.equal(openAiAttempt.selected, "gemini");
  assert.equal(openAiAttempt.feedback, OPENAI_COMING_SOON_MESSAGE);
  assert.equal(dismissProviderFeedback(openAiAttempt).feedback, null);
});

test("repository search matches persisted names and branches", () => {
  const repositories = [
    { id: "1", full_name: "DevPilot/core", default_branch: "main", configured_branch: null },
    { id: "2", full_name: "Acme/mobile", default_branch: "develop", configured_branch: "release/android" },
  ];
  assert.equal(filterSettingsRepositories(repositories, "android").length, 1);
  assert.equal(filterSettingsRepositories(repositories, "MAIN").length, 1);
  assert.equal(filterSettingsRepositories(repositories, "missing").length, 0);
});

test("repositories are separated by persisted branch configuration", () => {
  const repositories = [
    { id: "1", full_name: "DevPilot/core", default_branch: "main", configured_branch: "develop" },
    { id: "2", full_name: "Acme/mobile", default_branch: "main", configured_branch: null },
    { id: "3", full_name: "Acme/api", default_branch: "main", configured_branch: "release" },
  ];
  const groups = groupSettingsRepositories(repositories);
  assert.deepEqual(groups.configured.map(({ id }) => id), ["1", "3"]);
  assert.deepEqual(groups.other.map(({ id }) => id), ["2"]);
  assert.equal(groupSettingsRepositories(repositories, "mobile").configured.length, 0);
  assert.equal(groupSettingsRepositories(repositories, "mobile").other.length, 1);
});

test("profile initials use available persisted identity values", () => {
  assert.equal(getSettingsInitials("Hitesh Patel"), "HP");
  assert.equal(getSettingsInitials(null, "hitesh@example.com"), "HE");
});

test("repository management preserves the exact persisted repository identity", () => {
  assert.equal(getRepositorySettingsPath("repo-123"), "/repositories/repo-123/settings");
  assert.equal(getRepositorySettingsPath("owner/repo"), "/repositories/owner%2Frepo/settings");
});

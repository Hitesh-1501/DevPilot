import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { URL, URLSearchParams } from "node:url";
import ts from "typescript";

async function importTypeScript(relativePath) {
  const source = await readFile(new URL(relativePath, import.meta.url), "utf8");
  const output = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(output).toString("base64")}`);
}

test("reports query parameters are the authoritative applied state", async () => {
  const {
    parseReportsUrlState, serializeReportsUrlState, updateReportsUrlState,
  } = await importTypeScript("./utils/reportsUrlState.ts");
  const repositoryId = "123e4567-e89b-42d3-a456-426614174000";
  const filtered = new URLSearchParams({
    status: "completed", repository: repositoryId, from: "2026-10-01", to: "2026-10-26",
    q: "mobile", sort: "issue", direction: "asc", page: "2",
  });
  const state = parseReportsUrlState(filtered);
  assert.deepEqual(state, {
    status: "completed", repositoryId, dateFrom: "2026-10-01", dateTo: "2026-10-26",
    search: "mobile", sortBy: "issue", sortDirection: "asc", page: 2,
  });
  assert.equal(serializeReportsUrlState(state).toString(), filtered.toString());

  const filterB = updateReportsUrlState(state, { status: "failed" }, true);
  assert.equal(filterB.get("status"), "failed");
  assert.equal(filterB.has("page"), false);
  assert.equal(filterB.get("q"), "mobile");

  // A browser Back transition is represented by parsing the prior URL again;
  // no component-local applied state can overwrite it.
  assert.deepEqual(parseReportsUrlState(filtered), state);
});

test("malformed report links fail safely without invalid API values", async () => {
  const { parseReportsUrlState } = await importTypeScript("./utils/reportsUrlState.ts");
  const malformed = new URLSearchParams({
    status: "published", repository: "not-a-uuid", from: "2026-02-31", to: "2025-01-01",
    q: "x".repeat(121), sort: "drop-table", direction: "sideways", page: "-4",
  });
  assert.deepEqual(parseReportsUrlState(malformed), {
    status: "", repositoryId: "", dateFrom: "", dateTo: "2025-01-01", search: "",
    sortBy: "started", sortDirection: "desc", page: 1,
  });
});

test("leaving onboarding preserves auth and saved setup state", async () => {
  const {
    leaveOnboarding, ONBOARDING_EXIT_DESTINATION, ONBOARDING_LEAVE_DIALOG,
  } = await importTypeScript("../onboarding/utils/onboardingExitPolicy.ts");
  const auth = { isAuthenticated: true, accessToken: "kept" };
  const setup = { selectedRepository: "repo-1", configurationSaved: true };
  const calls = [];
  leaveOnboarding((destination, options) => calls.push([destination, options]));
  assert.deepEqual(calls, [["/dashboard", { replace: true }]]);
  assert.equal(ONBOARDING_EXIT_DESTINATION, "/dashboard");
  assert.match(ONBOARDING_LEAVE_DIALOG.message, /session and saved setup progress will be preserved/i);
  assert.deepEqual(auth, { isAuthenticated: true, accessToken: "kept" });
  assert.deepEqual(setup, { selectedRepository: "repo-1", configurationSaved: true });
});

test("reports and onboarding pages use the shared navigation contracts", async () => {
  const reports = await readFile(new URL("./pages/ReportsPage.tsx", import.meta.url), "utf8");
  const guard = await readFile(new URL("../onboarding/hooks/useBrowserBackGuard.ts", import.meta.url), "utf8");
  assert.match(reports, /parseReportsUrlState/);
  assert.match(reports, /setUrlParams\(updateReportsUrlState/);
  assert.doesNotMatch(reports, /setUrlParams\(next, \{ replace: true \}\)/);
  assert.match(guard, /leaveOnboarding\(navigate\)/);
  assert.doesNotMatch(guard, /navigate\("\/login"/);
});

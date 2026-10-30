import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { URL } from "node:url";

const page = fs.readFileSync(new URL("./pages/RepositoryAccessPage.tsx", import.meta.url), "utf8");
const api = fs.readFileSync(new URL("./api/githubApi.ts", import.meta.url), "utf8");
const callback = fs.readFileSync(new URL("../auth/pages/GitHubCallbackPage.tsx", import.meta.url), "utf8");

test("private authorization is explicit and discloses broad classic OAuth access", () => {
  assert.match(page, /Authorize private access/);
  assert.match(page, /repo scope is broad/);
  assert.match(page, /onClick=.*handlePrivateAuthorization/);
  assert.match(api, /post<\{ authorization_url: string \}>/);
});

test("historical unavailable repositories cannot be selected", () => {
  assert.match(page, /availability_status === "unavailable"/);
  assert.match(page, /disabled=\{unavailable\}/);
  assert.match(page, /Historical · access unavailable/);
});

test("private OAuth callback preserves the DevPilot session", () => {
  assert.match(callback, /privateResult === "authorized"/);
  assert.match(callback, /repository-access\?private=authorized/);
  assert.doesNotMatch(callback, /privateResult === "authorized"[\s\S]{0,250}clearAuth/);
});

test("partial synchronization exposes safe continuation and preserves unavailable history", () => {
  assert.match(api, /syncRepositories = async \(startPage = 1\)/);
  assert.match(api, /start_page: startPage/);
  assert.match(page, /setContinuationPage\(result\.complete \? null/);
  assert.match(page, /Continue sync/);
  assert.match(page, /item\.availability_status !== "unavailable"/);
});

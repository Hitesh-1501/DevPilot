import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { URL } from "node:url";
import ts from "typescript";

async function source(path) {
  return readFile(new URL(path, import.meta.url), "utf8");
}

async function connectivityUtilities() {
  const input = await source("./utils/connectivityState.ts");
  const compiled = ts.transpileModule(input, {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);
}

async function connectivityProbeUtilities() {
  const input = await source("./utils/connectivityProbe.ts");
  const compiled = ts.transpileModule(input, {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);
}

test("connectivity states distinguish offline startup and backend failure", async () => {
  const { initialConnectivityPhase, connectivityPhaseForFailure } = await connectivityUtilities();
  assert.equal(initialConnectivityPhase(false, false), "offline");
  assert.equal(initialConnectivityPhase(true, false), "checking");
  assert.equal(initialConnectivityPhase(true, true), "online");
  assert.equal(connectivityPhaseForFailure("offline", false), "offline");
  assert.equal(connectivityPhaseForFailure("network", true), "backend-unavailable");
  assert.equal(connectivityPhaseForFailure("timeout", true), "backend-unavailable");
  assert.equal(connectivityPhaseForFailure("forbidden", true), "access-denied");
  assert.equal(connectivityPhaseForFailure("unauthorized", true), "access-denied");
});

test("internet reachability handles offline startup, Wi-Fi loss, and false-positive probes", async () => {
  const { probeInternetReachability } = await connectivityProbeUtilities();
  let calls = 0;
  const fetcher = async () => {
    calls += 1;
    throw new TypeError("network unavailable");
  };

  assert.equal(await probeInternetReachability({ browserOnline: false, fetcher }), false);
  assert.equal(calls, 0);
  assert.equal(await probeInternetReachability({ browserOnline: true, fetcher, urls: ["one", "two"] }), false);
  assert.equal(calls, 2);

  calls = 0;
  const fallbackFetcher = async () => {
    calls += 1;
    if (calls === 1) throw new TypeError("primary probe blocked");
    return { ok: true, type: "basic" };
  };
  assert.equal(await probeInternetReachability({ browserOnline: true, fetcher: fallbackFetcher, urls: ["one", "two"] }), true);
  assert.equal(calls, 2);

  calls = 0;
  const falsePositiveFetcher = async () => {
    calls += 1;
    return calls === 1 ? { ok: false, type: "basic" } : { ok: true, type: "opaque" };
  };
  assert.equal(await probeInternetReachability({ browserOnline: true, fetcher: falsePositiveFetcher, urls: ["one", "two"] }), true);
  assert.equal(calls, 2);
});

test("protected recovery revalidates the session and refreshes only read data", async () => {
  const gate = await source("./components/ProtectedConnectivityGate.tsx");
  const queryClient = await source("../../app/queryClient.ts");
  assert.match(gate, /window\.addEventListener\("offline"/);
  assert.match(gate, /window\.addEventListener\("online"/);
  assert.match(gate, /probeInternetReachability/);
  assert.match(gate, /VITE_CONNECTIVITY_PROBE_URLS/);
  assert.match(gate, /CONNECTIVITY_HEARTBEAT_MS/);
  assert.match(gate, /document\.addEventListener\("visibilitychange"/);
  assert.match(gate, /getCurrentUser\(\)/);
  assert.match(gate, /sessionVersion !== sessionVersion/);
  assert.match(gate, /invalidateQueries\(\{ refetchType: "active" \}\)/);
  assert.match(gate, /CONNECTION_RESTORED_EVENT/);
  assert.match(gate, /setAttribute\("inert"/);
  assert.match(gate, /Sign in again/);
  assert.match(gate, /queryClient\.clear\(\)/);
  assert.match(queryClient, /refetchOnReconnect: false/);
  assert.match(queryClient, /mutations: \{ retry: false, networkMode: "always" \}/);
});

test("login and OAuth callback preserve explicit offline and retry states", async () => {
  const login = await source("./pages/LoginPage.tsx");
  const callback = await source("./pages/GitHubCallbackPage.tsx");
  assert.match(login, /navigator\.onLine/);
  assert.match(login, /disabled=\{isConnecting \|\| !online\}/);
  assert.match(login, /No internet connection/);
  assert.match(callback, /classification\.retryable/);
  assert.match(callback, /Retry secure connection/);
  assert.match(callback, /sessionEstablishedRef\.current/);
  assert.match(callback, /setError\(\{ message: classification\.message, retryable: false \}\)/);
  assert.match(callback, /clearServerState\(\)/);
  assert.match(callback, /clearAuth\(\)/);
});

test("manual knowledge and repository reads resume after secure recovery", async () => {
  const knowledge = await source("../knowledge/pages/KnowledgeBasePage.tsx");
  const repositories = await source("../repositories/pages/RepositoriesPage.tsx");
  const suggestions = await source("../repositories/components/RepositorySearchBox.tsx");
  for (const item of [knowledge, repositories, suggestions]) {
    assert.match(item, /CONNECTION_RESTORED_EVENT/);
  }
  assert.match(repositories, /loadController\.current\?\.abort\(\)/);
  assert.match(repositories, /context !== loadRequestId\.current/);
  assert.match(suggestions, /recoveryVersion/);
});

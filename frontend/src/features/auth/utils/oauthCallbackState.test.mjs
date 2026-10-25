import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";
import { fileURLToPath, pathToFileURL } from "node:url";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

const output = await mkdtemp(path.join(tmpdir(), "devpilot-oauth-callback-"));
await build({ entryPoints: [fileURLToPath(import.meta.resolve("./oauthCallbackState.ts"))], outfile: path.join(output, "module.mjs"), bundle: true, platform: "node", format: "esm" });
const callback = await import(pathToFileURL(path.join(output, "module.mjs")));
test.after(() => rm(output, { recursive: true, force: true }));

test("accepts a returned authorization code", () => {
  assert.equal(callback.getOAuthCallbackCode("?code=safe-code&state=opaque"), "safe-code");
  assert.equal(callback.getOAuthCallbackProblem("?code=safe-code&state=opaque"), null);
});

test("maps missing, denied, and expired callbacks to safe actionable messages", () => {
  assert.match(callback.getOAuthCallbackProblem(""), /did not return a sign-in code/i);
  assert.match(callback.getOAuthCallbackProblem("?error=oauth_denied"), /cancelled/i);
  assert.match(callback.getOAuthCallbackProblem("?error=oauth_state_invalid"), /expired/i);
});

test("does not expose unknown callback details", () => {
  assert.equal(callback.getOAuthCallbackProblem("?error=provider_internal_secret"), "GitHub authorization could not be completed.");
});

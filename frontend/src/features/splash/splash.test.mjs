import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { URL } from "node:url";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const component = read("./pages/SplashScreen.tsx");
const styles = read("./styles/splash.css");
const app = read("../../app/App.tsx");

test("premium splash remains an honest indeterminate startup state", () => {
  assert.match(component, /role="progressbar"/);
  assert.match(component, /Preparing your workspace/);
  assert.doesNotMatch(component, /aria-valuenow|\b100%\b|Loading complete/);
  assert.match(styles, /devpilot-splash-premium-progress/);
});

test("splash presents the DevPilot engineering identity without changing startup routing", () => {
  for (const signal of ["GitBranch", "BrainCircuit", "Code2", "ShieldCheck"]) {
    assert.match(component, new RegExp(signal));
  }
  assert.match(component, /Repository-aware/);
  assert.match(component, /Human-controlled/);
  assert.match(app, /markSplashSeen\(\)/);
  assert.match(app, /return <SplashScreen isLeaving=\{isSplashLeaving\}/);
  assert.match(app, /const SPLASH_DURATION = 2200/);
});

test("splash motion is responsive and respects reduced motion", () => {
  assert.match(styles, /@media\s*\(max-width:\s*480px\)/);
  assert.match(styles, /@media\s*\(prefers-reduced-motion:\s*reduce\)/);
  assert.match(styles, /devpilot-splash__orbit/);
  assert.match(styles, /devpilot-splash__signal/);
  assert.match(styles, /devpilot-splash\.is-leaving[\s\S]*animation:none/);
});

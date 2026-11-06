import assert from "node:assert/strict";
import test from "node:test";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL, URL } from "node:url";
import { build } from "esbuild";

const bundleDirectory = mkdtempSync(join(tmpdir(), "devpilot-sidebar-test-"));
const bundlePath = join(bundleDirectory, "sidebar.mjs");
const compiled = await build({
  stdin: {
    contents: `import React from "react";
      import { renderToStaticMarkup } from "react-dom/server";
      import { MemoryRouter } from "react-router-dom";
      import { AppSidebar } from "./AppSidebar";
      import { useProfileStore } from "../features/auth/store/profileStore";
      export function render(path, mobileOpen = false) {
        useProfileStore.setState({ profile: { id: "u1", username: "saved-user", name: "Saved User", email: "saved@example.com", avatar_url: "https://example.test/avatar.png", onboarding_completed: true } });
        return renderToStaticMarkup(React.createElement(MemoryRouter, { initialEntries: [path] }, React.createElement(AppSidebar, { mobileOpen })));
      }`,
    resolveDir: fileURLToPath(new URL(".", import.meta.url)),
    loader: "tsx",
  },
  bundle: true,
  write: true,
  outfile: bundlePath,
  format: "esm",
  platform: "node",
  jsx: "automatic",
  define: { "import.meta.env": "{}" },
  plugins: [{
    name: "test-asset-stub",
    setup(build) {
      build.onLoad({ filter: /\.png$/ }, () => ({ contents: `export default "test-logo.png"`, loader: "js" }));
    },
  }],
  banner: { js: `import { createRequire } from "node:module"; const require = createRequire(${JSON.stringify(fileURLToPath(new URL("../../package.json", import.meta.url)))});` },
});

void compiled;
const { render } = await import(pathToFileURL(bundlePath).href);
rmSync(bundleDirectory, { recursive: true, force: true });

test("sidebar preserves navigation order and marks the active route", () => {
  const markup = render("/reports");
  const labels = ["Dashboard", "Repositories", "Issues", "AI Workflow", "Reports", "Knowledge Base", "Notifications", "Settings"];
  let prior = -1;
  for (const label of labels) {
    const index = markup.indexOf(`>${label}</span>`);
    assert.ok(index > prior, `${label} follows the approved navigation order`);
    prior = index;
  }
  assert.match(markup, /class="app-sidebar__link is-active"[^>]*aria-current="page"[^>]*href="\/reports"/);
  assert.equal((markup.match(/app-sidebar__link-icon/g) ?? []).length, 8);
});

test("sidebar preserves the profile destination and mobile drawer state", () => {
  const markup = render("/dashboard", true);
  assert.match(markup, /app-sidebar is-mobile-open/);
  assert.match(markup, /href="\/profile"/);
  assert.doesNotMatch(markup, /online/i);
  assert.doesNotMatch(markup, /Hitesh-1501|badgujarhitesh/i);
});

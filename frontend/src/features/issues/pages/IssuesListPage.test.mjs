import assert from "node:assert/strict";
import test from "node:test";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL, URL } from "node:url";
import { build } from "esbuild";

const bundleDirectory = mkdtempSync(join(tmpdir(), "devpilot-mobile-issues-test-"));
const bundlePath = join(bundleDirectory, "mobile-issues.mjs");
await build({
  stdin: {
    contents: `import React from "react";
      import { renderToStaticMarkup } from "react-dom/server";
      import { MobileIssueCards } from "./IssuesListPage";
      export function render() {
        const issue = {
          id: "issue-1", repository_id: "repo-1", github_id: 1, number: 42,
          title: "A very long issue title remains readable on a narrow viewport",
          body: null, state: "open", html_url: "https://example.test/issues/42",
          labels: ["priority:high"], author_login: "developer", assignee_login: null,
          comments_count: 0, github_created_at: "2026-10-20T09:00:00Z",
          github_updated_at: "2026-10-21T09:00:00Z", closed_at: null,
          synced_at: "2026-10-21T09:00:00Z"
        };
        const repositories = new Map([["repo-1", { id: "repo-1", name: "repository-with-a-long-name" }]]);
        return renderToStaticMarkup(React.createElement(MobileIssueCards, {
          issues: [issue], repositories, onOpen() {}, onAnalyze() {}
        }));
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
    setup(esbuild) {
      esbuild.onLoad({ filter: /\.svg$/ }, () => ({ contents: `export default "test-asset.svg"`, loader: "js" }));
    },
  }],
  banner: { js: `import { createRequire } from "node:module"; const require = createRequire(${JSON.stringify(fileURLToPath(new URL("../../../../package.json", import.meta.url)))});` },
});

const { render } = await import(pathToFileURL(bundlePath).href);
rmSync(bundleDirectory, { recursive: true, force: true });

test("mobile issue cards preserve issue identity, repository, status, priority and actions", () => {
  const markup = render();
  assert.match(markup, /<ul class="issues-mobile-list" aria-label="Issues">/);
  assert.match(markup, /#42/);
  assert.match(markup, /A very long issue title remains readable on a narrow viewport/);
  assert.match(markup, /repository-with-a-long-name/);
  assert.match(markup, />High</);
  assert.match(markup, />Open</);
  assert.match(markup, />Analyze</);
  assert.equal((markup.match(/<button/g) ?? []).length, 2);
});

test("responsive issue styles swap the table for cards without page-level overflow", () => {
  const css = readFileSync(fileURLToPath(new URL("../styles/issues-list.css", import.meta.url)), "utf8");
  assert.match(css, /@media\s*\(max-width:\s*700px\)/);
  assert.match(css, /\.issues-table\s*\{\s*display:\s*none/);
  assert.match(css, /\.issues-mobile-list\s*\{\s*display:\s*grid/);
  assert.match(css, /overflow-wrap:\s*anywhere/);
}
);

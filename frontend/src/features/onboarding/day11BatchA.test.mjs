import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { URL } from "node:url";

const source = (relativePath) => readFile(new URL(relativePath, import.meta.url), "utf8");

test("login redirect is immediate and duplicate-safe without an artificial timer", async () => {
  const login = await source("../auth/pages/LoginPage.tsx");
  assert.match(login, /if \(isConnecting \|\| !online\) return/);
  assert.match(login, /window\.location\.assign\(getGitHubLoginUrl\(\)\)/);
  assert.doesNotMatch(login, /setTimeout/);
  assert.match(login, /disabled=\{isConnecting \|\| !online\}/);
});

test("configuration save shows honest indeterminate progress", async () => {
  const page = await source("./pages/ProjectConfigurationPage.tsx");
  const overlay = await source("./components/SaveProgressOverlay.tsx");
  assert.doesNotMatch(page, /Math\.random|setInterval|saveProgress/);
  assert.doesNotMatch(overlay, /aria-valuenow|percent/);
  assert.match(overlay, /Configuration save in progress/);
});

test("repository and permission failures expose explicit safe retries", async () => {
  const repositories = await source("./pages/RepositoryAccessPage.tsx");
  const permissions = await source("./pages/PermissionsPage.tsx");
  assert.match(repositories, /Repositories unavailable/);
  assert.match(repositories, /> Retry</);
  assert.match(permissions, /> Retry</);
  assert.match(repositories, /classifyApiError/);
  assert.match(permissions, /classifyApiError/);
});

test("all scoped motion styles provide reduced-motion alternatives", async () => {
  for (const stylesheet of ["../landing/styles/landing.css", "../auth/styles/login.css", "../auth/styles/github-callback.css", "./styles/onboarding.css", "./styles/configuration.css", "./styles/repository-access.css", "./styles/permissions.css", "./styles/project-configuration.css", "./styles/save-progress.css", "./styles/ready.css"]) {
    assert.match(await source(stylesheet), /prefers-reduced-motion\s*:\s*reduce/);
  }
});

test("landing anchors use reduced-motion-aware smooth navigation and real scroll state", async () => {
  const page = await source("../landing/pages/LandingPage.tsx");
  const navbar = await source("../landing/components/LandingNavbar.tsx");
  const styles = await source("../landing/styles/landing.css");

  assert.match(page, /scrollIntoView\(\{ behavior: reduceMotion \? "auto" : "smooth"/);
  assert.match(page, /requestAnimationFrame\(updateScrollState\)/);
  assert.match(page, /--landing-scroll-progress/);
  assert.match(navbar, /aria-current=\{activeSection === item\.href\.slice\(1\) \? "location"/);
  assert.match(styles, /\.landing-scroll-progress/);
  assert.match(styles, /prefers-reduced-motion\s*:\s*reduce/);
});

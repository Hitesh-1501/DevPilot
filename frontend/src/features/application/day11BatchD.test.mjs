import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { URL } from "node:url";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const dashboard = read("../dashboard/pages/DashboardPage.tsx");
const dashboardCss = read("../dashboard/styles/dashboard.css");
const repositories = read("../repositories/pages/RepositoriesPage.tsx");
const repositoryDetails = read("../repositories/pages/RepositoryDetailsPage.tsx");
const repositoryCss = read("../repositories/styles/repositories.css");
const issues = read("../issues/pages/IssuesListPage.tsx");
const issuesCss = read("../issues/styles/issues-list.css");
const reports = read("./pages/ReportsPage.tsx");
const reportDetails = read("./pages/ReportDetailsPage.tsx");
const profile = read("./pages/ProfilePage.tsx");
const profileQueries = read("./hooks/useProfileData.ts");
const applicationCss = read("./styles/application.css");
const section04Css = read("../../styles/repository-issue-pages.css");

test("dashboard uses a layout skeleton only before real data and preserves stale data on refresh failure", () => {
  assert.match(dashboard, /loading && !data \? <DashboardSkeleton/);
  assert.match(dashboard, /Previously loaded dashboard data remains visible/);
  assert.doesNotMatch(dashboard, /catch \(reason\)[\s\S]{0,120}setData\(null\)/);
  assert.match(dashboard, /aria-busy=\{loading\}/);
  assert.match(dashboard, /data\.workflow_count === 0/);
  assert.match(dashboard, /className="dashboard-first-workflow"/);
  assert.match(dashboard, /No AI workflows yet/);
  assert.match(dashboard, /hasNoWorkflowHistory \? <section/);
  assert.match(dashboardCss, /\.dashboard-first-workflow/);
});

test("repository loading and filtering distinguish initial, stale, and filtered-empty states", () => {
  assert.match(repositories, /loading && repositories\.length === 0/);
  assert.match(repositories, /repositories-list\$\{loading \? " is-refreshing"/);
  assert.match(repositories, /search \|\| visibility \|\| language/);
  assert.match(repositoryDetails, /RepositoryDetailSkeleton/);
  assert.match(repositories, /handleSync/);
  assert.doesNotMatch(repositories, /useEffect\([\s\S]{0,120}syncRepositories/);
  assert.match(repositories, /aria-haspopup="listbox"/);
  assert.match(repositories, /role="option"/);
  assert.match(repositories, /GITHUB_CREDENTIAL_MIGRATION_REQUIRED/);
  assert.match(repositories, /Review GitHub connection/);
  assert.doesNotMatch(repositories, /<select value=\{visibility\}/);
  assert.match(repositoryCss, /repositories-filter__menu/);
  assert.match(repositoryCss, /box-shadow:0 0 0 2px rgba\(139,92,246,\.16\)/);
  assert.match(section04Css, /@media \(max-width: 900px\)[\s\S]*\.repositories-toolbar \{ grid-template-columns:repeat\(2,minmax\(0,1fr\)\); \}/);
  assert.match(section04Css, /\.repositories-search \{ grid-column:1\/-1; \}/);
});

test("issues retain responsive cards and separate global empty from filtered empty", () => {
  assert.match(issues, /function MobileIssueCards/);
  assert.match(issues, /loading && issues\.length === 0/);
  assert.match(issues, /No matching issues/);
  assert.match(issues, /selectedRepositoryId !== "all"/);
  assert.match(issuesCss, /@media\(max-width:700px\)/);
});

test("reports preserve loaded evidence during refresh and animate only rendered chart geometry", () => {
  assert.match(reports, /reports-loaded\$\{loading \? " is-refreshing"/);
  assert.match(reports, /Previously loaded report data remains visible/);
  assert.match(reports, /pathLength=\{1\}/);
  assert.match(reports, /trendPath\(data\)/);
  assert.doesNotMatch(reports, /Math\.random|sample data/i);
});

test("report details continue to render persisted workflow evidence without execution motion", () => {
  assert.match(reportDetails, /ReportDetailsContent\(\{ run, publication \}/);
  assert.match(reportDetails, /groupedTimelineEvents\(run\.events\)/);
  assert.match(reportDetails, /run\.post_change\?\.testing/);
  assert.doesNotMatch(reportDetails, /executeAgent|startAgent|runAgent|mutateAsync/);
});

test("profile cache remains authoritative and cached data avoids skeleton flashes", () => {
  assert.match(profileQueries, /refetchOnMount: false/g);
  assert.match(profile, /supportLoading && !analytics \? <ProfileChartSkeleton/);
  assert.match(profile, /analytics\?\.cache\.state === "stale"/);
  assert.match(profile, /queryClient\.setQueryData\(profileQueryKeys\.analytics/);
});

test("all Batch D skeletons and chart motion have reduced-motion equivalents", () => {
  for (const css of [dashboardCss, repositoryCss, issuesCss, applicationCss]) {
    assert.match(css, /prefers-reduced-motion:reduce/);
  }
  assert.match(applicationCss, /reports-trend__line/);
  assert.match(applicationCss, /profile-activity-chart rect/);
  assert.match(applicationCss, /animation:none!important/);
});

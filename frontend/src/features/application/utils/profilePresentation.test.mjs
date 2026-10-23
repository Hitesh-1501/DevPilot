import assert from "node:assert/strict";
import test from "node:test";
import { activityChartScale, contributionLevel, contributionMonthLabels, filterActivityBuckets, filterContributionWeeks, githubProfileUrl, profileActivityDestination, profileActivitySeries, profileIdentity, profileInitials, profileMetrics, sortProfileActivity, topLanguageShares } from "./profilePresentation.ts";

test("profile identity maps real values and handles missing optional data", () => {
  const base = { id: "u1", username: "hitesh", name: null, email: "", avatar_url: null, created_at: "2026-01-01T00:00:00Z", last_login_at: null, onboarding_completed: true };
  assert.deepEqual(profileIdentity(base), { displayName: "hitesh", handle: "@hitesh", email: "Not available" });
  assert.equal(profileInitials("Hitesh Badgujar", "hitesh"), "HB");
});

test("profile metrics combine persisted workflows with read-only GitHub analytics", () => {
  const dashboard = { repository_count: 4, workflow_count: 9 };
  const analytics = { repositories: { owned_repository_count: 6, total_stars: 14 }, contributions: { total: 27 } };
  assert.deepEqual(profileMetrics(dashboard, analytics), { repositories: 6, contributions: 27, workflows: 9, stars: 14 });
  assert.deepEqual(profileMetrics(null), { repositories: null, contributions: null, workflows: null, stars: null });
});

test("contribution heatmap uses GitHub levels and derives month labels", () => {
  assert.equal(contributionLevel("THIRD_QUARTILE", 8), 3);
  assert.equal(contributionLevel("NONE", 0), 0);
  assert.equal(contributionLevel("future-level", 2), 1);
  const labels = contributionMonthLabels([
    { days: [{ date: "2026-01-25" }] },
    { days: [{ date: "2026-02-01" }] },
    { days: [{ date: "2026-02-08" }] },
  ]);
  assert.deepEqual(labels.map(({ index, label }) => [index, label]), [[0, "Jan"], [1, "Feb"]]);
});

test("activity scale and language grouping use returned numeric evidence", () => {
  assert.equal(activityChartScale([{ commits: 2, pull_requests: 1, issues: 1 }, { commits: 7, pull_requests: 0, issues: 0 }]), 7);
  const languages = [
    { name: "TypeScript", bytes: 60, percentage: 60 },
    { name: "Kotlin", bytes: 20, percentage: 20 },
    { name: "Python", bytes: 10, percentage: 10 },
    { name: "CSS", bytes: 5, percentage: 5 },
    { name: "HTML", bytes: 3, percentage: 3 },
    { name: "Shell", bytes: 2, percentage: 2 },
  ];
  assert.deepEqual(topLanguageShares(languages, 5).at(-1), { name: "Other", bytes: 5, percentage: 5 });
});

test("profile chart ranges filter only the evidence already returned by the backend", () => {
  const weeks = [
    { days: [{ date: "2026-01-04", count: 1, level: "FIRST_QUARTILE" }] },
    { days: [{ date: "2026-05-03", count: 2, level: "SECOND_QUARTILE" }] },
    { days: [{ date: "2026-10-04", count: 3, level: "THIRD_QUARTILE" }] },
  ];
  assert.deepEqual(filterContributionWeeks(weeks, 6).flatMap((week) => week.days).map((day) => day.date), ["2026-05-03", "2026-10-04"]);
  const buckets = Array.from({ length: 30 }, (_, index) => ({ date: `2026-10-${String(index + 1).padStart(2, "0")}`, commits: index, pull_requests: 0, issues: 0 }));
  assert.equal(filterActivityBuckets(buckets, 7).length, 7);
  assert.equal(filterActivityBuckets(buckets, 7)[0].date, "2026-10-24");
});

test("repository activity always maps the three supported legend series", () => {
  assert.deepEqual(profileActivitySeries, [
    { key: "commits", label: "Commits", tone: "green" },
    { key: "pull_requests", label: "Pull requests", tone: "purple" },
    { key: "issues", label: "Issues", tone: "blue" },
  ]);
});

test("GitHub URLs are derived only from valid saved usernames", () => {
  assert.equal(githubProfileUrl("Hitesh-1501"), "https://github.com/Hitesh-1501");
  assert.equal(githubProfileUrl("owner/repo"), null);
  assert.equal(githubProfileUrl(""), null);
});

test("recent activity is newest first and limited", () => {
  const events = [
    { id: "old", created_at: "2026-01-01T00:00:00Z" },
    { id: "new", created_at: "2026-01-03T00:00:00Z" },
    { id: "middle", created_at: "2026-01-02T00:00:00Z" },
  ];
  assert.deepEqual(sortProfileActivity(events, 2).map(({ id }) => id), ["new", "middle"]);
});

test("activity navigation accepts local routes and rejects external destinations", () => {
  assert.equal(profileActivityDestination("/issues/repo/6/workflow?runId=1"), "/issues/repo/6/workflow?runId=1");
  assert.equal(profileActivityDestination("https://example.com"), null);
  assert.equal(profileActivityDestination("//example.com/path"), null);
});

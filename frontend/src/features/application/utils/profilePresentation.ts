import type { CurrentUser } from "../../auth/api/profileApi";
import type { DashboardData, Notification, ProfileAnalyticsData } from "../api/applicationApi";

export function profileIdentity(profile: CurrentUser) {
  const username = profile.username?.trim() || "";
  return {
    displayName: profile.name?.trim() || username || "Account profile",
    handle: username ? `@${username}` : "Not available",
    email: profile.email?.trim() || "Not available",
  };
}

export function githubProfileUrl(username: string | null | undefined) {
  const normalized = username?.trim();
  if (!normalized || !/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$/.test(normalized)) return null;
  return `https://github.com/${normalized}`;
}

export function profileMetrics(dashboard: DashboardData | null, analytics: ProfileAnalyticsData | null = null) {
  return {
    repositories: analytics?.repositories.owned_repository_count ?? dashboard?.repository_count ?? null,
    contributions: analytics?.contributions.total ?? null,
    workflows: dashboard?.workflow_count ?? null,
    stars: analytics?.repositories.total_stars ?? null,
  };
}

export function contributionLevel(level: string, count: number) {
  const levels: Record<string, number> = {
    NONE: 0,
    FIRST_QUARTILE: 1,
    SECOND_QUARTILE: 2,
    THIRD_QUARTILE: 3,
    FOURTH_QUARTILE: 4,
  };
  return levels[level.toUpperCase()] ?? (count > 0 ? 1 : 0);
}

export function contributionMonthLabels(weeks: ProfileAnalyticsData["contributions"]["weeks"]) {
  let previous = "";
  return weeks.flatMap((week, index) => {
    const value = week.days[0]?.date;
    if (!value) return [];
    const date = new Date(`${value}T00:00:00Z`);
    if (Number.isNaN(date.getTime())) return [];
    const key = `${date.getUTCFullYear()}-${date.getUTCMonth()}`;
    if (key === previous) return [];
    previous = key;
    return [{ index, label: date.toLocaleDateString([], { month: "short", timeZone: "UTC" }) }];
  });
}

export function filterContributionWeeks(
  weeks: ProfileAnalyticsData["contributions"]["weeks"],
  months: number,
) {
  const datedDays = weeks.flatMap((week) => week.days).filter((day) => !Number.isNaN(Date.parse(`${day.date}T00:00:00Z`)));
  const lastDateValue = datedDays.at(-1)?.date;
  if (!lastDateValue || months <= 0) return [];
  const cutoff = new Date(`${lastDateValue}T00:00:00Z`);
  cutoff.setUTCMonth(cutoff.getUTCMonth() - months);
  return weeks.filter((week) => week.days.some((day) => Date.parse(`${day.date}T00:00:00Z`) > cutoff.getTime()));
}

export function filterActivityBuckets(
  buckets: ProfileAnalyticsData["activity"]["buckets"],
  days: number,
) {
  if (days <= 0) return [];
  return buckets.slice(-days);
}

export const profileActivitySeries = [
  { key: "commits", label: "Commits", tone: "green" },
  { key: "pull_requests", label: "Pull requests", tone: "purple" },
  { key: "issues", label: "Issues", tone: "blue" },
] as const;

export function activityChartScale(buckets: ProfileAnalyticsData["activity"]["buckets"]) {
  return Math.max(1, ...buckets.flatMap((bucket) => [bucket.commits, bucket.pull_requests, bucket.issues]));
}

export function topLanguageShares(languages: ProfileAnalyticsData["languages"]["languages"], limit = 5) {
  const ordered = [...languages].filter((item) => item.bytes > 0).sort((a, b) => b.bytes - a.bytes);
  if (ordered.length <= limit) return ordered;
  const shown = ordered.slice(0, Math.max(limit - 1, 1));
  const remainder = ordered.slice(shown.length);
  const totalBytes = ordered.reduce((total, item) => total + item.bytes, 0);
  const remainderBytes = remainder.reduce((total, item) => total + item.bytes, 0);
  return [...shown, {
    name: "Other",
    bytes: remainderBytes,
    percentage: totalBytes ? Math.round(remainderBytes * 1000 / totalBytes) / 10 : 0,
  }];
}

export function sortProfileActivity(notifications: Notification[], limit = 6) {
  return [...notifications]
    .sort((left, right) => Date.parse(right.created_at) - Date.parse(left.created_at))
    .slice(0, limit);
}

export function profileActivityDestination(resourceUrl: string | null) {
  if (!resourceUrl?.startsWith("/") || resourceUrl.startsWith("//")) return null;
  try {
    const parsed = new URL(resourceUrl, "https://devpilot.local");
    return parsed.origin === "https://devpilot.local" ? `${parsed.pathname}${parsed.search}${parsed.hash}` : null;
  } catch {
    return null;
  }
}

export function profileInitials(name: string, username: string) {
  const value = name.trim() || username.trim();
  if (!value) return "?";
  return value.split(/[\s._-]+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

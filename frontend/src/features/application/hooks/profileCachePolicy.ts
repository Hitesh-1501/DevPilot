export const PROFILE_DASHBOARD_STALE_MS = 60_000;
export const PROFILE_DASHBOARD_GC_MS = 15 * 60_000;
export const PROFILE_ANALYTICS_STALE_MS = 15 * 60_000;
export const PROFILE_ANALYTICS_GC_MS = 24 * 60 * 60_000;
export const PROFILE_ACTIVITY_STALE_MS = 60_000;
export const PROFILE_ACTIVITY_GC_MS = 10 * 60_000;

export const profileQueryKeys = {
  root: ["profile-data"] as const,
  dashboardRoot: ["profile-data", "dashboard"] as const,
  dashboard: (userId: string) => ["profile-data", "dashboard", userId] as const,
  analyticsRoot: ["profile-data", "github-analytics"] as const,
  analytics: (userId: string) => ["profile-data", "github-analytics", userId] as const,
  activity: (userId: string) => ["profile-data", "recent-activity", userId] as const,
};

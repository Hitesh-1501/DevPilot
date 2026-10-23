import { useQuery } from "@tanstack/react-query";
import {
  getDashboard,
  getNotifications,
  getProfileAnalytics,
} from "../api/applicationApi";
import {
  PROFILE_ACTIVITY_GC_MS,
  PROFILE_ACTIVITY_STALE_MS,
  PROFILE_ANALYTICS_GC_MS,
  PROFILE_ANALYTICS_STALE_MS,
  PROFILE_DASHBOARD_GC_MS,
  PROFILE_DASHBOARD_STALE_MS,
  profileQueryKeys,
} from "./profileCachePolicy";

export { profileQueryKeys } from "./profileCachePolicy";

export function useProfileSupportingData(userId: string | undefined) {
  const enabled = Boolean(userId);
  const dashboard = useQuery({
    queryKey: profileQueryKeys.dashboard(userId ?? "none"),
    queryFn: getDashboard,
    enabled,
    staleTime: PROFILE_DASHBOARD_STALE_MS,
    gcTime: PROFILE_DASHBOARD_GC_MS,
    refetchOnMount: true,
  });
  const analytics = useQuery({
    queryKey: profileQueryKeys.analytics(userId ?? "none"),
    queryFn: () => getProfileAnalytics(false),
    enabled,
    staleTime: PROFILE_ANALYTICS_STALE_MS,
    gcTime: PROFILE_ANALYTICS_GC_MS,
    refetchOnMount: false,
  });
  const activity = useQuery({
    queryKey: profileQueryKeys.activity(userId ?? "none"),
    queryFn: () => getNotifications({ page: 1, per_page: 8 }),
    enabled,
    staleTime: PROFILE_ACTIVITY_STALE_MS,
    gcTime: PROFILE_ACTIVITY_GC_MS,
    refetchOnMount: false,
  });
  return { dashboard, analytics, activity };
}

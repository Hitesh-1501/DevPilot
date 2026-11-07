import { QueryClient } from "@tanstack/react-query";
import { shouldRetryQuery } from "../api/errorMessage";

export const queryClient = new QueryClient({
  defaultOptions: {
    // The connectivity gate revalidates the session before refreshing active
    // reads, so TanStack must not race it with an automatic reconnect refetch.
    queries: { retry: shouldRetryQuery, refetchOnWindowFocus: false, refetchOnReconnect: false },
    // Mutations must fail explicitly while disconnected rather than becoming a
    // paused operation that TanStack Query could replay after reconnection.
    mutations: { retry: false, networkMode: "always" },
  },
});

export function clearServerState(): void {
  void queryClient.cancelQueries();
  queryClient.clear();
}

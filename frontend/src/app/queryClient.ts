import { QueryClient } from "@tanstack/react-query";
import { shouldRetryQuery } from "../api/errorMessage";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: shouldRetryQuery, refetchOnWindowFocus: false },
    mutations: { retry: false },
  },
});

export function clearServerState(): void {
  void queryClient.cancelQueries();
  queryClient.clear();
}

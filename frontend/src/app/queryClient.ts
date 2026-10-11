import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

export function clearServerState(): void {
  void queryClient.cancelQueries();
  queryClient.clear();
}

import axios from "axios";

export function aiError(error: unknown, fallback: string): string {
  if (!navigator.onLine) return "You are offline. Reconnect, then refresh before retrying.";
  if (!axios.isAxiosError(error)) return fallback;
  if (error.response?.status === 401) return "Your session expired. Sign in again.";
  if (error.response?.status === 403) return "You do not have permission to access this issue.";
  if (error.code === "ECONNABORTED") return "The request timed out. Refresh to check the saved result before retrying.";
  return error.response?.data?.error?.message ?? fallback;
}

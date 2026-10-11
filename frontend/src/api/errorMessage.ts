import axios from "axios";

interface ApiErrorBody {
  error?: { message?: string };
  message?: string;
  detail?: string;
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError<ApiErrorBody>(error)) return fallback;

  if (error.code === "ECONNABORTED") {
    return "The request took too long. Check your connection and try again.";
  }

  if (!error.response) {
    return "DevPilot could not reach the server. Check your connection and try again.";
  }

  const providerMessage =
    error.response.data?.error?.message ??
    error.response.data?.message ??
    error.response.data?.detail;

  if (providerMessage) return providerMessage;

  if (error.response.status === 401) return "Your session has expired. Sign in again.";
  if (error.response.status === 403) return "You do not have permission to access this repository.";
  if (error.response.status === 429) return "GitHub's rate limit was reached. Try again later.";
  if (error.response.status >= 500) return "The service is temporarily unavailable. Try again.";
  return fallback;
}

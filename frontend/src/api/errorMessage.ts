import axios from "axios";

interface ApiErrorBody {
  error?: { code?: string; message?: string };
  message?: string;
  detail?: string;
}

export type ApiErrorKind = "offline" | "aborted" | "network" | "timeout" | "unauthorized" | "forbidden" | "billing" | "rate_limit" | "server" | "domain" | "unknown";

export interface ApiErrorClassification {
  kind: ApiErrorKind;
  message: string;
  status: number | null;
  retryable: boolean;
}

const responseMessage = (body: ApiErrorBody | undefined): string | null => {
  const value = body?.error?.message ?? body?.message ?? body?.detail;
  return typeof value === "string" && value.trim() ? value : null;
};

export function classifyApiError(error: unknown, fallback: string, options: { online?: boolean } = {}): ApiErrorClassification {
  const online = options.online ?? (typeof navigator === "undefined" || typeof navigator.onLine !== "boolean" || navigator.onLine);
  if (!online) return { kind: "offline", message: "You are offline. Reconnect, then try again.", status: null, retryable: true };
  if (!axios.isAxiosError<ApiErrorBody>(error)) return { kind: "unknown", message: fallback, status: null, retryable: false };
  if (error.code === "ERR_CANCELED") return { kind: "aborted", message: "The request was cancelled.", status: error.response?.status ?? null, retryable: false };
  if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") return { kind: "timeout", message: "The request timed out. Check the saved state before trying again.", status: error.response?.status ?? null, retryable: true };
  if (!error.response) return { kind: "network", message: "DevPilot could not reach the server. Check your connection and try again.", status: null, retryable: true };

  const status = error.response.status;
  const savedMessage = responseMessage(error.response.data);
  if (status === 401) return { kind: "unauthorized", message: "Your session expired. Please sign in again.", status, retryable: false };
  if (status === 403) return { kind: "forbidden", message: "You do not have permission to perform this action.", status, retryable: false };
  if (status === 402) return { kind: "billing", message: savedMessage ?? "The AI provider requires billing or quota attention before this request can continue.", status, retryable: false };
  if (status === 408 || status === 504) return { kind: "timeout", message: savedMessage ?? "The request timed out. Check the saved state before trying again.", status, retryable: true };
  if (status === 429) return { kind: "rate_limit", message: savedMessage ?? "The service rate limit was reached. Try again later.", status, retryable: true };
  if (status >= 500) return { kind: "server", message: savedMessage ?? "The service is temporarily unavailable. Try again.", status, retryable: true };
  return { kind: "domain", message: savedMessage ?? fallback, status, retryable: false };
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  return classifyApiError(error, fallback).message;
}

export function getApiErrorCode(error: unknown): string | null {
  if (!axios.isAxiosError<ApiErrorBody>(error)) return null;
  const code = error.response?.data?.error?.code;
  return typeof code === "string" && code.trim() ? code : null;
}

export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  if (failureCount >= 1) return false;
  return ["network", "timeout", "rate_limit", "server"].includes(classifyApiError(error, "The request failed.").kind);
}

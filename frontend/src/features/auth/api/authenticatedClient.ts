import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { API_BASE_URL } from "../../../api/client";
import { clearServerState } from "../../../app/queryClient";
import { useOnboardingStore } from "../../onboarding/store/onboardingStore";
import { useProfileStore } from "../store/profileStore";
import { useAuthStore } from "../store/authStore";
import { refreshAccessToken } from "./authApi";
import { rememberSessionExpired } from "../utils/sessionNotice";

export const authenticatedClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15_000,
  // Private-repository authorization begins with an authenticated cross-origin
  // request to the API. Credentials are required so the browser accepts the
  // short-lived HttpOnly OAuth binding cookie returned by that endpoint.
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

authenticatedClient.interceptors.request.use((config) => {
  const accessToken = useAuthStore.getState().accessToken;

  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }

  return config;
});

// The access token expires (30 min by default) well before most
// sessions end. Without this, every request after expiry 401s forever
// — nothing else in the app was refreshing it. This interceptor
// refreshes once and retries the original request transparently;
// concurrent 401s during that refresh all wait on the same in-flight
// promise rather than firing a refresh call each, and only a genuine
// refresh failure (expired/invalid refresh token) signs the user out.
let refreshPromise: Promise<string> | null = null;

class SessionChangedError extends Error {}
class MissingRefreshTokenError extends Error {}
let redirectingToLogin = false;

async function getRefreshedAccessToken(): Promise<string> {
  if (refreshPromise) return refreshPromise;

  const authState = useAuthStore.getState();
  const refreshToken = authState.refreshToken;
  const sessionVersion = authState.sessionVersion;

  if (!refreshToken) {
    throw new MissingRefreshTokenError("No refresh token available.");
  }

  refreshPromise = refreshAccessToken(refreshToken)
    .then((tokens) => {
      const currentAuth = useAuthStore.getState();
      if (
        currentAuth.sessionVersion !== sessionVersion ||
        currentAuth.refreshToken !== refreshToken ||
        !currentAuth.isAuthenticated
      ) {
        throw new SessionChangedError("Authentication session changed.");
      }

      useAuthStore.getState().setTokens(tokens);
      return tokens.access_token;
    })
    .finally(() => {
      refreshPromise = null;
    });

  return refreshPromise;
}

function redirectToLogin() {
  if (redirectingToLogin) return;
  redirectingToLogin = true;
  rememberSessionExpired();

  useOnboardingStore.getState().resetOnboarding();
  useProfileStore.getState().clearProfile();
  clearServerState();
  useAuthStore.getState().clearAuth();

  if (window.location.pathname !== "/login") {
    window.location.href = "/login";
  }
}

function isTerminalRefreshFailure(error: unknown): boolean {
  if (error instanceof MissingRefreshTokenError) return true;
  if (!axios.isAxiosError(error)) return false;
  const status = error.response?.status;
  return status === 400 || status === 401 || status === 403;
}

authenticatedClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retried?: boolean })
      | undefined;

    const isAuthError = error.response?.status === 401;
    const isRefreshCall = originalRequest?.url?.includes("/auth/refresh");

    if (!isAuthError || !originalRequest || originalRequest._retried || isRefreshCall) {
      return Promise.reject(error);
    }

    originalRequest._retried = true;

    try {
      const newAccessToken = await getRefreshedAccessToken();

      if (!originalRequest.headers) {
        originalRequest.headers = new axios.AxiosHeaders();
      }
      originalRequest.headers.set("Authorization", `Bearer ${newAccessToken}`);

      return authenticatedClient(originalRequest);
    } catch (refreshError) {
      if (refreshError instanceof SessionChangedError) {
        return Promise.reject(refreshError);
      }

      if (isTerminalRefreshFailure(refreshError)) {
        redirectToLogin();
      }

      return Promise.reject(refreshError);
    }
  },
);

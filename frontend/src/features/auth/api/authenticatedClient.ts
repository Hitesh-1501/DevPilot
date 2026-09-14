import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { API_BASE_URL } from "../../../api/client";
import { useAuthStore } from "../store/authStore";
import { refreshAccessToken } from "./authApi";

export const authenticatedClient = axios.create({
  baseURL: API_BASE_URL,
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

async function getRefreshedAccessToken(): Promise<string> {
  if (refreshPromise) return refreshPromise;

  const refreshToken = useAuthStore.getState().refreshToken;

  if (!refreshToken) {
    throw new Error("No refresh token available.");
  }

  refreshPromise = refreshAccessToken(refreshToken)
    .then((tokens) => {
      useAuthStore.getState().setTokens(tokens);
      return tokens.access_token;
    })
    .finally(() => {
      refreshPromise = null;
    });

  return refreshPromise;
}

function redirectToLogin() {
  useAuthStore.getState().clearAuth();

  if (window.location.pathname !== "/login") {
    window.location.href = "/login";
  }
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
    } catch {
      redirectToLogin();
      return Promise.reject(error);
    }
  },
);

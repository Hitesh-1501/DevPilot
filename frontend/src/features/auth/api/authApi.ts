import { apiClient, API_BASE_URL } from "../../../api/client";

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface GitHubOAuthExchangeRequest {
  code: string;
}

/**
 * Starts the backend-owned GitHub OAuth flow.
 *
 * The backend creates and validates the OAuth state, then redirects
 * GitHub back to the frontend callback URL.
 */
export const getGitHubLoginUrl = (): string =>
  `${API_BASE_URL}/auth/github`;

export const exchangeGitHubHandoffCode = async (
  code: string,
): Promise<AuthTokenResponse> => {
  const { data } = await apiClient.post<AuthTokenResponse>(
    "/auth/github/exchange",
    { code } satisfies GitHubOAuthExchangeRequest,
  );

  return data;
};

/**
 * Exchanges a refresh token for a new access/refresh token pair.
 *
 * Uses the plain (unauthenticated) client deliberately — an expired
 * access token has nothing to add to this request, and attaching one
 * via authenticatedClient would risk this call itself 401ing.
 */
export const refreshAccessToken = async (
  refreshToken: string,
): Promise<AuthTokenResponse> => {
  const { data } = await apiClient.post<AuthTokenResponse>(
    "/auth/refresh",
    { refresh_token: refreshToken },
  );

  return data;
};

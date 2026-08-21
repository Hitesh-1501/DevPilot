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

import { apiClient } from "../../../api/client";
import { authenticatedClient } from "./authenticatedClient";

// Kept separate from authApi.ts on purpose: authenticatedClient imports
// authApi (for token refresh), so authApi can't import authenticatedClient
// back without creating an import cycle.

export interface CurrentUser {
  id: string;
  email: string;
  username: string;
  name: string | null;
  avatar_url: string | null;
  created_at: string;
  last_login_at: string | null;
  /** True once the user has saved a project configuration. */
  onboarding_completed: boolean;
}

export const getCurrentUser = async (): Promise<CurrentUser> => {
  const { data } = await authenticatedClient.get<CurrentUser>("/auth/me");
  return data;
};

/**
 * Revokes the server-side session for a refresh token.
 *
 * Uses the plain client: the endpoint is authorised by the refresh token
 * in the body, and an already-expired access token must not block logout.
 */
export const revokeSession = async (refreshToken: string): Promise<void> => {
  await apiClient.post("/auth/logout", { refresh_token: refreshToken });
};

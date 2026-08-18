const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface CurrentUser {
  id: string;
  email: string;
  name: string | null;
  avatar_url: string | null;
  created_at: string;
  last_login_at: string | null;
}

export const getGitHubLoginUrl = () => {
  return `${API_BASE_URL}/auth/github`;
};

export async function exchangeGitHubCode(
  code: string,
): Promise<AuthTokens> {
  const response = await fetch(
    `${API_BASE_URL}/auth/github/exchange`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ code }),
    },
  );

  if (!response.ok) {
    throw new Error("Unable to complete GitHub authentication.");
  }

  return response.json();
}

export async function getCurrentUser(
  accessToken: string,
): Promise<CurrentUser> {
  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!response.ok) {
    throw new Error("Unable to load the authenticated user.");
  }

  return response.json();
}
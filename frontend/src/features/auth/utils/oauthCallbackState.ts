const CALLBACK_MESSAGES: Record<string, string> = {
  oauth_denied: "GitHub authorization was cancelled.",
  oauth_state_invalid: "This sign-in request expired or came from a different browser. Please try again.",
  oauth_code_missing: "GitHub did not return a sign-in code. Please try again.",
  oauth_failed: "GitHub sign-in could not be completed. Please try again.",
  private_scope_missing: "GitHub did not grant private repository access. Your existing sign-in remains active.",
};

export function getOAuthCallbackProblem(search: string): string | null {
  const params = new URLSearchParams(search);
  const code = params.get("code");
  const oauthError = params.get("error");

  if (oauthError) return CALLBACK_MESSAGES[oauthError] ?? "GitHub authorization could not be completed.";
  if (!code) return CALLBACK_MESSAGES.oauth_code_missing;
  return null;
}

export function getOAuthCallbackCode(search: string): string | null {
  return new URLSearchParams(search).get("code");
}

export function getPrivateOAuthResult(search: string): "authorized" | "error" | null {
  const params = new URLSearchParams(search);
  if (params.get("private") === "authorized") return "authorized";
  if (params.get("purpose") === "private" || params.get("purpose") === "private_repository") return "error";
  return null;
}

import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { exchangeGitHubCode, getCurrentUser } from "../api/authApi";

import { useAuthStore } from "../../../store/authStore";
import "../styles/callback.css";

export default function GitHubCallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const setSession = useAuthStore((state) => state.setSession);

  const [error, setError] = useState<string | null>(null);

  const hasStarted = useRef(false);

  useEffect(() => {
    if (hasStarted.current) {
      return;
    }

    hasStarted.current = true;

    const completeAuthentication = async () => {
      const code = searchParams.get("code");

      if (!code) {
        setError("GitHub authentication code is missing.");
        return;
      }

      try {
        const tokens = await exchangeGitHubCode(code);

        const user = await getCurrentUser(tokens.access_token);

        setSession(tokens, user);

        navigate("/onboarding/github-connected", { replace: true });
      } catch (err) {
        console.error("GitHub authentication failed:", err);

        setError(
          err instanceof Error ? err.message : "GitHub authentication failed.",
        );
      }
    };

    void completeAuthentication();
  }, [navigate, searchParams, setSession]);

  if (error) {
    return (
      <main className="auth-callback">
        <div className="auth-callback__content">
          <h1>Authentication failed</h1>

          <p>{error}</p>

          <button type="button" onClick={() => navigate("/login")}>
            Return to login
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="auth-callback">
      <div className="auth-callback__content">
        <div className="auth-callback__spinner" />

        <h1>Connecting GitHub</h1>

        <p>Please wait while DevPilot completes authentication.</p>
      </div>
    </main>
  );
}

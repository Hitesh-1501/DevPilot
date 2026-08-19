import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { exchangeGitHubHandoffCode } from "../api/authApi";
import { useAuthStore } from "../store/authStore";
import "../styles/github-callback.css";

export default function GitHubCallbackPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const setTokens = useAuthStore((state) => state.setTokens);
  const hasStarted = useRef(false);

  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (hasStarted.current) return;
    hasStarted.current = true;

    const params = new URLSearchParams(location.search);
    const code = params.get("code");
    const oauthError = params.get("error");
    const oauthErrorDescription = params.get("error_description");

    if (oauthError || !code) {
      setError(
        oauthErrorDescription ||
          oauthError ||
          "GitHub authorization could not be completed.",
      );
      return;
    }

    let cancelled = false;

    const completeOAuth = async () => {
      try {
        const tokens = await exchangeGitHubHandoffCode(code);

        if (cancelled) return;

        setTokens(tokens);

        // The handoff code is one-time. Remove it from the browser history
        // before moving into onboarding.
        window.history.replaceState(
          null,
          "",
          window.location.pathname,
        );

        navigate("/onboarding/configuration", { replace: true });
      } catch (requestError) {
        if (cancelled) return;

        const message =
          requestError instanceof Error
            ? requestError.message
            : "Unable to complete GitHub sign in.";

        setError(message);
      }
    };

    void completeOAuth();

    return () => {
      cancelled = true;
    };
  }, [location.search, navigate, setTokens]);

  if (error) {
    return (
      <main className="devpilot-oauth-callback">
        <section className="devpilot-oauth-callback__card" role="alert">
          <div className="devpilot-oauth-callback__icon">!</div>
          <h1>GitHub connection failed</h1>
          <p>{error}</p>
          <button
            type="button"
            onClick={() => navigate("/login", { replace: true })}
          >
            Back to GitHub login
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="devpilot-oauth-callback" aria-live="polite">
      <section className="devpilot-oauth-callback__card">
        <div className="devpilot-oauth-callback__spinner" />
        <h1>Connecting GitHub</h1>
        <p>Securely completing your DevPilot sign in…</p>
      </section>
    </main>
  );
}

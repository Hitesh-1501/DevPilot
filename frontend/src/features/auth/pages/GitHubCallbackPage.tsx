import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { exchangeGitHubHandoffCode } from "../api/authApi";
import { getCurrentUser } from "../api/profileApi";
import { useOnboardingStore } from "../../onboarding/store/onboardingStore";
import { useAuthStore } from "../store/authStore";
import { useProfileStore } from "../store/profileStore";
import { clearServerState } from "../../../app/queryClient";
import { classifyApiError } from "../../../api/errorMessage";
import { getOAuthCallbackCode, getOAuthCallbackProblem, getPrivateOAuthResult } from "../utils/oauthCallbackState";
import "../styles/github-callback.css";

export default function GitHubCallbackPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const setTokens = useAuthStore((state) => state.setTokens);
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const setProfile = useProfileStore((state) => state.setProfile);
  const clearProfile = useProfileStore((state) => state.clearProfile);
  const resetOnboarding = useOnboardingStore((state) => state.resetOnboarding);

  // React StrictMode can run an effect, clean it up, and run it again.
  // Keep the one-time OAuth exchange promise stable across that cycle.
  const exchangePromiseRef = useRef<
    ReturnType<typeof exchangeGitHubHandoffCode> | null
  >(null);
  const sessionEstablishedRef = useRef(false);

  const [error, setError] = useState<{ message: string; retryable: boolean } | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    setError(null);
    const privateResult = getPrivateOAuthResult(location.search);
    if (privateResult === "authorized") {
      clearServerState();
      window.history.replaceState(null, "", window.location.pathname);
      navigate("/onboarding/repository-access?private=authorized", { replace: true });
      return;
    }
    const callbackProblem = getOAuthCallbackProblem(location.search);
    const code = getOAuthCallbackCode(location.search);

    if (callbackProblem || !code) {
      setError({ message: callbackProblem ?? "GitHub authorization could not be completed.", retryable: false });
      return;
    }

    let active = true;

    if (!exchangePromiseRef.current) {
      exchangePromiseRef.current = exchangeGitHubHandoffCode(code);
    }

    const completeOAuth = async () => {
      try {
        if (!sessionEstablishedRef.current) {
          const tokens = await exchangePromiseRef.current!;

          // The first StrictMode effect may have been cleaned up while the
          // request was in flight. The second effect reuses this same promise.
          if (!active) return;

          // Onboarding state is stored per browser, not per account. Drop
          // whatever a previous sign-in left behind before deciding where
          // this user belongs.
          resetOnboarding();
          clearProfile();
          clearServerState();
          clearAuth();
          setTokens(tokens);
          sessionEstablishedRef.current = true;

          // The handoff code is one-time. Remove it from browser history as
          // soon as the exchange succeeds. A later profile retry must reuse
          // the established session, never replay this exchange mutation.
          window.history.replaceState(
            null,
            "",
            window.location.pathname,
          );
        }

        // Ask the server (the source of truth) whether this user has
        // already finished onboarding. Returning users go straight to
        // the dashboard - no repository selection, permission checks,
        // configuration, or GitHub repository sync again. New users,
        // or any failure to find out, continue through onboarding.
        let destination = "/onboarding/configuration";

        try {
          const profile = await getCurrentUser();
          if (!active) return;
          setProfile(profile);
          if (profile.onboarding_completed) destination = "/dashboard";
        } catch (profileError) {
          if (!active) return;
          const classification = classifyApiError(profileError, "Unable to validate the signed-in account.");
          setError({ message: classification.message, retryable: classification.retryable });
          return;
        }

        navigate(destination, { replace: true });
      } catch (requestError) {
        if (!active) return;
        const classification = classifyApiError(requestError, "Unable to complete GitHub sign in.");
        // A failed exchange can have an uncertain server outcome. Start a new
        // sign-in instead of replaying the one-time handoff mutation.
        setError({ message: classification.message, retryable: false });
      }
    };

    void completeOAuth();

    return () => {
      active = false;
    };
  }, [
    location.search,
    navigate,
    setTokens,
    setProfile,
    clearProfile,
    clearAuth,
    resetOnboarding,
    retryKey,
  ]);

  if (error) {
    const privateResult = getPrivateOAuthResult(location.search);
    return (
      <main className="devpilot-oauth-callback">
        <section className="devpilot-oauth-callback__card is-error" role="alert">
          <div className="devpilot-oauth-callback__icon">!</div>
          <h1>GitHub connection failed</h1>
          <p>{error.message}</p>
          <button
            type="button"
            onClick={() => error.retryable
              ? setRetryKey((current) => current + 1)
              : navigate(privateResult ? "/onboarding/repository-access" : "/login", { replace: true })}
          >
            {error.retryable ? "Retry secure connection" : privateResult ? "Return to repositories" : "Try GitHub sign in again"}
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="devpilot-oauth-callback" aria-live="polite">
      <section className="devpilot-oauth-callback__card is-processing" aria-busy="true">
        <div className="devpilot-oauth-callback__spinner" />
        <h1>Connecting GitHub</h1>
        <p>Securely completing your DevPilot sign in…</p>
      </section>
    </main>
  );
}

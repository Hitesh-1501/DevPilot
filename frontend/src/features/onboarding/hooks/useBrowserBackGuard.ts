import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { leaveOnboarding } from "../utils/onboardingExitPolicy";

/**
 * Intercepts the browser/hardware back action while the user is on a
 * configuration screen and asks for confirmation before leaving the
 * onboarding flow.
 *
 * Confirming leaves setup for the Dashboard while preserving the signed-in
 * session and saved onboarding state. Declining keeps the user exactly where
 * they were, with no navigation taking place.
 */
export function useBrowserBackGuard(enabled: boolean = true) {
  const navigate = useNavigate();
  const [showDialog, setShowDialog] = useState(false);

  useEffect(() => {
    if (!enabled) return;

    // Add one extra history entry so the first "back" press lands on
    // this same screen and fires a popstate event we can intercept,
    // instead of actually navigating away.
    window.history.pushState(
      { devpilotOnboardingGuard: true },
      "",
      window.location.href,
    );

    const handlePopState = () => {
      // Cancel the navigation by re-pushing the same entry, then ask.
      window.history.pushState(
        { devpilotOnboardingGuard: true },
        "",
        window.location.href,
      );
      setShowDialog(true);
    };

    window.addEventListener("popstate", handlePopState);

    return () => {
      window.removeEventListener("popstate", handlePopState);
    };
  }, [enabled]);

  const confirmLeave = () => {
    setShowDialog(false);
    leaveOnboarding(navigate);
  };

  const cancelLeave = () => {
    setShowDialog(false);
  };

  const requestLeave = () => setShowDialog(true);

  return { showDialog, requestLeave, confirmLeave, cancelLeave };
}

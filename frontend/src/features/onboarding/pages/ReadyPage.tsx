import { ArrowRight, Check, FolderGit2, Rocket } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { RedirectProgressRing } from "../components/RedirectProgressRing";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/ready.css";

const REDIRECT_SECONDS = 4;

export default function ReadyPage() {
  const navigate = useNavigate();

  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );
  const configurationSaved = useOnboardingStore(
    (state) => state.configurationSaved,
  );
  const onboardingCompleted = useOnboardingStore(
    (state) => state.onboardingCompleted,
  );

  const [secondsLeft, setSecondsLeft] = useState(REDIRECT_SECONDS);

  const ready = Boolean(
    selectedRepository && configurationSaved && onboardingCompleted,
  );

  useEffect(() => {
    if (!ready) {
      navigate("/onboarding/project-configuration", { replace: true });
    }
  }, [navigate, ready]);

  // Auto-redirect to the dashboard a few seconds after landing here —
  // this screen is a brief confirmation, not a step the user should
  // have to click through.
  useEffect(() => {
    if (!ready) return;

    const interval = window.setInterval(() => {
      setSecondsLeft((current) => Math.max(0, current - 1));
    }, 1000);

    const redirectTimeout = window.setTimeout(() => {
      navigate("/dashboard", { replace: true });
    }, REDIRECT_SECONDS * 1000);

    return () => {
      window.clearInterval(interval);
      window.clearTimeout(redirectTimeout);
    };
  }, [navigate, ready]);

  if (!ready) {
    return null;
  }

  const elapsed = REDIRECT_SECONDS - secondsLeft;
  const progress = (elapsed / REDIRECT_SECONDS) * 100;

  return (
    <OnboardingFrame currentStep={4} className="ready-page" hideStepper>
      <header className="onboarding-page-header">
        <h1>You’re Ready to Go!</h1>
        <p>Your DevPilot project is configured and ready to use.</p>
      </header>

      <section className="ready-card ready-card--success" aria-label="Onboarding completed">
        <div className="ready-check">
          <Check size={50} strokeWidth={2.5} aria-hidden="true" />
        </div>

        <div className="ready-items">
          {[
            "Connected with GitHub",
            "Repository Selected",
            "Permissions Granted",
            "Configuration Saved",
          ].map((label) => (
            <div className="ready-item ready-item--complete" key={label}>
              <span>
                <Check size={13} aria-hidden="true" />
              </span>
              {label}
            </div>
          ))}
        </div>
      </section>

      <div className="ready-message">
        <Rocket size={28} aria-hidden="true" />
        <p>
          <strong>{selectedRepository?.full_name ?? selectedRepository?.name}</strong>
          <br />
          is configured for DevPilot.
        </p>
      </div>

      <div className="ready-destinations">
        <button type="button" onClick={() => navigate(`/repositories/${selectedRepository?.id}`, { replace: true })}>
          <FolderGit2 size={16} /> View repository
        </button>
        <button type="button" className="is-primary" onClick={() => navigate("/dashboard", { replace: true })}>
          Dashboard <ArrowRight size={16} />
        </button>
      </div>

      <div className="ready-redirect">
        <RedirectProgressRing progress={progress} secondsLeft={secondsLeft} />
        <p>
          Taking you to your dashboard in {secondsLeft}{" "}
          {secondsLeft === 1 ? "second" : "seconds"}…
        </p>
      </div>
    </OnboardingFrame>
  );
}

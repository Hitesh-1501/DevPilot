import { Check, LoaderCircle, Rocket } from "lucide-react";
import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/ready.css";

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

  useEffect(() => {
    if (
      !selectedRepository ||
      !configurationSaved ||
      !onboardingCompleted
    ) {
      navigate("/onboarding/project-configuration", { replace: true });
    }
  }, [
    configurationSaved,
    navigate,
    onboardingCompleted,
    selectedRepository,
  ]);

  if (
    !selectedRepository ||
    !configurationSaved ||
    !onboardingCompleted
  ) {
    return null;
  }

  return (
    <OnboardingFrame currentStep={5} className="ready-page">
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
            "GitHub Connected",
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
          DevPilot is ready to help you analyze issues
          <br />
          and improve your development workflow.
        </p>
      </div>

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          onClick={() => navigate("/dashboard", { replace: true })}
        >
          Go to Dashboard
          <Rocket size={17} aria-hidden="true" />
        </button>
      </footer>
    </OnboardingFrame>
  );
}

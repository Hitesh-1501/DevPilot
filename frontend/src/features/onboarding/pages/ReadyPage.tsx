import {
  ArrowLeft,
  ArrowRight,
  Check,
  Rocket,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/ready.css";

export default function ReadyPage() {
  const navigate = useNavigate();

  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );

  const configuration = useOnboardingStore(
    (state) => state.configuration,
  );

  const repositoryReady = Boolean(selectedRepository);
  const permissionsReady = Boolean(selectedRepository);
  const configurationReady =
    Boolean(configuration.defaultBranch) ||
    Boolean(selectedRepository?.default_branch);

  const allReady =
    repositoryReady &&
    permissionsReady &&
    configurationReady;

  const completedItems = [
    {
      label: "GitHub Connected",
      complete: true,
    },
    {
      label: "Repository Selected",
      complete: repositoryReady,
    },
    {
      label: "Permissions Granted",
      complete: permissionsReady,
    },
    {
      label: "Configuration Saved",
      complete: configurationReady,
    },
  ];

  return (
    <OnboardingFrame
      currentStep={5}
      className="ready-page"
    >
      <header className="onboarding-page-header">
        <h1>
          {allReady
            ? "You’re Ready to Go!"
            : "Setup Incomplete"}
        </h1>

        <p>
          {allReady
            ? "Your DevPilot project is configured and ready to use."
            : "DevPilot could not complete the setup yet. Please check the previous steps."}
        </p>
      </header>

      <section
        className={`ready-card ${
          allReady ? "ready-card--success" : "ready-card--failure"
        }`}
        aria-label={
          allReady
            ? "Onboarding completed"
            : "Onboarding incomplete"
        }
      >
        <div className="ready-check">
          <Check
            size={50}
            strokeWidth={2.5}
            aria-hidden="true"
          />
        </div>

        <div className="ready-items">
          {completedItems.map(({ label, complete }) => (
            <div
              key={label}
              className={
                complete
                  ? "ready-item ready-item--complete"
                  : "ready-item ready-item--failed"
              }
            >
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
          {allReady ? (
            <>
              DevPilot is ready to help you analyze issues
              <br />
              and improve your development workflow.
            </>
          ) : (
            <>
              Some setup information is missing.
              <br />
              Go back and complete the required step.
            </>
          )}
        </p>
      </div>

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={() =>
            navigate("/onboarding/project-configuration")
          }
        >
          <ArrowLeft size={17} aria-hidden="true" />
          Back
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          disabled={!allReady}
          onClick={() => navigate("/dashboard")}
        >
          Go to Dashboard
          <ArrowRight size={17} aria-hidden="true" />
        </button>
      </footer>
    </OnboardingFrame>
  );
}

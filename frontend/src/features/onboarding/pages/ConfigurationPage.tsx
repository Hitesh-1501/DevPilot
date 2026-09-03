import { ArrowLeft, ArrowRight, CircleCheck, Info } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { useBrowserBackGuard } from "../hooks/useBrowserBackGuard";
import "../styles/configuration.css";

export default function ConfigurationPage() {
  const navigate = useNavigate();
  const { showDialog, confirmLeave, cancelLeave } = useBrowserBackGuard();

  return (
    <OnboardingFrame currentStep={1} className="github-connected">
      <header className="onboarding-page-header" id="github-connected-title-wrap">
        <h1 id="github-connected-title">GitHub Connected</h1>
        <p>Your GitHub account is successfully connected to DevPilot.</p>
      </header>

      <section
        className="devpilot-config__github-card"
        aria-label="GitHub account connected"
      >
        <div className="devpilot-config__github-avatar">
          <FaGithub aria-hidden="true" />
          <span className="devpilot-config__success-badge" aria-hidden="true">
            <CircleCheck size={24} fill="currentColor" strokeWidth={2.2} />
          </span>
        </div>

        <div className="devpilot-config__github-copy">
          <h2>GitHub Account Connected</h2>
          <p className="devpilot-config__username">Username</p>
          <p className="devpilot-config__status">
            GitHub account connected successfully.
          </p>
        </div>
      </section>

      <div className="devpilot-config__notice" role="note">
        <Info size={20} aria-hidden="true" />
        <span>DevPilot will only access repositories that you choose.</span>
      </div>

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={() => navigate("/login")}
        >
          <ArrowLeft size={18} aria-hidden="true" />
          <span>Back</span>
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          onClick={() => navigate("/onboarding/repository-access")}
        >
          <span>Continue</span>
          <ArrowRight size={18} aria-hidden="true" />
        </button>
      </footer>

      <ConfirmDialog
        open={showDialog}
        title="Stop Configuration?"
        message="Do you really want to stop configuration? You'll be signed out and taken back to the login screen."
        confirmLabel="Yes, Stop"
        cancelLabel="No, Continue"
        tone="danger"
        onConfirm={confirmLeave}
        onCancel={cancelLeave}
      />
    </OnboardingFrame>
  );
}

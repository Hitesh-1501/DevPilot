import { CircleCheck, Info } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import OnboardingLayout from "./OnboardingLayout";

export default function ConfigurationPage() {
  return (
    <OnboardingLayout
      step={1}
      title="GitHub Connected"
      description="Your GitHub account is successfully connected to DevPilot."
      backTo="/login"
      continueTo="/onboarding/repository-access"
    >
      <section className="onboarding-connected-card" aria-label="GitHub account connected">
        <div className="onboarding-github-avatar">
          <FaGithub aria-hidden="true" />
          <span className="onboarding-success-badge" aria-hidden="true">
            <CircleCheck size={25} fill="currentColor" strokeWidth={2.2} />
          </span>
        </div>

        <div className="onboarding-connected-card__copy">
          <h2>GitHub Account Connected</h2>
          <strong>Username</strong>
          <p>GitHub account connected successfully.</p>
        </div>
      </section>

      <div className="onboarding-note" role="note">
        <Info size={18} aria-hidden="true" />
        <span>DevPilot will only access repositories that you choose.</span>
      </div>
    </OnboardingLayout>
  );
}

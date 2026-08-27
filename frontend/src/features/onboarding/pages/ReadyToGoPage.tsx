import { Check, Rocket } from "lucide-react";
import OnboardingLayout from "./OnboardingLayout";

const readyItems = [
  "GitHub Connected",
  "Repository Selected",
  "Permissions Granted",
  "Configuration Saved",
];

export default function ReadyToGoPage() {
  return (
    <OnboardingLayout
      step={5}
      title="You're Ready to Go!"
      description="Your DevPilot project is configured and ready to use."
      backTo="/onboarding/project-configuration"
      continueTo="/dashboard"
      continueLabel="Go to Dashboard"
    >
      <section className="onboarding-ready-card" aria-label="Onboarding completed">
        <div className="onboarding-ready-card__mark">
          <Check size={74} strokeWidth={2.6} aria-hidden="true" />
        </div>

        <ul>
          {readyItems.map((item) => (
            <li key={item}>
              <span>
                <Check size={15} strokeWidth={3} aria-hidden="true" />
              </span>
              {item}
            </li>
          ))}
        </ul>
      </section>

      <div className="onboarding-ready-note">
        <Rocket size={34} aria-hidden="true" />
        <p>DevPilot is ready to help you analyze issues and improve your development workflow.</p>
      </div>
    </OnboardingLayout>
  );
}

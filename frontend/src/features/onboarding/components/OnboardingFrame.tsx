import type { ReactNode } from "react";
import logoSrc from "../../../assets/devpilot-logo.png";
import { OnboardingStepper } from "./OnboardingStepper";
import { useOnboardingStore } from "../store/onboardingStore";
import { deriveOnboardingStepStatuses, type OnboardingStepStatus } from "../utils/onboardingProgress";
import "../styles/onboarding.css";

interface OnboardingFrameProps {
  currentStep: number;
  children: ReactNode;
  className?: string;
  /**
   * Hide the horizontal progress bar entirely. Used by transitional
   * screens (like "Ready to Go") that aren't counted as a configuration
   * step.
   */
  hideStepper?: boolean;
  currentStatus?: Exclude<OnboardingStepStatus, "completed" | "pending">;
}

export function OnboardingFrame({
  currentStep,
  children,
  className = "",
  hideStepper = false,
  currentStatus = "active",
}: OnboardingFrameProps) {
  const selectedRepository = useOnboardingStore((state) => state.selectedRepository);
  const permissions = useOnboardingStore((state) => state.permissions);
  const permissionsChecked = useOnboardingStore((state) => state.permissionsChecked);
  const configurationSaved = useOnboardingStore((state) => state.configurationSaved);
  const onboardingCompleted = useOnboardingStore((state) => state.onboardingCompleted);
  const requiredPermissionsGranted = Boolean(
    permissions?.read_repository_code && permissions.read_issues && permissions.read_pull_requests && permissions.read_branches,
  );
  const statuses = deriveOnboardingStepStatuses(currentStep, {
    selectedRepository: Boolean(selectedRepository),
    permissionsChecked,
    requiredPermissionsGranted,
    configurationSaved,
    onboardingCompleted,
  }, currentStatus);

  return (
    <main className="devpilot-onboarding">
      <section className={`devpilot-onboarding__shell ${className}`}>
        <header className="devpilot-onboarding__brand"><img src={logoSrc} alt="DevPilot" /><span>Project setup</span></header>
        {!hideStepper && <div className="devpilot-onboarding__progress"><p>Step {currentStep} of 4 · Connect your workspace</p><OnboardingStepper statuses={statuses} /></div>}
        <div className="devpilot-onboarding__content">{children}</div>
      </section>
    </main>
  );
}

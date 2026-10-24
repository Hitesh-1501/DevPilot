import type { ReactNode } from "react";
import logoSrc from "../../../assets/devpilot-logo.png";
import { OnboardingStepper } from "./OnboardingStepper";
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
}

export function OnboardingFrame({
  currentStep,
  children,
  className = "",
  hideStepper = false,
}: OnboardingFrameProps) {
  return (
    <main className="devpilot-onboarding">
      <section className={`devpilot-onboarding__shell ${className}`}>
        <header className="devpilot-onboarding__brand"><img src={logoSrc} alt="DevPilot" /><span>Project setup</span></header>
        {!hideStepper && <div className="devpilot-onboarding__progress"><p>Step {currentStep} of 4 · Connect your workspace</p><OnboardingStepper currentStep={currentStep} /></div>}
        <div className="devpilot-onboarding__content">{children}</div>
      </section>
    </main>
  );
}

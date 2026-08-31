import type { ReactNode } from "react";
import logoSrc from "../../../assets/devpilot-logo.png";
import { OnboardingStepper } from "./OnboardingStepper";
import "../styles/onboarding.css";

interface OnboardingFrameProps {
  currentStep: number;
  children: ReactNode;
  className?: string;
}

export function OnboardingFrame({ currentStep, children, className = "" }: OnboardingFrameProps) {
  return (
    <main className="devpilot-onboarding">
      <section className={`devpilot-onboarding__shell ${className}`}>
        <header className="devpilot-onboarding__brand">
          <img src={logoSrc} alt="DevPilot" />
        </header>
        <OnboardingStepper currentStep={currentStep} />
        {children}
      </section>
    </main>
  );
}

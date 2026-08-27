import type { ReactNode } from "react";
import { ArrowLeft, ArrowRight, Check } from "lucide-react";
import { useNavigate } from "react-router-dom";
import logoSrc from "../../../assets/devpilot-logo.png";
import "../styles/onboarding.css";

export type OnboardingStep = 1 | 2 | 3 | 4 | 5;

const steps: Array<{ number: OnboardingStep; label: string }> = [
  { number: 1, label: "GitHub Connected" },
  { number: 2, label: "Repository Access" },
  { number: 3, label: "Permissions" },
  { number: 4, label: "Configuration" },
  { number: 5, label: "Ready to Go" },
];

type OnboardingLayoutProps = {
  step: OnboardingStep;
  title: string;
  description: ReactNode;
  children: ReactNode;
  backTo: string;
  continueTo?: string;
  continueLabel?: string;
};

export default function OnboardingLayout({
  step,
  title,
  description,
  children,
  backTo,
  continueTo,
  continueLabel = "Continue",
}: OnboardingLayoutProps) {
  const navigate = useNavigate();

  return (
    <main className="onboarding-page">
      <section className="onboarding-shell" aria-labelledby="onboarding-title">
        <header className="onboarding-brand">
          <img src={logoSrc} alt="DevPilot" />
        </header>

        <nav className="onboarding-progress" aria-label="GitHub onboarding progress">
          {steps.map((item, index) => {
            const isDone = item.number < step;
            const isActive = item.number === step;

            return (
              <div className="onboarding-progress__item" key={item.label}>
                <div
                  className={[
                    "onboarding-progress__circle",
                    isActive ? "is-active" : "",
                    isDone ? "is-done" : "",
                  ].join(" ")}
                >
                  {isDone ? <Check size={16} strokeWidth={2.6} /> : item.number}
                </div>
                <span>{item.label}</span>
                {index < steps.length - 1 && (
                  <div
                    className={[
                      "onboarding-progress__line",
                      item.number < step ? "is-done" : "",
                    ].join(" ")}
                    aria-hidden="true"
                  />
                )}
              </div>
            );
          })}
        </nav>

        <div className="onboarding-heading">
          <h1 id="onboarding-title">{title}</h1>
          <p>{description}</p>
        </div>

        {children}

        <footer className="onboarding-actions">
          <button type="button" className="onboarding-button onboarding-button--ghost" onClick={() => navigate(backTo)}>
            <ArrowLeft size={18} aria-hidden="true" />
            <span>Back</span>
          </button>

          {continueTo ? (
            <button
              type="button"
              className="onboarding-button onboarding-button--primary"
              onClick={() => navigate(continueTo)}
            >
              <span>{continueLabel}</span>
              <ArrowRight size={18} aria-hidden="true" />
            </button>
          ) : null}
        </footer>
      </section>
    </main>
  );
}

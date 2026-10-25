import { AlertTriangle, Check, LockKeyhole } from "lucide-react";
import { ONBOARDING_STEPS, type OnboardingStepStatus } from "../utils/onboardingProgress";

export function OnboardingStepper({ statuses }: { statuses: OnboardingStepStatus[] }) {
  return (
    <nav className="onboarding-stepper" aria-label="GitHub onboarding progress">
      {ONBOARDING_STEPS.map((step, index) => {
        const status = statuses[index] ?? "pending";
        const completed = status === "completed";
        const active = status === "active";
        return (
          <div className={`onboarding-stepper__item is-${status}`} data-state={status} key={step.number}>
            <div
              className={`onboarding-stepper__circle is-${status}`}
              aria-current={active ? "step" : undefined}
              aria-label={`${step.label}: ${status}`}
            >
              {completed ? <Check size={14} aria-hidden="true" /> : status === "failed" ? <AlertTriangle size={13} aria-hidden="true" /> : status === "blocked" ? <LockKeyhole size={13} aria-hidden="true" /> : step.number}
            </div>
            <span>{step.label}</span>
            <small className="sr-only">{status}</small>
            {index < ONBOARDING_STEPS.length - 1 && (
              <span
                className={`onboarding-stepper__line ${completed ? "is-complete" : ""}`}
                data-state={completed ? "completed" : active ? "running" : "pending"}
                aria-hidden="true"
              />
            )}
          </div>
        );
      })}
    </nav>
  );
}

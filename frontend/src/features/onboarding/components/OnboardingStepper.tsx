import { CircleCheck } from "lucide-react";

// "Ready to Go" is intentionally excluded — it's a brief transition
// screen, not a configuration step, so it isn't counted in the bar.
const steps = [
  { number: 1, label: "GitHub Connected" },
  { number: 2, label: "Repository Access" },
  { number: 3, label: "Permissions" },
  { number: 4, label: "Configuration" },
];

export function OnboardingStepper({ currentStep }: { currentStep: number }) {
  return (
    <nav className="onboarding-stepper" aria-label="GitHub onboarding progress">
      {steps.map((step, index) => {
        const completed = step.number < currentStep;
        const active = step.number === currentStep;
        return (
          <div className="onboarding-stepper__item" key={step.number}>
            <div
              className={`onboarding-stepper__circle ${active ? "is-active" : ""} ${completed ? "is-complete" : ""}`}
              aria-current={active ? "step" : undefined}
            >
              {completed ? <CircleCheck size={15} aria-hidden="true" /> : step.number}
            </div>
            <span>{step.label}</span>
            {index < steps.length - 1 && (
              <span
                className={`onboarding-stepper__line ${completed ? "is-complete" : ""}`}
                aria-hidden="true"
              />
            )}
          </div>
        );
      })}
    </nav>
  );
}

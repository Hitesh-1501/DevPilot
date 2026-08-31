import { CircleCheck } from "lucide-react";

export type OnboardingStep = {
  number: number;
  label: string;
};

const steps: OnboardingStep[] = [
  { number: 1, label: "GitHub Connected" },
  { number: 2, label: "Repository Access" },
  { number: 3, label: "Permissions" },
  { number: 4, label: "Configuration" },
  { number: 5, label: "Ready to Go" },
];

interface OnboardingStepperProps {
  currentStep: number;
}

export function OnboardingStepper({ currentStep }: OnboardingStepperProps) {
  return (
    <nav className="onboarding-stepper" aria-label="GitHub onboarding progress">
      {steps.map((step, index) => {
        const completed = step.number < currentStep;
        const active = step.number === currentStep;

        return (
          <div className="onboarding-stepper__item" key={step.number}>
            <div
              className={`onboarding-stepper__circle ${
                active ? "is-active" : ""
              } ${completed ? "is-complete" : ""}`}
              aria-current={active ? "step" : undefined}
            >
              {completed ? <CircleCheck size={15} aria-hidden="true" /> : step.number}
            </div>
            <span>{step.label}</span>
            {index < steps.length - 1 && (
              <span
                className={`onboarding-stepper__line ${
                  completed ? "is-complete" : ""
                }`}
                aria-hidden="true"
              />
            )}
          </div>
        );
      })}
    </nav>
  );
}

export type OnboardingStepStatus = "completed" | "active" | "pending" | "failed" | "blocked";

export interface OnboardingProgressEvidence {
  selectedRepository: boolean;
  permissionsChecked: boolean;
  requiredPermissionsGranted: boolean;
  configurationSaved: boolean;
  onboardingCompleted: boolean;
}

export const ONBOARDING_STEPS = [
  { number: 1, label: "Connected with GitHub" },
  { number: 2, label: "Repository Access" },
  { number: 3, label: "Permissions" },
  { number: 4, label: "Configuration" },
] as const;

export function deriveOnboardingStepStatuses(
  currentStep: number,
  evidence: OnboardingProgressEvidence,
  currentStatus: Exclude<OnboardingStepStatus, "completed" | "pending"> = "active",
): OnboardingStepStatus[] {
  const completed = [
    currentStep > 1,
    evidence.selectedRepository && currentStep > 2,
    evidence.permissionsChecked && evidence.requiredPermissionsGranted && currentStep > 3,
    evidence.configurationSaved && evidence.onboardingCompleted,
  ];

  return ONBOARDING_STEPS.map((step, index) => {
    if (completed[index]) return "completed";
    if (step.number === currentStep) return currentStatus;
    return "pending";
  });
}

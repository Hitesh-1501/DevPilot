export const ONBOARDING_EXIT_DESTINATION = "/dashboard";

export const ONBOARDING_LEAVE_DIALOG = {
  title: "Leave setup?",
  message: "Leave setup and return to the Dashboard? Your signed-in session and saved setup progress will be preserved.",
  confirmLabel: "Leave setup",
  cancelLabel: "Continue setup",
} as const;

export type OnboardingNavigate = (
  destination: string,
  options: { replace: true },
) => void;

export function leaveOnboarding(navigate: OnboardingNavigate): void {
  navigate(ONBOARDING_EXIT_DESTINATION, { replace: true });
}

import { Check, Code2, FileCode2, GitBranch, GitPullRequest, LockKeyhole, MessageCircleWarning } from "lucide-react";
import OnboardingLayout from "./OnboardingLayout";

const permissions = [
  {
    label: "Read repository code",
    description: "Access repository files and code.",
    icon: Code2,
    tone: "purple",
  },
  {
    label: "Read issues",
    description: "View issues and comments.",
    icon: MessageCircleWarning,
    tone: "cyan",
  },
  {
    label: "Read pull requests",
    description: "View pull requests and changes.",
    icon: GitPullRequest,
    tone: "cyan",
  },
  {
    label: "Read branches",
    description: "Access branch information.",
    icon: GitBranch,
    tone: "purple",
  },
  {
    label: "Create draft pull requests",
    description: "Create changes as draft pull requests for your review.",
    icon: FileCode2,
    tone: "purple",
  },
];

export default function RepositoryPermissionsPage() {
  return (
    <OnboardingLayout
      step={3}
      title="Repository Permissions"
      description={
        <>
          DevPilot needs access to your selected repository
          <br />
          to analyze and automate development tasks.
        </>
      }
      backTo="/onboarding/repository-access"
      continueTo="/onboarding/project-configuration"
      continueLabel="Grant Permissions"
    >
      <section className="onboarding-panel onboarding-permissions" aria-label="Required permissions">
        <h2>Required Permissions</h2>

        <div className="onboarding-permissions__list">
          {permissions.map((permission) => {
            const Icon = permission.icon;

            return (
              <div className="onboarding-permission" key={permission.label}>
                <span className={`onboarding-permission__icon onboarding-permission__icon--${permission.tone}`}>
                  <Icon size={24} aria-hidden="true" />
                </span>
                <span className="onboarding-permission__copy">
                  <strong>{permission.label}</strong>
                  <small>{permission.description}</small>
                </span>
                <span className="onboarding-permission__status" aria-label="Included">
                  <Check size={17} strokeWidth={3} aria-hidden="true" />
                </span>
              </div>
            );
          })}
        </div>
      </section>

      <div className="onboarding-note onboarding-note--permissions" role="note">
        <LockKeyhole size={17} aria-hidden="true" />
        <span>DevPilot only uses the permissions required for your selected repository.</span>
      </div>
    </OnboardingLayout>
  );
}

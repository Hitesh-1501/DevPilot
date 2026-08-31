import {
  ArrowLeft,
  ArrowRight,
  Check,
  Code2,
  FileCode2,
  GitBranch,
  GitPullRequest,
  LockKeyhole,
  MessageCircleWarning,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/permissions.css";

const permissions = [
  {
    icon: FileCode2,
    title: "Read repository code",
    description: "Access repository files and code.",
  },
  {
    icon: MessageCircleWarning,
    title: "Read issues",
    description: "View issues and comments.",
  },
  {
    icon: GitPullRequest,
    title: "Read pull requests",
    description: "View pull requests and changes.",
  },
  {
    icon: GitBranch,
    title: "Read branches",
    description: "Access branch information.",
  },
  {
    icon: Code2,
    title: "Create draft pull requests",
    description:
      "Create changes as draft pull requests for your review.",
  },
];

export default function PermissionsPage() {
  const navigate = useNavigate();

  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );

  return (
    <OnboardingFrame
      currentStep={3}
      className="permissions-page"
    >
      <header className="onboarding-page-header">
        <h1>Repository Permissions</h1>

        <p>
          DevPilot needs access to your selected repository
          <br />
          to analyze and automate development tasks.
        </p>
      </header>

      {selectedRepository && (
        <div className="permissions-repository">
          <strong>{selectedRepository.full_name ?? selectedRepository.name}</strong>
          <span>Selected repository</span>
        </div>
      )}

      <section
        className="permissions-card"
        aria-labelledby="permissions-title"
      >
        <h2 id="permissions-title">Required Permissions</h2>

        <div className="permissions-list">
          {permissions.map(
            ({ icon: Icon, title, description }) => (
              <div
                className="permission-row"
                key={title}
              >
                <span className="permission-icon">
                  <Icon size={20} aria-hidden="true" />
                </span>

                <span className="permission-copy">
                  <strong>{title}</strong>
                  <small>{description}</small>
                </span>

                <span
                  className="permission-success"
                  aria-label="Permission available"
                >
                  <Check size={15} aria-hidden="true" />
                </span>
              </div>
            ),
          )}
        </div>
      </section>

      <div className="permissions-note">
        <LockKeyhole size={16} aria-hidden="true" />

        <span>
          DevPilot only uses the permissions required for your
          selected repository.
        </span>
      </div>

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={() =>
            navigate("/onboarding/repository-access")
          }
        >
          <ArrowLeft size={17} aria-hidden="true" />
          Back
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          disabled={!selectedRepository}
          onClick={() =>
            navigate("/onboarding/project-configuration")
          }
        >
          Grant Permissions
          <ArrowRight size={17} aria-hidden="true" />
        </button>
      </footer>
    </OnboardingFrame>
  );
}

import {
  ArrowLeft,
  ArrowRight,
  Bot,
  FileText,
  GitBranch,
  Sparkles,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/project-configuration.css";

type BooleanConfigurationKey =
  | "aiAnalysis"
  | "automaticIssueAnalysis"
  | "draftPullRequests";

const booleanSettings: Array<{
  key: BooleanConfigurationKey;
  icon: typeof Sparkles;
  title: string;
  description: string;
}> = [
  {
    key: "aiAnalysis",
    icon: Sparkles,
    title: "AI Analysis",
    description: "Enable AI-powered repository and issue analysis.",
  },
  {
    key: "automaticIssueAnalysis",
    icon: Bot,
    title: "Automatic Issue Analysis",
    description: "Analyze selected GitHub issues automatically.",
  },
  {
    key: "draftPullRequests",
    icon: FileText,
    title: "Draft Pull Requests",
    description:
      "Create pull requests as drafts so you can review changes before merging.",
  },
];

export default function ProjectConfigurationPage() {
  const navigate = useNavigate();

  const configuration = useOnboardingStore(
    (state) => state.configuration,
  );

  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );

  const setConfiguration = useOnboardingStore(
    (state) => state.setConfiguration,
  );

  const toggle = (key: BooleanConfigurationKey) => {
    setConfiguration({
      [key]: !configuration[key],
    });
  };

  const branches = selectedRepository?.default_branch
    ? [selectedRepository.default_branch]
    : [];

  return (
    <OnboardingFrame
      currentStep={4}
      className="project-configuration"
    >
      <header className="onboarding-page-header">
        <h1>Project Configuration</h1>
        <p>
          Choose a few basic settings for how DevPilot should work
          with your repository.
        </p>
      </header>

      <section
        className="configuration-card"
        aria-label="Project settings"
      >
        <div className="configuration-row">
          <span className="configuration-icon">
            <GitBranch size={21} aria-hidden="true" />
          </span>

          <span className="configuration-copy">
            <strong>Default Branch</strong>
            <small>
              DevPilot will use this branch as the default branch.
            </small>
          </span>

          <select
            aria-label="Default branch"
            value={configuration.defaultBranch}
            onChange={(event) =>
              setConfiguration({
                defaultBranch: event.target.value,
              })
            }
            disabled={branches.length === 0}
          >
            {branches.length === 0 ? (
              <option value="">
                {selectedRepository
                  ? "No branch available"
                  : "Select repository first"}
              </option>
            ) : (
              branches.map((branch) => (
                <option key={branch} value={branch}>
                  {branch}
                </option>
              ))
            )}
          </select>
        </div>

        {booleanSettings.map(
          ({ key, icon: Icon, title, description }) => (
            <div className="configuration-row" key={key}>
              <span className="configuration-icon">
                <Icon size={21} aria-hidden="true" />
              </span>

              <span className="configuration-copy">
                <strong>{title}</strong>
                <small>{description}</small>
              </span>

              <button
                type="button"
                role="switch"
                aria-checked={configuration[key]}
                aria-label={`Toggle ${title}`}
                className={`configuration-switch ${
                  configuration[key] ? "is-on" : ""
                }`}
                onClick={() => toggle(key)}
              >
                <span />
              </button>
            </div>
          ),
        )}
      </section>

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={() =>
            navigate("/onboarding/repository-permissions")
          }
        >
          <ArrowLeft size={17} aria-hidden="true" />
          Back
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          disabled={!selectedRepository}
          onClick={() => navigate("/onboarding/ready")}
        >
          Continue
          <ArrowRight size={17} aria-hidden="true" />
        </button>
      </footer>
    </OnboardingFrame>
  );
}

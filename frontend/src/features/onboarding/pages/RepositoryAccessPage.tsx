import { Search } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import OnboardingLayout from "./OnboardingLayout";

const repositories = [
  {
    name: "DevPilot",
    description: "AI Engineering Execution Platform",
    selected: true,
  },
  {
    name: "Android-App",
    description: "Android application",
    selected: false,
  },
  {
    name: "Portfolio",
    description: "Personal portfolio",
    selected: false,
  },
];

export default function RepositoryAccessPage() {
  return (
    <OnboardingLayout
      step={2}
      title="Select Repository"
      description="Choose the GitHub repository you want DevPilot to work with."
      backTo="/onboarding/configuration"
      continueTo="/onboarding/repository-permissions"
    >
      <section className="onboarding-panel onboarding-panel--repository" aria-label="Repository selection">
        <h2>Select a repository</h2>

        <label className="onboarding-search">
          <span className="sr-only">Search repositories</span>
          <input type="search" placeholder="Search repositories..." />
          <Search size={18} aria-hidden="true" />
        </label>

        <div className="onboarding-repository-list">
          {repositories.map((repository) => (
            <button
              type="button"
              className={[
                "onboarding-repository",
                repository.selected ? "is-selected" : "",
              ].join(" ")}
              key={repository.name}
            >
              <span className="onboarding-repository__check" aria-hidden="true">
                {repository.selected ? "✓" : ""}
              </span>
              <span className="onboarding-repository__icon">
                <FaGithub aria-hidden="true" />
              </span>
              <span className="onboarding-repository__copy">
                <strong>{repository.name}</strong>
                <small>{repository.description}</small>
              </span>
            </button>
          ))}
        </div>
      </section>
    </OnboardingLayout>
  );
}

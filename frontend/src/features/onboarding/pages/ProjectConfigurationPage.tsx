import { ArrowLeft, ArrowRight, Bot, FileText, GitBranch, Sparkles } from "lucide-react";
import { useState } from "react";
import { useOnboardingStore } from "../store/onboardingStore";
import { useNavigate } from "react-router-dom";
import { OnboardingFrame } from "../components/OnboardingFrame";
import "../styles/project-configuration.css";

const settings = [
  { icon: GitBranch, title: "Default Branch", description: "DevPilot will use this branch as the default branch." },
  { icon: Sparkles, title: "AI Analysis", description: "Enable AI-powered repository and issue analysis." },
  { icon: Bot, title: "Automatic Issue Analysis", description: "Analyze selected GitHub issues automatically." },
  { icon: FileText, title: "Draft Pull Requests", description: "Create pull requests as drafts so you can review changes before merging." },
];

export default function ProjectConfigurationPage() {
  const navigate = useNavigate();
  const configuration = useOnboardingStore((state) => state.configuration);
  const setConfiguration = useOnboardingStore((state) => state.setConfiguration);
  const [enabled, setEnabled] = useState([configuration.aiAnalysis, configuration.automaticIssueAnalysis, configuration.draftPullRequests]);

  const toggle = (index: number) => {
    setEnabled((current) => current.map((value, itemIndex) => itemIndex === index ? !value : value));
  };

  return (
    <OnboardingFrame currentStep={4} className="project-configuration">
      <header className="onboarding-page-header">
        <h1>Project Configuration</h1>
        <p>Choose a few basic settings for how DevPilot should work with your repository.</p>
      </header>

      <section className="configuration-card" aria-label="Project settings">
        {settings.map(({ icon: Icon, title, description }, index) => (
          <div className="configuration-row" key={title}>
            <span className="configuration-icon"><Icon size={21} aria-hidden="true" /></span>
            <span className="configuration-copy"><strong>{title}</strong><small>{description}</small></span>
            {index === 0 ? (
              <select aria-label="Default branch" defaultValue="main">
                <option value="main">main</option>
                <option value="develop">develop</option>
              </select>
            ) : (
              <button
                type="button"
                role="switch"
                aria-checked={enabled[index - 1]}
                aria-label={`Toggle ${title}`}
                className={`configuration-switch ${enabled[index - 1] ? "is-on" : ""}`}
                onClick={() => { toggle(index - 1); const keys = ["aiAnalysis", "automaticIssueAnalysis", "draftPullRequests"] as const; setConfiguration({ [keys[index - 1]]: !enabled[index - 1] }); }}
              >
                <span />
              </button>
            )}
          </div>
        ))}
      </section>

      <footer className="onboarding-actions">
        <button type="button" className="onboarding-button onboarding-button--back" onClick={() => navigate("/onboarding/permissions")}>
          <ArrowLeft size={17} aria-hidden="true" /> Back
        </button>
        <button type="button" className="onboarding-button onboarding-button--primary" onClick={() => navigate("/onboarding/ready")}>
          Continue <ArrowRight size={17} aria-hidden="true" />
        </button>
      </footer>
    </OnboardingFrame>
  );
}

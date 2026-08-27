import { FileText, GitBranch, Sparkles, Zap } from "lucide-react";
import OnboardingLayout from "./OnboardingLayout";

const settings = [
  {
    label: "AI Analysis",
    description: "Enable AI-powered repository and issue analysis.",
    icon: Sparkles,
    tone: "cyan",
  },
  {
    label: "Automatic Issue Analysis",
    description: "Analyze selected GitHub issues automatically.",
    icon: Zap,
    tone: "purple",
  },
  {
    label: "Draft Pull Requests",
    description: "Create pull requests as drafts so you can review changes before merging.",
    icon: FileText,
    tone: "cyan",
  },
];

export default function ProjectConfigurationPage() {
  return (
    <OnboardingLayout
      step={4}
      title="Project Configuration"
      description="Choose a few basic settings for how DevPilot should work with your repository."
      backTo="/onboarding/repository-permissions"
      continueTo="/onboarding/ready"
    >
      <section className="onboarding-panel onboarding-settings" aria-label="Project configuration settings">
        <div className="onboarding-setting">
          <span className="onboarding-setting__icon onboarding-setting__icon--purple">
            <GitBranch size={25} aria-hidden="true" />
          </span>
          <span className="onboarding-setting__copy">
            <strong>Default Branch</strong>
            <small>DevPilot will use this branch as the default branch.</small>
          </span>
          <select aria-label="Default branch" defaultValue="main">
            <option value="main">main</option>
            <option value="develop">develop</option>
          </select>
        </div>

        {settings.map((setting) => {
          const Icon = setting.icon;

          return (
            <div className="onboarding-setting" key={setting.label}>
              <span className={`onboarding-setting__icon onboarding-setting__icon--${setting.tone}`}>
                <Icon size={25} aria-hidden="true" />
              </span>
              <span className="onboarding-setting__copy">
                <strong>{setting.label}</strong>
                <small>{setting.description}</small>
              </span>
              <label className="onboarding-toggle">
                <span className="sr-only">{setting.label}</span>
                <input type="checkbox" defaultChecked />
                <span aria-hidden="true" />
              </label>
            </div>
          );
        })}
      </section>
    </OnboardingLayout>
  );
}
